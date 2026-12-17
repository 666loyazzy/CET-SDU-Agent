# 四六级游戏中心 · 存档、结算与接口契约 v1

**状态为设计稿。** 这里的 `/api/games` 路径、表和返回值供三人开发时对照。配套的[关卡格式和三份样例](levels.md)定义内容制作规则。以下接口以本地 FastAPI + SQLite 为运行环境，外部文本、向量和语音额度均为零时，三个游戏仍可开局、通关和复习。

## 1. 第一天怎样并行

| 负责人 | 第一份可交付结果 | 先用什么联调 |
| --- | --- | --- |
| 你 · 电台与统一后端 | 读取关卡、开局、续玩、提交和结算。录好首段广播并核对两个时间点 | [电台关卡](radio.example.json) 与第 3 节的同段两题请求 |
| 成员二 · 大厅与守卫战 | 三个入口、挖空输入、通用查词浮层、音效和结算卡 | 第 3 节的大厅、拼写题和结算数据。用本地模拟返回值先做交互 |
| 成员三 · 侦探与剧本库 | 关卡导入校验、查询已发布版本、只读线索栏、两条调查路线和两个结局 | [侦探关卡](detective.example.json) 与第 3 节的节点投影，先用样例替代数据库 |

三人先锁定 `game / level / key / version`、动作名称、当前画面字段及错误码。成员三提供按关卡版本读取内容的方法，你负责用它推进游戏并返回当前画面，成员二维护前端共用请求类型与模拟响应。首日最后用一次“开局 → 选择 → 刷新 → 再次提交同一请求”核对结果。联调前各自使用同一份固定样例。

## 2. 游戏接口

所有路径都以 `/api/games` 开头。日期时间返回 UTC 的 ISO 8601 字符串。用户由后端按现有本机约定取 `user_id=1`。用于开局的 `scenario_id` 为数据库中**特定关卡版本**的整数 ID，`run_id` 为一局的整数 ID。

| 方法及路径 | 输入 | 返回与约束 |
| --- | --- | --- |
| `GET /lobby?level=cet4` | 必填级别，可加 `game` 和 `q` | 当前级别的游戏、推荐关卡、可续玩的局、经验值。关键词检索只走本地 |
| `POST /runs` | `request_id, scenario_id, level` | 新开一局并返回首屏。新局只接受同级已发布关卡。重试同一个请求返回原局 |
| `GET /runs/{run_id}` | 局号 | 返回最近已提交的快照，已结算时直接返回结果。纯读取 |
| `POST /runs/{run_id}/actions` | `request_id, revision, action, payload` | 校验动作、判题、存档，返回推进后的快照。到终点时一次性结算 |
| `GET /runs/{run_id}/audio/{clip_id}` | 本局可访问的片段 | 读取这个版本的 MP3，支持 Range。找不到资源时返回 `404 audio_missing` |
| `POST /generation-jobs` · 可选 | `request_id, game, level, tags` | 仅侦探和电台。明确请求补充主题时先查已有内容和同类任务，再按预算入队 |
| `GET /generation-jobs/{job_id}` · 可选 | 任务号 | 查进度和已发布关卡 ID。刷新状态只读，无自动重试 |

开局、抽词、判题、存档、结算都通过上述游戏接口完成。首次进入拼写题时由后端选词和挖空，前端拿到 `task_id, masked, zh` 就能展示。收藏沿用 `POST /api/saved-words`，见第 5 节。

### 动作清单

| action | payload | 何时使用 |
| --- | --- | --- |
| `advance` | `{node_id}` | 读完一段侦探对话 |
| `choose` | `{node_id, option_id}` | 选择调查路线或做推理判断。后端按当前节点确定去向 |
| `lookup` | `{source_id, word}` | 当前或已读的对话节点、已提交的广播片段中查词。返回 `feedback` 中的句中义，保留原位置并记录待巩固词 |
| `spell` | `{task_id, letters}` | 提交依次填入的字母，忽略大小写。每题只有一次首次判定 |
| `reveal`、`timeout` | `{task_id}` | 查看答案或超时。结束这道拼写题，返回完整单词，安排延迟复习 |
| `skip_side` | `{node_id}` | 结束当前支线。未答题目不计分 |
| `save_radio` | `{clip_id, position_ms, answers}` | 保存播放位置和选项草稿。允许只答一部分，原文保持隐藏 |
| `submit_radio` | `{clip_id, answers}` | 一次提交当前片段全部题目，按题返回正确选项、解释和整段原文 |
| `next_clip` | `{clip_id}` | 已提交且还有下一段时，进入下一段 |
| `abandon` | `{}` | 主动放弃，关闭当前局。普通返回大厅保留续玩入口 |

