"""Locate announcer cue-points ("News Report 1" / "Conversation 1" / ...) in
each exam's mp3 via faster-whisper, then write audio_start_sec / audio_end_sec
back to ListeningPassage.

Design (see project-cet-agent-listening memory):
- Don't cut the mp3 into files; the frontend seeks by timestamp against the
  whole file. Just fill start/end columns.
- Segment-level whisper timestamps are enough — no word-level alignment.
- Announcer phrases are read out in a fixed pattern, so RapidFuzz partial
  ratio against "{section-name} {number-word}" catches them reliably.
- Matching walks segments monotonically so passage N+1 can't be matched to
  a mention that came before passage N.

CLI:
    uv run python -m backend.listening.audio_slicer                 # all sets
    uv run python -m backend.listening.audio_slicer --level cet4    # scoped
    uv run python -m backend.listening.audio_slicer --model medium  # speed vs. accuracy tradeoff
"""

from __future__ import annotations

# HuggingFace routing (must be set before importing faster_whisper). Users in
# CN can't reach huggingface.co directly; hf-mirror.com proxies the LFS path.
# The xet backend hits a different domain the mirror doesn't cover, so opt out.
import os
os.environ.setdefault("HF_ENDPOINT", "https://hf-mirror.com")
os.environ.setdefault("HF_HUB_DISABLE_XET", "1")

import argparse
import asyncio
import logging
import sys
from typing import Any

import re

from faster_whisper import WhisperModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.db.models import ListeningPassage
from backend.db.session import async_session_factory

log = logging.getLogger("cet-agent.listening.slice")

# Buffer between "next passage's whisper-detected start" and "this passage's
# end". Whisper word timestamps have ±1-2s noise, so END_MARGIN too small can
# cut the last question mid-sentence. Users can override with --end-margin.
END_MARGIN_SEC = 3.0

_NUM_WORD_TO_INT = {
    "one": 1, "two": 2, "three": 3, "four": 4, "five": 5,
    "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
}
_NUM_ALT = "|".join(list(_NUM_WORD_TO_INT.keys()) + [r"\d{1,2}"])

# Segment-level regex to confirm the announcer is somewhere in this seg.
# We then use word-level timestamps to pin the exact start.
_SECTION_PATTERNS: dict[str, re.Pattern[str]] = {
    "news": re.compile(rf"\bnews\s+reports?\s+(?P<idx>{_NUM_ALT})\b", re.IGNORECASE),
    "conversation": re.compile(rf"\b(?:long\s+)?conversations?\s+(?P<idx>{_NUM_ALT})\b", re.IGNORECASE),
    "passage": re.compile(rf"\bpassages?\s+(?P<idx>{_NUM_ALT})\b", re.IGNORECASE),
    "recording": re.compile(rf"\brecordings?\s+(?P<idx>{_NUM_ALT})\b", re.IGNORECASE),
    "lecture": re.compile(rf"\blectures?\s+(?P<idx>{_NUM_ALT})\b", re.IGNORECASE),
}

# First word of the announcer for each section — this is the word whose
# start time becomes the passage's audio_start_sec.
_ANNOUNCER_HEAD: dict[str, str] = {
    "news": "news",
    "conversation": "conversation",  # covers "Conversation X" and "Long Conversation X"
    "passage": "passage",
    "recording": "recording",
    "lecture": "lecture",
}


def _idx_from_group(g: str) -> int | None:
    g = g.lower()
    if g.isdigit():
        return int(g)
    return _NUM_WORD_TO_INT.get(g)


def _clean_word(raw: str) -> str:
    """Whisper word tokens have leading spaces + trailing punctuation."""
    return raw.strip().lower().strip(".,!?;:\"'()[]-")


