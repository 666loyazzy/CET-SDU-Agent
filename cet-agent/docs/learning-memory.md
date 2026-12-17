# 阅读与作文学习记忆（LangMem）

LangMem 已用于 AI 阅读生成、作文出题和作文评分后的复习提示，保留现有数据库作为成绩和诊断的事实来源。进度统计与画像计算不变。它提供诊断记忆的提取、持久化和按条件召回，尚不是全站的跨会话记忆系统。

## 阅读使用流程

1. 完成一份新的阅读材料，完成可选的两步诊断并揭晓解析。跳过、未完成或重复材料的诊断不进入记忆来源。
2. 在 AI 阅读页面选择级别、题型和主题，主动开启学习记忆后生成。普通请求默认 `use_memory=false`。
3. 服务端从近 90 天、同级别同题型的有效首次诊断中，每次最多选择 5 条待提取来源。LangMem 返回结构化的来源编号、观察类型与建议训练方向。
4. 通过来源检查的条目保存在 SQLite。生成最多召回 5 条最新有效记忆，并读取用户已保存的兴趣话题与反馈详略偏好。显式选择的级别、题型和主题优先。
5. 新材料保存本次使用的上下文，页面可展示采用的记忆和偏好。历史材料中的上下文是当时的记录，不会随之后忽略记忆而改写。

启用记忆的请求绕过公共阅读候选池，现场生成材料；该请求也不会补充公共池。没有可用诊断时仍可参考已保存偏好；两者都没有时按普通条件生成。

## 作文使用流程

作文页默认关闭记忆。主动开启后，AI 出题和作文评审请求携带 `use_memory=true`，用途分别为：

- **出题**：参考同级别历史评审中经校验的训练方向，设计新的作文题。明确选择主题或填写自定义要求时，不使用已保存的兴趣偏好；未指定时可将兴趣作为额外参考。题材和自定义要求优先，不把历史原稿或评审内容直接作为新题。
- **评审后的复习提示**：先完成现有标准评分，再关联历史记忆与本次最终评审中的同类有效证据。只有本次也出现对应类别、且引用可在本次原稿中核验时，才追加复习提示。已保存的反馈详略偏好只控制这些追加提示的解释详略，不改变原有评审。

评分图不接收历史记忆，原有评分标准、总分和五维评分计算不变。历史中的某个问题不会成为本次扣分理由。同类别关联只表示值得一起检查，不能证明具体错误再次发生；本次未匹配到同类证据也不能证明问题已经解决。

记忆来源限于近 90 天、同级别、已经保存的作文最终评审。语言与任务分组中，只有 `grammar`、`task`、`content`、`coherence` 类别、非空解释且引用能在原稿中精确匹配的意见可用。词汇与表达建议不纳入作文记忆。相同题目、相同原稿只取最新评审；如果最新评审没有有效意见，旧意见也不再召回。评审当前原稿时排除相同题文的历史记录，避免将重评本身当作新的历史证据。

每次最多处理 5 篇待提取作文，每篇由 LangMem 选择最多 1 条经校验的意见，最多召回 5 条有效记忆。忽略状态与题文身份关联，同题同文再次评审不会自动恢复被忽略的记忆。作文与阅读在存储和接口中隔离，不会互相作为训练依据。

作文出题响应返回 `learning_context`，由当前页面展示，本版没有单独保存出题历史。有效作文评审在标准评分完成后先发送 `memory_status` 提示正在整理，再发送 `learning_context` SSE 事件，并将本次参考信息与复习提示保存到诊断快照。保存失败仍沿用原诊断的“未保存”提示，不假装已进入历史。无效作文不提取记忆，也不生成这类提示。

## 分层与校验

| 内容 | 维护方式 |
|---|---|
| 显式偏好 | 读取 `learner_profile_settings`，不由 LangMem 推断或覆盖 |
| 原始作答与诊断 | 阅读保留在 `reading_attempts`、`reading_diagnoses`；作文保留在 `writing_diagnoses`，不改分、不改原始评审 |
| 结构化学习记忆 | `create_memory_manager` 提取，程序验证后写入 `learning_memories` |
| 本次使用上下文 | 阅读保存到 `content_json.learning_context`；作文评审保存到诊断快照的 `learning_context`，用于说明当时依据 |