查词时，`source_id` 指本局已读的 `node_id` 或已提交的 `clip_id`，例如 `{"source_id":"case","word":"label"}`。成功后 `feedback` 为 `{"type":"lookup","word":"label","zh":"标签"}`。重复点击同一处高亮词复用已取得的释义。另行收藏时，生词本接口的数字 `source_id` 使用局号。草稿保存和答题请求按顺序发送，避免迟到草稿覆盖已提交的答案。

## 3. 前端可以直接照用的返回值

以下 ID 是联调用的示例值。大厅返回每个关卡的最近已发布版本，另列可续玩的旧版本局。

```json
{
  "level": "cet4",
  "xp": 40,
  "games": ["defender", "detective", "radio"],
  "scenarios": [
    {"scenario_id": 17, "game": "detective", "title": "开馆前十五分钟", "key": "map_m17", "version": 1, "played": false}
  ],
  "resumable": [],
  "generation_enabled": false
}
```

以 `{"request_id":"open-17","scenario_id":17,"level":"cet4"}` 开局。所有快照固定包含以下外层字段，未产生的反馈和结算为 `null`。已经读过的线索由后端按本局经过的路线重建。

```json
{
  "run_id": 81,
  "revision": 0,
  "scenario_id": 17,
  "game": "detective",
  "level": "cet4",
  "status": "active",
  "view": {
    "type": "line",
    "node_id": "case",
    "scene": "gallery",
    "speaker": "Nora",
    "text": "We open in fifteen minutes. The label says M17, but the map on display is a copy. Where's the original?",
    "words": ["label", "display", "original"],
    "history": []
  },
  "feedback": null,
  "result": null
}
```

侦探 `advance` 后，`view` 变为选择题。每次只发当前画面可见字段，服务器保管选项去向、评分依据、未来情节与未查释义。

```json
{
  "type": "choice",
  "node_id": "investigate",
  "scene": "gallery",
  "prompt": "Who might know how to read the tracking slips?",
  "options": [
    {"id": "a", "text": "Ask the desk clerk."},
    {"id": "b", "text": "Call the photographer."}
  ],
  "history": [{"node_id": "case", "speaker": "Nora", "text": "We open in fifteen minutes. The label says M17, but the map on display is a copy. Where's the original?", "words": ["label", "display", "original"]}]
}
```

守卫战 `view` 和答题请求如下。侦探支线共用 `type=spell`、`task_id`、`masked`、`zh`，附带 `node_id, scene, prompt, history`，波次和生命值仅用于守卫战。

```json
{
  "type": "spell", "task_id": "w1_q1", "masked": "p_rm_ssion", "zh": "许可，允许",
  "wave": 1, "lives": 3, "position": 1, "total": 15
}
```

```json
{"request_id":"spell-1","revision":0,"action":"spell","payload":{"task_id":"w1_q1","letters":"ei"}}
```

电台播放页的 `view` 如下。提交同一段的两道题时使用题目 ID 到选项 ID 的映射。

```json
{
  "type": "radio", "clip_id": "morning", "position_ms": 0, "answers": {},
  "audio_url": "/api/games/runs/82/audio/morning",
  "questions": [
    {
      "id": "west_park",
      "prompt": "A passenger bound for West Park is walking towards Bay 6. What should you tell her?",
      "options": [
        {"id": "a", "text": "Take the coach and get off at its first stop."},
        {"id": "b", "text": "Go back to platform two for the local train."},
        {"id": "c", "text": "Buy a new ticket before boarding the coach."}
      ]
    },
    {
      "id": "airport",
      "prompt": "Which message should you send to an airport passenger with a reserved seat?",
      "options": [
        {"id": "a", "text": "Your coach leaves at 8:10 and your seat is reserved."},
        {"id": "b", "text": "Take the 8:25 train and pay for a new ticket."},
        {"id": "c", "text": "Your 8:15 coach accepts the ticket but not the seat reservation."}
      ]
    }
  ]
}
```