def _word_level_start(seg: Any, section: str, target_idx: int) -> float | None:
    """Walk seg.words looking for '<head> <idx>' (idx word or digit).

    We tolerate up to 3 tokens between head and idx to survive whisper
    occasionally splitting punctuation into its own token. Returns the start
    of the head word, e.g. the 'N' in 'News Report 2'.
    """
    words = list(getattr(seg, "words", None) or [])
    head = _ANNOUNCER_HEAD[section]
    for i, w in enumerate(words):
        if _clean_word(w.word) != head:
            continue
        # Look ahead up to a few tokens for the idx
        for j in range(i + 1, min(i + 4, len(words))):
            parsed = _idx_from_group(_clean_word(words[j].word))
            if parsed is None:
                continue
            if parsed == target_idx:
                return float(w.start)
            break  # first numeric-ish token that isn't the target — stop looking
    return None


def _find_cue_in_words(words: list, section: str, target_idx: int, scan_from: int) -> tuple[int, float, str] | None:
    """Walk a flat word list for '<head> [<idx>|<num>|<idx-word>]'.

    Cross-segment matching: whisper sometimes splits "Long Conversation Two"
    into words that span two segments (or a stray-punctuation token in the
    middle). Flattening all words first lets us find the announcer regardless.
    Up to 3 tokens are allowed between head and idx to survive splits.
    """
    head = _ANNOUNCER_HEAD[section]
    for i in range(scan_from, len(words)):
        if _clean_word(words[i].word) != head:
            continue
        for j in range(i + 1, min(i + 4, len(words))):
            parsed = _idx_from_group(_clean_word(words[j].word))
            if parsed is None:
                continue
            if parsed == target_idx:
                context = " ".join(
                    (w.word.strip() or "·") for w in words[max(0, i - 1):min(len(words), j + 2)]
                )
                return i, float(words[i].start), context
            break  # first numeric-ish token that isn't the target — stop
    return None


def _debug_dump_range(words: list, section: str, target_idx: int, scan_from: int, ahead: int = 80) -> str:
    """Return a small window of upcoming words with timestamps for the log."""
    end = min(len(words), scan_from + ahead)
    return " | ".join(
        f"{w.start:.1f}:{w.word.strip()}" for w in words[scan_from:end]
    )


def _fill_ends(results: list[dict[str, Any]], duration: float, margin: float) -> None:
    """Compute end for each result using the next hit's start - margin.
    Last hit's end = audio duration."""
    for i, r in enumerate(results):
        if r["start"] is None:
            continue
        nxt_start = next(
            (results[j]["start"] for j in range(i + 1, len(results))
             if results[j]["start"] is not None),
            None,
        )
        r["end"] = duration if nxt_start is None else max(r["start"], nxt_start - margin)


async def _slice_one_set(session: AsyncSession, model: WhisperModel, level: str, set_no: int) -> list[dict[str, Any]]:
    passages = list((await session.scalars(
        select(ListeningPassage)
        .where(ListeningPassage.level == level, ListeningPassage.set_no == set_no)
        .order_by(ListeningPassage.id)
    )).all())
    if not passages:
        return []
    audio_path = passages[0].audio_path
    log.info("transcribing %s set %d: %s", level, set_no, audio_path)
    seg_iter, info = model.transcribe(
        audio_path, language="en", vad_filter=True, beam_size=1,
        word_timestamps=True,
    )
    segments = list(seg_iter)
    all_words: list = []
    for seg in segments:
        all_words.extend(seg.words or [])
    duration = float(info.duration)
    log.info("→ %d segments, %d words over %.1fs", len(segments), len(all_words), duration)

    results: list[dict[str, Any]] = []
    scan_from = 0
    for p in passages:
        q = f"{p.section} {p.index_in_section}"
        hit = _find_cue_in_words(all_words, p.section, p.index_in_section, scan_from)
        if hit is None:
            log.warning("miss: %s#%d — upcoming words: %s", p.section, p.index_in_section,
                        _debug_dump_range(all_words, p.section, p.index_in_section, scan_from))
            results.append({"passage": p, "query": q, "start": None, "end": None, "matched": None})
            continue
        word_idx, start, context = hit
        scan_from = word_idx + 1
        results.append({
            "passage": p, "query": q,
            "start": start, "end": None,
            "matched": context, "seg_idx": word_idx,
        })

    _fill_ends(results, duration, END_MARGIN_SEC)
    for r in results:
        if r["start"] is None:
            continue
        r["passage"].audio_start_sec = r["start"]
        r["passage"].audio_end_sec = r["end"]
    await session.commit()
    return results