阅读提取使用 Pydantic schema，只允许 `source_attempt_id`、`cause`、`focus`。服务端再次检查来源属于本次待提取集合、观察类型与源记录完全一致、训练方向属于该观察与题型允许的范围。模型虚构来源、改变观察类型或选择不允许的方向时，条目不入库。

作文提取只允许选择给定来源、证据编号和类别。服务端核对编号与源证据，以及类别是否一致；不接受模型编造的引用、解释或能力判断。记忆保存原证据和待核对的模板摘要，供用户查看与忽略。

展示摘要采用程序模板，明确保留辅助作答条件与不确定性，不保存模型自由发挥的能力判断。例如“提供依据后答对”仍说明可能受到重复作答影响，不变成“定位能力差”。阅读提取输入仅包括有限的结构化观察；作文提取使用筛选后的评审证据，不发送全文历史作为上下文。

阅读首次提交在完整历史中确定，再应用 90 天窗口。召回检查来源仍有效、来源校验值匹配、条目未被忽略；超出范围的旧记忆保留在库中，但不会用于本次请求。当前使用模块、级别、题型、时间和来源过滤，没有向量相似度检索。

## 配置与运行

安装或升级依赖后重启后端，启动时自动创建新表；前端需重新构建。

```powershell
uv sync
cd vocab-frontend
npm run build
cd ..
uv run python -m backend.main
```

```dotenv
MEMORY_ENABLED=true
MEMORY_API_KEY=
MEMORY_BASE_URL=
MEMORY_MODEL=
```

- 服务端默认启用，阅读和作文页面仍需主动选择参考记忆。
- 三个通道字段为空时，分别回退 `OPENAI_API_KEY`、`OPENAI_BASE_URL`、`OPENAI_MODEL`。模型及兼容端点必须支持标准工具调用；仅支持文本 JSON 输出不一定足够。
- 当前锁定 LangMem 0.0.30，使用 `langchain-openai` 和 `create_memory_manager` 的独立提取接口。业务层负责 SQLite 存储与召回，无需外部 LangGraph Store 或向量数据库。
- 新记忆按需提取，会增加模型调用。提取外层时间上限为 22 秒；阅读记忆生成请求总上限为 175 秒，普通阅读生成保持 150 秒。作文记忆准备整体最多等待 25 秒，继续使用原有出题与评分服务；该上限不代表完整作文评分的耗时上限。
- 设置 `MEMORY_ENABLED=false` 后，请求不会读取记忆参与出题或生成评审后的记忆提示；不会删除已有记忆或原始学习记录。

## 失败处理与忽略记忆

新记忆提取超时、模型端点不兼容或运行失败时，保留使用有效已存记忆与偏好的机会；没有可用上下文则回退普通流程，并返回说明。记忆上下文准备发生其他异常时也降级。作文记忆失败不会改写或丢弃已完成的标准评分。出题与评审仍依赖各自原有模型服务，记忆降级不保证这些服务故障时也能成功。

用户可以查看当前范围的记忆并选择忽略。忽略仅影响以后召回，保留原诊断和成绩，也不回写画像统计。忽略状态不会被并发提取重新开启。已生成材料中保存的历史上下文仍可回看。

## 接口

- `POST /api/reading/exercises`：在原请求上增加可选 `use_memory: true`。
- `GET /api/memory/reading?level=cet4&exercise_type=careful_reading`：返回服务是否启用及最多 5 条有效记忆；仅查询，不触发提取。
- `DELETE /api/memory/reading/{memory_id}`：标记忽略，成功返回 204；不会删除源作答或更改成绩。
- `POST /api/writing/generate-topic`：可选 `use_memory: true`，响应附本次出题上下文。
- `POST /api/writing/review-stream`：可选 `use_memory: true`；评分完成后，`learning_context` SSE 事件附本次参考信息和 `follow_up` 复习提示。
- `GET /api/memory/writing?level=CET-4`：查看当前级别最多 5 条有效作文记忆；仅查询，不提取。
- `DELETE /api/memory/writing/{memory_id}`：忽略作文记忆，成功返回 204；原诊断与成绩保留。

