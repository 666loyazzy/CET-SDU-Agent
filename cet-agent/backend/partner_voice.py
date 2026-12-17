"""Tone presets for speaking partners. No reference recording is mixed in."""

from __future__ import annotations

from dataclasses import dataclass
from io import BytesIO

import av


@dataclass(frozen=True)
class PartnerVoice:
    edge: str
    minimax: str
    edge_pitch: str
    minimax_pitch: int
    rate: float
    resonance: float
    # Centre frequency (Hz), Q, gain (dB).
    bands: tuple[tuple[int, float, float], ...]
    gain: float


PARTNER_VOICES = {
    # A buoyant pitch over a rounder, darker vowel sound.
    "cet-nailong": PartnerVoice(
        edge="en-US-GuyNeural", minimax="English_Resonant_Man",
        edge_pitch="+52Hz", minimax_pitch=5, rate=0.94, resonance=0.86,
        bands=((495, 1.3, 4), (965, 2.1, 7), (1740, 1.4, -7), (4100, 0.9, -3)),
        gain=-2.0,
    ),
    # The clean vocal at the start of the reference is mostly 290–350 Hz.
    "cet-taffy": PartnerVoice(
        edge="en-US-AriaNeural", minimax="English_UpbeatWoman",
        edge_pitch="+57Hz", minimax_pitch=5, rate=0.96, resonance=1.09,
        bands=((700, 2, 3), (1170, 2, 3), (3000, 1.3, 1), (5300, 0.9, -3)),
        gain=-0.5,
    ),
    # Match the teacher's brisk delivery and ~235 Hz median in the dialogue.
    # Use a multilingual speaker so Chinese explanations keep the same timbre.
    "cet-xiaoyan": PartnerVoice(
        edge="en-US-AvaMultilingualNeural", minimax="English_CalmWoman",
        edge_pitch="+12Hz", minimax_pitch=2, rate=1.09, resonance=1.025,
        bands=((370, 1.2, 1.8), (700, 1.65, -2), (1400, 1.8, -1.5),
               (2800, 1.4, 3.3), (4400, 1.6, 1.5)),
        gain=1.0,
    ),
}


def render_partner_voice(audio: bytes, profile: PartnerVoice) -> bytes:
    """Shape a mono TTS clip in memory, compensating for the pitch shift's tempo change."""
    result = BytesIO()
    with av.open(BytesIO(audio), format="mp3") as src, av.open(result, "w", format="mp3") as dst:
        stream = src.streams.audio[0]
        rate = stream.codec_context.sample_rate
        output = dst.add_stream("libmp3lame", rate=rate)
        output.layout = "mono"
        output.bit_rate = 96000
        graph = av.filter.Graph()
        graph.threads = 1
        graph.link_nodes(
            graph.add_abuffer(template=stream),
            graph.add("asetrate", str(round(rate * profile.resonance))),
            graph.add("aresample", str(rate)),
            graph.add("atempo", str(1 / profile.resonance)),
            graph.add("highpass", "f=90"),
            *(graph.add("equalizer", f"f={freq}:t=q:w={q}:g={gain}")
              for freq, q, gain in profile.bands),
            graph.add("volume", f"{profile.gain}dB"),
            graph.add("alimiter", "limit=0.88:level=0:latency=1"),
            graph.add("aformat", "sample_fmts=fltp:channel_layouts=mono"),
            graph.add("abuffersink"),
        )
        graph.configure()

        def drain() -> None:
            while True:
                try:
                    frame = graph.pull()
                except (av.error.BlockingIOError, av.error.EOFError):
                    break
                for packet in output.encode(frame):
                    dst.mux(packet)

        for frame in src.decode(stream):
            graph.push(frame)
            drain()
        graph.push(None)
        drain()
        for packet in output.encode(None):
            dst.mux(packet)
    return result.getvalue()