async def recompute_ends_only(margin: float, level: str | None, set_no: int | None) -> list[dict[str, Any]]:
    """Fast path: no whisper — recompute each passage's end using existing
    starts in the DB. Useful when the user wants to tweak END_MARGIN without
    burning 12min on transcription."""
    from sqlalchemy import select as sqla_select
    all_results: list[dict[str, Any]] = []
    async with async_session_factory() as session:
        # Group by (level, set_no) so end = next hit within same set.
        q = sqla_select(ListeningPassage.level, ListeningPassage.set_no).distinct()
        if level:
            q = q.where(ListeningPassage.level == level)
        if set_no:
            q = q.where(ListeningPassage.set_no == set_no)
        for lvl, sn in sorted(set(row for row in (await session.execute(q)).all())):
            passages = list((await session.scalars(
                sqla_select(ListeningPassage)
                .where(ListeningPassage.level == lvl, ListeningPassage.set_no == sn)
                .order_by(ListeningPassage.id)
            )).all())
            # Use existing last audio_end_sec (or max known start) as duration proxy.
            known_ends = [p.audio_end_sec for p in passages if p.audio_end_sec is not None]
            duration = max(known_ends) if known_ends else 0.0
            results = [
                {"passage": p, "start": p.audio_start_sec, "end": None, "matched": None, "query": ""}
                for p in passages
            ]
            _fill_ends(results, duration, margin)
            for r in results:
                if r["start"] is None:
                    continue
                r["passage"].audio_end_sec = r["end"]
            all_results.extend(results)
        await session.commit()
    return all_results


async def slice_all(model_name: str, level: str | None, set_no: int | None, device: str, margin: float) -> list[dict[str, Any]]:
    global END_MARGIN_SEC
    END_MARGIN_SEC = margin
    compute_type = "int8_float16" if device == "cuda" else "int8"
    log.info("loading %s on %s (%s)", model_name, device, compute_type)
    model = WhisperModel(model_name, device=device, compute_type=compute_type)

    all_results: list[dict[str, Any]] = []
    async with async_session_factory() as session:
        q = select(ListeningPassage.level, ListeningPassage.set_no).distinct()
        if level:
            q = q.where(ListeningPassage.level == level)
        if set_no:
            q = q.where(ListeningPassage.set_no == set_no)
        exam_sets = sorted(set(row for row in (await session.execute(q)).all()))
        for lvl, sn in exam_sets:
            all_results.extend(await _slice_one_set(session, model, lvl, sn))
    return all_results


def _print_review_table(rows: list[dict[str, Any]]) -> None:
    # Force UTF-8 stdout so section/matched text render cleanly on Windows.
    if sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
        try:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
    print()
    hdr = f"{'level':5s} {'set':>3s} {'section':13s} {'#':>2s} {'start':>8s} {'end':>8s}  matched (whisper heard)"
    print(hdr)
    print("-" * len(hdr) * 2)
    for r in rows:
        p = r["passage"]
        s = f"{r['start']:.2f}" if r["start"] is not None else "—"
        e = f"{r['end']:.2f}" if r["end"] is not None else "—"
        matched = (r["matched"] or f"(NO MATCH for {r['query']!r})")[:70]
        print(f"{p.level:5s} {p.set_no:>3d} {p.section:13s} {p.index_in_section:>2d} {s:>8s} {e:>8s}  {matched}")
    print()
    misses = sum(1 for r in rows if r["start"] is None)
    print(f"匹配 {len(rows) - misses}/{len(rows)} passages"
          + (f"，{misses} 未命中需人工处理" if misses else ""))


