from __future__ import annotations

import re
from typing import Annotated, Literal, get_args

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.routing import APIRoute
from pydantic import BaseModel, ConfigDict, Field, model_validator

from backend.api.pronunciation import owner
from backend.api.translation import _generate

PRIVATE = {"Cache-Control": "private, no-store"}
HAN = r"[\u3400-\u9fff]"
END = re.compile(r"""[。！？]+[”’」』"']*""")
WORD = r"[A-Za-z]+(?:[-'’][A-Za-z]+)*"
Phrase = Annotated[str, Field(max_length=120, pattern=rf"^{WORD}(?: {WORD}){{0,9}}$")]
Method = Literal["降级表达", "普通表达", "高级精准表达"]


class PrivateRoute(APIRoute):
    def get_route_handler(self):
        handler = super().get_route_handler()

        async def handle(request: Request) -> Response:
            try:
                response = await handler(request)
            except RequestValidationError:
                if request.url.path.endswith("/compare"):
                    raise HTTPException(422, "请检查英文初稿和修改稿的长度及分句。", headers=PRIVATE) from None
                detail = (
                    "请提供 1 至 8 层英文试译，每层最多 1600 个字符。"
                    if request.url.path.endswith("/grammar")
                    else "请输入不超过 550 字的中文原文。"
                )
                raise HTTPException(422, detail, headers=PRIVATE) from None
            except HTTPException as exc:
                exc.headers = {**(exc.headers or {}), **PRIVATE}
                raise
            response.headers.update(PRIVATE)
            return response

        return handle


router = APIRouter(
    tags=["translation-paths"], dependencies=[Depends(owner)], route_class=PrivateRoute
)


def split_sentences(source: str) -> list[str]:
    sentences = []
    start = 0
    for match in END.finditer(source):
        sentences.append(source[start:match.end()].strip())
        start = match.end()
    if tail := source[start:].strip():
        sentences.append(tail)
    return sentences


def words(text: str) -> tuple[str, ...]:
    return tuple(re.findall(r"[a-z0-9]+", text.casefold()))


class Model(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, str_strip_whitespace=True)


class ParagraphRequest(Model):
    source: str = Field(min_length=1, max_length=550)


class TranslationOption(Model):
    method: Method
    idea: str = Field(min_length=14, max_length=34, pattern=r"^[\u3400-\u9fff，。！？、“”‘’（）《》：]+$")
    hint: Phrase
    en: str = Field(min_length=2, max_length=2000, pattern=r"[A-Za-z]")
    reason: str = Field(max_length=100, pattern=HAN)
    grammar: str = Field(max_length=140, pattern=HAN)
    aliases: list[Phrase] = Field(max_length=3)

    @model_validator(mode="after")
    def check_english(self):
        if re.search(HAN, self.en) or not re.search(r"""[.!?]["'”’)]*$""", self.en):
            raise ValueError("需要完整的英文译句。")
        pattern = rf"(?<![A-Za-z0-9'’-]){re.escape(self.hint)}(?![A-Za-z0-9'’-])"
        if not re.search(pattern, self.en) or words(self.en) == words(self.hint):
            raise ValueError("提示应逐字摘录本档译句里的完整单词或连续短语。")
        if not re.search(HAN, self.idea):
            raise ValueError("提示思路必须包含中文。")
        if not set(re.findall(r"[a-z]+", self.grammar.lower())).intersection(words(self.en)):
            raise ValueError("语法自查要结合本档译句中的英文。")
        return self


class Sentence(Model):
    zh: str = Field(max_length=550, pattern=HAN)
    focus: str = Field(min_length=2, max_length=9, pattern=r"^[\u3400-\u9fff]+$")
    options: list[TranslationOption] = Field(min_length=3, max_length=3)
    pick: int = Field(default=1, ge=1, le=1)

    @model_validator(mode="after")
    def check_alternatives(self):
        if self.focus not in self.zh:
            raise ValueError("关键片段必须出自本句。")
        if tuple(o.method for o in self.options) != get_args(Method):
            raise ValueError("表达档位或顺序不符。")
        if len({words(o.en) for o in self.options}) != 3:
            raise ValueError("三档译句必须不同。")
        for field in ("idea", "reason"):
            if len({getattr(o, field) for o in self.options}) != 3:
                raise ValueError("三档的思路和取舍必须各有侧重。")
        phrases = [words(p) for o in self.options for p in (o.hint, *o.aliases)]
        if len(set(phrases)) != len(phrases):
            raise ValueError("同一句的提示与别名不能重复或混档。")
        return self