```json
{
  "request_id": "send-82-1", "revision": 0, "action": "submit_radio",
  "payload": {"clip_id": "morning", "answers": {"west_park": "b", "airport": "c"}}
}
```

已提交的电台画面保留原字段，改为 `type=radio_review`，追加 `transcript`、可点的 `words` 和各题 `grade`。最后一段立即结算，允许在该画面复听、查词和收藏。侦探保留结局与已读线索，守卫战显示波次和剩余生命。局状态从 `active` 变为 `finished` 或 `abandoned`。以下是本例快照中的 `result`。

```json
{"outcome":"completed","correct":2,"assessed":2,"assisted":0,"score":100,"xp_delta":20,"practice_session_id":301}
```

**首轮计分约定**　只统计已经作答的拼写题、推理判断和广播题。每题首次独立答对得 10 XP，`score = 100 × correct / assessed`，保留一位小数。查看拼写答案计入已评题和辅助题，无正确分。查词、调查路线、跳过的支线和放弃时的未做题均不进入分母。无计分题时分数为 `null`。守卫战生命耗尽为 `outcome=lost`，侦探使用结局节点 ID，其余完成为 `completed`。

## 4. 存储与异常处理

| 表 | 最少保存的字段与限制 |
| --- | --- |
| `game_scenarios` | 整数 `id`，`game, level, key, version` 联合唯一，`schema_version, title, tags_json, content_json, status, published_at`。草稿 `draft` 经校验和审校进入 `published`，旧版本可归档为 `archived` 并保留引用资源 |
| `game_runs` | 整数 `id`，`user_id, scenario_id, level, game, open_request_id, revision, status, state_json, result_json, practice_session_id, started_at, updated_at, ended_at`。每人开局请求号唯一，绑定的练习记录 ID 唯一 |
| `game_user_stats` | `user_id, level` 联合主键，`xp, pending_words_json, updated_at`。待复习词记录规范拼写、原因及已间隔的不同词，用于跨局延续 |
| `game_generation_jobs` · 扩充阶段 | `id, request_id, dedupe_key, game, level, tags_json, status, scenario_id, created_at`。相同主题仅允许一个未完结任务 |
| `game_usage` · 扩充阶段 | 每次外部尝试一行，记录 `job_id, attempt_id, day, kind, reserved_tokens, actual_tokens, status`。尝试号唯一，按日汇总预算 |

- 维护一份公开内容，玩家进入后仅新增个人记录。开局时固定关卡版本，状态中保留当前节点、历史路径、抽到的词及空位、已提交题目、音频草稿和最近请求回执。新版发布后旧进度仍能恢复。
- 每次动作携带唯一 `request_id` 和当前 `revision`。服务器先核对最近请求号及请求内容，再按 `run_id + user_id + revision` 有条件更新。相同请求重发返回上一次结果。旧版本或相同编号不同内容返回 `409`，前端读取最新快照。请求失败时沿用同一编号重试。
- 结算与最后动作同一次提交。用一次事务更新局状态和个人经验，写一行 `PracticeSession` 并保存其 ID。已结束的局只读，允许新的查词操作只更新待巩固词并返回释义。主动放弃为 `abandoned`，保留已产生的单词复习记录，局经验和练习结算均为零。
- 约定错误体为 `{"detail":{"code":"stale_revision","message":"进度已更新，请重新加载本局。"}}`。资源或局不存在返回 404，版本冲突或重复结束返回 409，选项无效或跨级开局返回 422。非法请求不推进进度。
- 使用本机默认用户 1，进度表预留用户字段。已有共享生词表只按级别与单词去重。以后上线多用户时需补用户归属、唯一键迁移和查询隔离。

## 5. 和主站对接时需要改的地方