async def _fix_one(level: str, set_no: int, section: str, index: int,
                   start: float | None, end: float | None) -> None:
    """Manual override for a passage the announcer regex missed, or when the
    automatic edges just feel wrong.

    Pass `--start` alone → end is inferred (next hit's start - margin, or the
    previous segment's end if none). Pass both `--start` and `--end` for full
    manual control. The neighboring passages' edges get mended so playback
    doesn't overlap.
    """
    from sqlalchemy import select as sqla_select
    async with async_session_factory() as session:
        passages = list((await session.scalars(
            sqla_select(ListeningPassage)
            .where(ListeningPassage.level == level, ListeningPassage.set_no == set_no)
            .order_by(ListeningPassage.id)
        )).all())
        target = next(
            (p for p in passages if p.section == section and p.index_in_section == index),
            None,
        )
        if target is None:
            log.error("no such passage: %s set %d %s#%d", level, set_no, section, index)
            return
        i = passages.index(target)
        prev = next((p for p in reversed(passages[:i]) if p.audio_start_sec is not None), None)
        nxt = next((p for p in passages[i + 1:] if p.audio_start_sec is not None), None)
        if start is not None:
            target.audio_start_sec = start
            if prev is not None:
                prev.audio_end_sec = max(prev.audio_start_sec or 0.0, start - END_MARGIN_SEC)
        if end is not None:
            target.audio_end_sec = end
        elif start is not None:
            if nxt is not None:
                target.audio_end_sec = max(start, nxt.audio_start_sec - END_MARGIN_SEC)
            elif prev is not None and prev.audio_end_sec is not None:
                target.audio_end_sec = prev.audio_end_sec
        await session.commit()
        log.info("fixed %s set %d %s#%d: start=%s end=%s",
                 level, set_no, section, index,
                 f"{target.audio_start_sec:.2f}" if target.audio_start_sec is not None else "—",
                 f"{target.audio_end_sec:.2f}" if target.audio_end_sec is not None else "—")


_CN_NUM = {"一": 1, "二": 2, "三": 3, "四": 4, "五": 5,
           "六": 6, "七": 7, "八": 8, "九": 9, "十": 10}


def _parse_hms_to_sec(s: str) -> float:
    parts = s.strip().split(":")
    if len(parts) == 2:
        return int(parts[0]) * 60 + float(parts[1])
    if len(parts) == 3:
        return int(parts[0]) * 3600 + int(parts[1]) * 60 + float(parts[2])
    raise ValueError(f"bad timestamp: {s!r}")


def _parse_header(line: str) -> tuple[str, int] | None:
    t = line.strip().rstrip("：:").strip()
    if not t:
        return None
    m = re.match(r"(cet[46])\s*(?:set\s*)?(\d+)", t, re.IGNORECASE)
    if m:
        return m.group(1).lower(), int(m.group(2))
    m = re.match(r"(四|六)级\s*第\s*([一二三四五六七八九十0-9]+)\s*套", t)
    if m:
        level = "cet4" if m.group(1) == "四" else "cet6"
        idx = m.group(2)
        set_no = int(idx) if idx.isdigit() else _CN_NUM.get(idx)
        return (level, set_no) if set_no else None
    return None


def _parse_timestamp_file(path: str) -> dict[tuple[str, int], list[tuple[float, float]]]:
    blocks: dict[tuple[str, int], list[tuple[float, float]]] = {}
    current: tuple[str, int] | None = None
    with open(path, "r", encoding="utf-8-sig") as f:
        for lineno, raw in enumerate(f, 1):
            line = raw.strip()
            if not line or line.startswith("#"):
                continue
            hdr = _parse_header(line)
            if hdr is not None:
                current = hdr
                blocks.setdefault(current, [])
                continue
            if current is None:
                raise ValueError(f"{path}:{lineno}: timestamp before any header: {raw!r}")
            if "-" not in line:
                raise ValueError(f"{path}:{lineno}: expected 'start-end', got {raw!r}")
            s_raw, e_raw = line.split("-", 1)
            start = _parse_hms_to_sec(s_raw)
            end = _parse_hms_to_sec(e_raw)
            if end <= start:
                raise ValueError(f"{path}:{lineno}: end ({end}) must be > start ({start})")
            blocks[current].append((start, end))
    return blocks