class Paragraph(Model):
    title: str = Field(max_length=24, pattern=HAN)
    sentences: list[Sentence] = Field(min_length=2, max_length=8)


PROMPT = (
    "输入的 sentences 已按原文切句。title 用简短中文概括整段。"
    "sentences 必须与输入逐项对应，每项 zh 原样复制原句，保留标点、引号和空格，不增删或调序。"
    "每句只选一个学生可能写不出的关键词或紧凑短语作为 focus，从本句连续摘取 2 至 9 个汉字。"
    "options 按顺序给出三档同义表达，method 依次固定为降级表达、普通表达、高级精准表达。"
    "三档解决的是同一个 focus，必须真正替换这个词的英文说法，不可只换主语、时态、语序、"
    "句型或标点。降级用中学熟词、简单动作或解释绕开难词，普通用常见的自然搭配，"
    "高级精准用符合语境的地道说法，避免故作复杂。"
    "例如“更深入了解”可依次用 learn more about、gain a deeper understanding of、"
    "gain deeper insight into。不得把示例照搬到不同含义的原句。"
    "每档 idea 仅用 14 至 34 字中文给学生具体的构思提示，不含英文、答案或评价。"
    "en 为自然、完整、可独立使用的英文译句，以英文句末标点结束。三档都要忠实保留原句"
    "的对象、数字、时间、范围、否定、条件和因果。前后句指代要清楚，任意换档也能连成全文。"
    "hint 只摘取 en 内直接表达 focus 的 1 至 10 个连续英文单词，大小写一致，不给整句或省略号。"
    "reason 简明解释该档词义和搭配。降级档必须具体点明简化后可能弱化的意思或语气，"
    "若意思完整，说明用熟词需补足什么语境或多写哪些信息。不得把低档当作错误示例。"
    "grammar 用简短中文指出一条可操作的语法自查，逐字引用本档 en 中有关的英文词或短语。"
    "aliases 给 0 至 3 条同档可接受的同义词组或自然变形，每条仅含 1 至 10 个英文词，"
    "不重复 hint，不与别档重合。pick 省略即可，需要时固定为 1。"
)


@router.post("/translation-paths/paragraph")
async def translation_paragraph(request: ParagraphRequest) -> Paragraph:
    sentences = split_sentences(request.source)
    if not 2 <= len(sentences) <= 8 or any(not re.search(HAN + "{2}", s) for s in sentences):
        raise HTTPException(422, "请输入 2 至 8 句中文，每句至少含两个连续汉字。")

    def check(result: Paragraph) -> str | None:
        if [item.zh for item in result.sentences] != sentences:
            return "请按原顺序逐句保留输入 sentences，每项的 zh 必须与原句完全一致。"
        for item in result.sentences:
            if not re.search(
                "弱|少|偏|但|没|不|未|略|欠|难|笼统|语气|口语|代价|补|依靠|要靠|语境|弱化",
                item.options[0].reason,
            ):
                return "降级表达的 reason 须点明简化后可能弱化的意思，或需要补足的语境。"
        return None

    return await _generate(PROMPT, {"sentences": sentences}, Paragraph, check, 8192)


class GrammarRequest(Model):
    model_config = ConfigDict(str_strip_whitespace=False)
    lines: list[Annotated[str, Field(max_length=1600)]] = Field(min_length=1, max_length=8)

    @model_validator(mode="after")
    def check_input(self):
        if not any(re.search(r"[a-zA-Z]", line) for line in self.lines):
            raise ValueError("请先写下英文试译。")
        return self


class GrammarIssue(Model):
    model_config = ConfigDict(str_strip_whitespace=False)
    index: int = Field(ge=0, le=7)
    quote: str = Field(max_length=1600, pattern=r"[A-Za-z]")
    fix: str = Field(max_length=1600, pattern=r"[A-Za-z]")
    reason: str = Field(max_length=140, pattern=HAN)

    @model_validator(mode="after")
    def check_change(self):
        if re.search(HAN, self.quote + self.fix) or self.quote.strip() == self.fix.strip():
            raise ValueError("必须提供英文原词和实际的局部改动。")
        if re.search(r"更地道|更自然|更高级|更优美|更简洁|更流畅|润色|风格|文采|更正式", self.reason):
            raise ValueError("只检查有依据的语法错误。")
        return self


