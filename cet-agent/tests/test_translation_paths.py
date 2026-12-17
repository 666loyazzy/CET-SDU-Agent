"""Offline tests. No external model or learner database required."""

import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from backend.api import translation_paths as paths
from backend.progress.trail import TrailInput, client_facts
from backend.progress.translation import identify_repeats, summarize


def test_corpus():
    base = Path(__file__).parents[1] / "vocab-frontend"
    docs = json.loads((base / "src/views/translation/corpus.json").read_text("utf8"))
    assert len({d["id"] for d in docs}) == len(docs) == 8
    assert sum(len(d["sentences"]) for d in docs) == 39
    for d in docs:
        assert d["id"] == f"{d['book']}-{d['year']}{d['month']:02}-{d['set']}"
        assert (base / "public/translation-scans" / (d["id"] + ".png")).is_file()
        for line in d["sentences"]:
            assert line["focus"] in line["zh"]
            assert [o["method"] for o in line["options"]] == ["降级表达", "普通表达", "高级精准表达"]


def test_tree_evidence():
    def row(i, action, **data):
        event = TrailInput(level="cet4", module="translation", action=action, event_id=str(i),
                           data={"material_id":"cet4-202512-2", **data})
        return dict(id=str(i), at=f"2026-12-01T10:00:0{i}", **event.model_dump(exclude_none=True))

    stats = dict(own=2, hints=1, routes=[1,2,0])
    rows = [
        row(4,"complete",mode="passage",assisted=False),
        row(3,"review",mode="tree",tree={**stats,"improved":1}),
        row(2,"complete",mode="tree",tree=stats),
        row(1,"hint",mode="tree"),
    ]
    identify_repeats(rows)
    facts = client_facts(rows)
    assert not any(f["independent"] for f in facts)
    assert facts[2]["kind"] == "assisted" and facts[2]["path"] == "/translation?train=tree"
    info = summarize(facts)
    assert info["submitted"] == 1 and info["groups"] == []
    assert info["tree"]["own"] == 2 and info["tree"]["improved"] == 1
    assert info["tree"]["finished"] == 1
    with pytest.raises(ValidationError):
        row(5,"complete",mode="tree",tree={**stats,"text":"private"})
    first = row(0,"complete",mode="passage",assisted=False)
    first["data"]["grade"] = {"scores":{"meaning":5,"grammar":2,"vocabulary":2,"flow":2},"issues":[],"key":"g"}
    rows.append(first)
    identify_repeats(rows)
    info = summarize(client_facts(rows))
    assert info["independent"] == 1 and info["groups"][0]["mean"] == 11


@pytest.mark.asyncio
async def test_anchored_reviews(monkeypatch):
    async def generate(prompt, data, schema, check, tokens):
        if schema == paths.Comparison:
            result = schema(summary="初稿遗漏时间",next_step="核对时间",changes=[
                dict(index=0,before="walk",after="often walk",status="改善",reason="补充频率")])
            assert check(result) is None
            result.changes[0].index = 1
            assert check(result)
        else:
            result = schema(issues=[dict(index=0,quote="We walks",fix="We walk",reason="主谓一致")])
            assert check(result) is None
            result.issues[0].quote = "We run"
            assert check(result)
        return result

    monkeypatch.setattr(paths,"_generate",generate)
    await paths.translation_grammar(paths.GrammarRequest(lines=["We walks."]))
    await paths.compare_revision(paths.RevisionRequest(
        source="我们经常走路。我们喜欢走路。",original="We walk.",
        lines=["We often walk.","We enjoy walking."],borrowed=[False,True]))
    with pytest.raises(ValidationError):
        paths.RevisionRequest(source="我们走路。",original="We walk.",lines=["We walk.","We run."],borrowed=[False])