async def _apply_timestamps(path: str, dry_run: bool = False) -> list[dict[str, Any]]:
    """Read a manual-listening timestamp file and write start/end into the DB.

    Each block's N entries map 1:1 onto that (level, set_no)'s passages in
    id order. Refuses to run if counts disagree — the file is authoritative
    once written by hand, and a mismatch usually means new passages were
    seeded or the file is stale.
    """
    blocks = _parse_timestamp_file(path)
    if not blocks:
        log.error("no timestamp blocks parsed from %s", path)
        return []
    from sqlalchemy import select as sqla_select
    rows: list[dict[str, Any]] = []
    async with async_session_factory() as session:
        for (level, set_no), entries in sorted(blocks.items()):
            passages = list((await session.scalars(
                sqla_select(ListeningPassage)
                .where(ListeningPassage.level == level, ListeningPassage.set_no == set_no)
                .order_by(ListeningPassage.id)
            )).all())
            if not passages:
                log.warning("no passages in DB for %s set %d — skipping block", level, set_no)
                continue
            if len(passages) != len(entries):
                raise ValueError(
                    f"count mismatch for {level} set {set_no}: file has {len(entries)} "
                    f"timestamps but DB has {len(passages)} passages"
                )
            for p, (s, e) in zip(passages, entries):
                if not dry_run:
                    p.audio_start_sec = s
                    p.audio_end_sec = e
                rows.append({
                    "passage": p, "start": s, "end": e,
                    "matched": f"manual (from {os.path.basename(path)})",
                    "query": f"{p.section} {p.index_in_section}",
                })
        if not dry_run:
            await session.commit()
    return rows


def _cli() -> None:
    ap = argparse.ArgumentParser(description=__doc__ or "")
    ap.add_argument("--model", default="large-v3", help="tiny/base/small/medium/large-v2/large-v3")
    ap.add_argument("--level", default=None, help="cet4 / cet6 / omit for both")
    ap.add_argument("--set", dest="set_no", type=int, default=None, help="1/2/…, omit for all")
    ap.add_argument("--cpu", action="store_true", help="force CPU")
    ap.add_argument("--fix", action="store_true",
                    help="Manually patch one passage's start time (requires --level/--set/--section/--index/--start)")
    ap.add_argument("--section", default=None, choices=[*_SECTION_PATTERNS.keys(), None])
    ap.add_argument("--index", type=int, default=None)
    ap.add_argument("--start", type=float, default=None)
    ap.add_argument("--end", type=float, default=None)
    ap.add_argument("--end-margin", dest="end_margin", type=float, default=END_MARGIN_SEC,
                    help=f"Seconds to shave off the next hit's start when computing this segment's end (default {END_MARGIN_SEC})")
    ap.add_argument("--recompute-only", dest="recompute_only", action="store_true",
                    help="Skip whisper, just recompute end times from existing DB starts.")
    ap.add_argument("--from-file", dest="from_file", default=None,
                    help="Load manual timestamps (mm:ss-mm:ss per line under '<四|六>级第N套' headers) and write to DB.")
    ap.add_argument("--dry-run", dest="dry_run", action="store_true",
                    help="With --from-file: parse and print, but don't commit.")

    args = ap.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")

    if args.from_file:
        results = asyncio.run(_apply_timestamps(args.from_file, dry_run=args.dry_run))
        _print_review_table(results)
        return
    if args.fix:
        required = [("level", args.level), ("set", args.set_no),
                    ("section", args.section), ("index", args.index)]
        missing = [n for n, v in required if v is None]
        if missing:
            ap.error(f"--fix requires: {', '.join('--' + m for m in missing)} (and at least one of --start/--end)")
        if args.start is None and args.end is None:
            ap.error("--fix requires at least one of --start or --end")
        asyncio.run(_fix_one(args.level, args.set_no, args.section, args.index, args.start, args.end))
        return
    if args.recompute_only:
        results = asyncio.run(recompute_ends_only(args.end_margin, args.level, args.set_no))
        _print_review_table(results)
        return
    device = "cpu" if args.cpu else "cuda"
    results = asyncio.run(slice_all(args.model, args.level, args.set_no, device, args.end_margin))
    _print_review_table(results)


if __name__ == "__main__":
    _cli()