class GrammarReview(Model):
    issues: list[GrammarIssue] = Field(max_length=12)


GRAMMAR_PROMPT = (
    "这是学生主动提交的英文试译。只检查英文语法，可结合上下文判断时态或指代。"
    "lines 的每个元素代表一层试译，可能含多句或留空。跳过空白层，保留原数组下标。"
    "只报告有明确依据的主谓一致、动词形式、时态、数、冠词、代词、介词或句法错误。"
    "尊重可接受的英语变体，语法成立的简单表达无需改动。禁止润色、换高级词、"
    "评价译意、补充事实或生成改写后的全文。不确定就略过，绝不编造错句。"
    "仅返回 issues 数组，最多 12 条。没有明确错误时返回 {\"issues\":[]}。"
    "每条 index 是原始 lines 中从 0 起的下标。quote 逐字复制该层最短但足以定位的连续"
    "英文片段，保留大小写、标点、空格，不加引号或省略号，不跨层。fix 只给该片段"
    "修改后的英文，尽量少改动，保留原意和语气。若需增删单词，引用相邻词作为定位。"
    "reason 用简明中文说明具体语法规则。相同位置的问题合并为一条，不能重复。"
)


@router.post("/translation-paths/grammar")
async def translation_grammar(request: GrammarRequest) -> GrammarReview:
    def check(result: GrammarReview) -> str | None:
        seen = set()
        for issue in result.issues:
            if issue.index >= len(request.lines) or issue.quote not in request.lines[issue.index]:
                return "请按 lines 从零开始的原下标，逐字引用对应层已经存在的英文片段。"
            key = (issue.index, issue.quote)
            if key in seen:
                return "同一层相同引文只保留一次。"
            seen.add(key)
        return None

    return await _generate(GRAMMAR_PROMPT, {"lines": request.lines}, GrammarReview, check, 3200)


class RevisionRequest(Model):
    source: str = Field(min_length=1, max_length=550, pattern=HAN)
    original: str = Field(min_length=1, max_length=3500, pattern=r"[a-zA-Z]")
    lines: list[Annotated[str, Field(min_length=1, max_length=1600)]] = Field(min_length=2, max_length=8)
    borrowed: list[bool] = Field(min_length=2, max_length=8)

    @model_validator(mode="after")
    def same_length(self):
        if len(self.lines) != len(self.borrowed) or sum(map(len, self.lines)) > 6000:
            raise ValueError("invalid revision")
        return self


class Difference(Model):
    index: int = Field(ge=0, le=7)
    before: str = Field(max_length=300)
    after: str = Field(min_length=1, max_length=300)
    status: Literal["改善", "仍需修改", "表达变化"]
    reason: str = Field(max_length=180, pattern=HAN)


class Comparison(Model):
    summary: str = Field(max_length=300, pattern=HAN)
    changes: list[Difference] = Field(max_length=8)
    next_step: str = Field(max_length=180, pattern=HAN)


@router.post("/translation-paths/compare")
async def compare_revision(request: RevisionRequest) -> Comparison:
    def check(result: Comparison) -> str | None:
        for change in result.changes:
            i = change.index
            if (i >= len(request.lines) or change.after not in request.lines[i]
                    or change.before not in request.original):
                return "必须逐字引用初稿及对应句的修改稿，新增信息可将 before 留空。"
        return None

    return await _generate(
        "按中文原文 source 对比英语初稿 original 和逐句修改稿 lines。"
        "用中文总结意义准确性、用词、语法与衔接的具体变化，给一个下次独立训练建议。"
        "changes 只列有依据的变化，index 为修改稿从 0 开始的句序号，before、after 逐字摘录。"
        "初稿漏译时 before 可留空。borrowed=true 的对应句采用参考译文，仅作示范。"
        "不打分，不推断能力提升，词汇复杂程度不代表质量。",
        request.model_dump(), Comparison, check, 2400,
    )