`learning_context` 包含 `status`（`used`、`empty`、`unavailable`）、说明、采用的记忆和偏好。作文评审另含 `follow_up`。`used` 表示有可用参考信息，不代表题目质量或训练效果已获验证；作文评审中也不表示记忆参与了打分。

## 当前边界

- 沿用本地单用户约定，未增加账号体系。
- 阅读与作文已使用各自的诊断记忆；阅读/听力补充诊断另有可选的历史训练线索，见下节。发音教学使用浏览器会话内的独立历史摘要；Luna 对话与聊天未接入 LangMem。没有全站任务记忆、向量检索或统一长期能力模型。
- 训练方向仍是待验证的建议，没有与后续答题建立自动复测、延迟复测和能力更新关系。
- 作文未实现修改稿对比、问题解决判定或长期能力分；历史与本次评审同类别的意见仍需核对具体含义。
- 当前仍需人工核验真实模型的工具调用兼容性、生成内容和教学价值。开发测试使用响应替身，不以调用真实付费模型作为自动测试步骤。

## 阅读与听力补充分析记忆

原有阅读两步诊断和作文评审记忆继续使用各自来源。新增多角度补充分析采用独立命名空间 `diagnosis_reading` / `diagnosis_listening`，不会替换原诊断，或将多模型意见写成已确认的能力弱项。

- 用户在补充分析旁主动勾选“附带历史训练线索”，默认不选；诊断先独立完成，再附带历史线索。
- 来源需为近 90 天、同级别同题型的作答和已保存报告，排除当前作答；原题、作答不存在或尚未揭晓时不能召回。
- 只有模型角色引用了可在原文中核对的片段，才可提供候选训练方向；规则兜底和无可核对引用的报告不写入记忆。核对引用并不证明归因正确。
- LangMem 只接收来源标识与允许的原因代码，不接收题文、答案或录音；只能从提供的原因中选择，每次最多处理 5 条，返回最多 5 条。报告/原题变化导致来源哈希失效，用户忽略的条目不会重新启用。
- `MEMORY_ENABLED=false` 禁止提取和使用这些线索；模型失败保留当前诊断。已有线索仍可查看、忽略。
- 阅读沿用本地默认用户检查；听力沿用现有单用户数据模型，尚不是多用户身份隔离系统。

接口：

- `POST /api/{reading|listening}/attempts/{attempt_id}/questions/{q_no}/supplemental-diagnosis?use_memory=true`：补充报告及历史线索。
- `GET /api/memory/diagnosis?module=reading&level=cet4&exercise_type=careful_reading`：仅查询，不提取。
- `DELETE /api/memory/diagnosis/{memory_id}`：忽略，不删除原作答。

发音教学的历史摘要另按浏览器会话隔离，默认关闭，并受同一全局开关控制。它没有写入 LangMem 或全局能力画像，详见 [发音训练](pronunciation.md)。

## 验证命令

```powershell
uv run pytest tests/test_learning_memory.py tests/test_reading_memory_integration.py -q
uv run pytest tests/test_writing_memory.py tests/test_writing_memory_integration.py -q
cd vocab-frontend
npm run test:unit -- --run src/components/__tests__/ReadingMemoryPanel.spec.ts src/components/__tests__/ReadingAi.spec.ts
npm run test:unit -- --run src/components/__tests__/WritingMemory.spec.ts src/components/__tests__/WritingDiagnosisPanel.spec.ts
npm run build
```

实现入口：`backend/learning_memory.py`、`backend/writing/memory.py`、`backend/api/memory.py`、`backend/reading/service.py`、`backend/api/writing.py`。官方参考：[LangMem](https://github.com/langchain-ai/langmem)、[提取接口源码](https://github.com/langchain-ai/langmem/blob/main/src/langmem/knowledge/extraction.py)。