| 已有实现 | 具体接法 |
| --- | --- |
| [打字挖空](../../vocab-frontend/src/views/HomeView.vue) 与 [延迟复习](../../vocab-frontend/src/utils/practiceReview.ts) | 沿用随机抽取字母和隔三个不同词的规则。游戏局以服务端快照为准，浏览器刷新后恢复当前空位 |
| [生词接口](../../backend/api/saved_words.py)、[前端类型](../../vocab-frontend/src/api/savedWords.ts)、[生词本](../../vocab-frontend/src/views/WordLibraryView.vue) | 收藏时扩展 `source_module=game`、`source_type=game`、`source_id=run_id`，传同级词、语境义及原句，校验该句本局可见，添加“游戏”来源标签。原库有词时保留首次来源 |
| [词汇复习](../../backend/vocab/service.py)、[练习记录](../../backend/progress/sessions.py) | 现有两个写入方法会自行 commit。提取可由调用者控制提交的写入部分，原调用者仍走原有提交方式。每次有效拼写只同步一次，独立答对记为记住，答错或超时记为未记住，辅助练习只进延迟复习 |
| [进度接口](../../backend/api/progress.py)、[进度页](../../vocab-frontend/src/views/ProgressView.vue)、[记录类型](../../vocab-frontend/src/api/vocab.ts)、[概览指标](../../vocab-frontend/src/components/progressOrbitMetrics.ts) | 由游戏后端写入 `game_defender / game_detective / game_radio`，元数据含 `run_id, level, scenario_id, outcome`。前端补类型、中文名称、筛选和跳转。现有 `POST /api/progress/log` 只接受听力、口语和作文，游戏前端无需再报一遍 |
| [语音合成](../../backend/speech_synthesis.py) | `auto` 在请求前按配置选择 MiniMax 或 Edge。Edge 合成也需要网络，调用失败要在制作环节处理。电台按本地音频清单验收 |
| [向量检索](../../backend/vocab/embedding.py)、[生成保护](../../backend/generation_guard.py)、[听力队列](../../backend/listening/pool.py) | V1 主题检索使用本地标签、词表、标题。后续可以复用向量存储，需新增发布时索引和查询过滤。可借用队列及错误暂停方式，剧本始终由多局共享 |

## 6. API 预算与内容扩充

**70% 本地、25% 预制、5% AI 是初始容量估算。** 三者按每次内容请求的处理方式统计，分别是本地抽题、命中已有剧本、提交新的生成任务。同一任务的重复请求合并，玩家偏好某种玩法时无需强制凑比例。已经发布的 AI 剧本再次使用计入预制命中。费用另按实际外部调用数和 Token 统计。

1. 默认关闭 AI 扩充。用户输入主题后先按级别和玩法过滤，再按标题、同义词、标签和游玩历史排序。空结果立即给出可玩的邻近主题。普通搜索、重玩、查词和轮询均不触发后台生成。
2. 启用后只在明确请求扩充时接收归一化主题标签。按玩法、级别和排序去重后的标签合并任务，已有匹配返回 `200 matched`，新入队或复用待办返回 `202` 和任务号。队列状态为 `queued → running → draft → published`，失败记为 `failed`。先过结构、逻辑、音频和人工审校，再允许作为公共关卡开局。
3. 按北京时间自然日设置本机总请求数和总 Token 两条上限。建议试跑从每天最多 5 次外部文本请求、20,000 Token 开始，重试计次。在同一数据库事务预留一次请求及输入上界与输出上限，再发起调用。返回后用实际用量替换预留，超时或用量未知保守保留预留。无法可靠估算上界时暂停付费请求。
4. 上限用尽返回 `429 budget_exhausted`，外部生成未配置返回 `503 generation_unavailable`，一并返回已有推荐。文本生成、向量、语音分别计量。默认在线向量和在线语音预算为零。启用向量后，按 `game_scenario + scenario_id` 建索引，缓存查询向量，只取模型、级别、玩法与发布状态均匹配的结果。传入新查询文本会调用嵌入模型。
5. 第三周优先做本地搜索、存档恢复和补充内容导入。若联调延期，先交付人工审校的离线内容包，在线生成及向量检索延后。

## 7. 四周交付检查

| 时间 | 交付与验收 |
| --- | --- |
| 第 1 周 | 三种样例能从大厅进入。切换级别时各级存档隔离，刷新恢复同一节点、空位和广播草稿 |
| 第 2 周 | 侦探与电台各 4 份，按四六级各 2 份分配。每条调查路线都有充分证据，电台原文、选项和音频逐一核对 |
| 第 3 周 | 查词、收藏、延迟复习、主题搜索和进度页联通。测试同词去重、已掌握词过滤、队列去重和预算用尽 |
| 第 4 周 | 保留本地前后端，断开外网走完三个游戏。两标签页同时结算只有一份奖励、一条练习记录。验证缺音频、空词库、旧版存档和不完整草稿均可恢复或安全退出 |
