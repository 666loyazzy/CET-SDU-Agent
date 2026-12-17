# 错题诊断（第一版）

诊断模块仅记录单次错题观察，不调整能力分，也不增加推荐系统。阅读检查使用已有原文证据；作文复用最终评审意见，不额外调用模型生成诊断或给出置信度。后续的[用户画像](learner-profile.md)会汇总符合条件的已完成观察，保留依据与不确定性，不将其直接转换为永久弱项。

## 阅读

1. 页面提交时发送 `diagnose: true`。首次作答有错题且存在可在原文唯一匹配的依据时，创建一条诊断，暂不返回全组答案、解析和依据。
2. 用户可以直接跳过。选择检查后，先从原文复制自己的依据句；找不到可以留空。
3. 第二步显示已有解析引用的依据，用户结合依据重答，也可报告原文中的生词。
4. 完成或跳过后揭晓解析，并保存观察。重答不改写原成绩。

定位匹配只判断选取片段是否包含已存依据，不证明其他依据无效；词汇自述不是客观词义测试。当前无法独立区分句法、关系理解与选项对应错误，结果会明确保留不确定性，不标注“粗心”。原文引用有效也不保证原解析本身正确。

无错题、重复材料，或错题依据缺失、过短、无法唯一匹配时直接保留普通解析流程。旧客户端不传 `diagnose` 时保持原行为。每份提交最多检查一道可诊断错题、两步；不会生成新题复测。

重新打开同一材料时，页面根据本地保存的作答编号恢复记录；清除浏览器数据后不会自动找回该编号。已揭晓后可选择“重新作答”，作为巩固练习。

接口（均在 `/api/reading` 下）：

- `GET /attempts/{id}`：读取作答，服务端应用揭晓门禁。
- `GET /attempts/{id}/diagnosis`：读取诊断步骤与观察。
- `POST /attempts/{id}/diagnosis/step`：携带 `version`，动作是 `start`、`locate`、`interpret` 或 `skip`。

新增 `reading_diagnoses` 表，由启动时 `create_all` 创建。诊断保存题目与原文快照、步骤时间、引用、重答结果和自述生词；版本比较防止多标签页覆盖。提交失败重试复用原编号与原请求体，诊断响应丢失时前端重新读取已保存状态。

## 听力

保留原有“重听 → 原文辅助重答”的最多两步检查，以及原有训练功能。本轮增加步骤时间、正确与否、辅助条件及生词自述的记录，并收紧结果措辞：文字辅助后的改善不能直接证明声音识别障碍，报告生词也不证明它是唯一错因。

## 验证

### 作文评判复用

作文评审结束后，将最终结果中的负向证据整理为三组：语法类归入“语言问题（待核对）”，任务、内容与连贯性归入“任务、内容与结构问题（待核对）”，词汇和表达类保守归入“建议”。原有字段不足以可靠判断词汇意见是不是确定错误，因此不将这些建议计为错误。

只纳入有非空原文引用与解释的意见；无法在提交原稿中匹配的引用被排除，相同类别、引用和解释去重。正向证据仍保留在原评审结果中，但不进入诊断问题列表。没有纳入意见不等于没有问题。

新增 `writing_diagnoses` 表由启动时自动创建。它保存题目、原稿、最终结果（包含最终五维分数）、分组观察和时间。作文页面的“作文诊断与历史”可以回看最近 20 篇，查看历史不会覆盖编辑区。已有旧作文没有保存全文，不能自动补回诊断。

SSE 在最终结果完成后、`done` 之前发送 `diagnosis` 事件。数据库保存失败时仍显示本次诊断，并明确标记“未保存”，不会假装已进入历史。无效作文不生成诊断。原有评分图及评分计算不变；未加入修改稿复评或口语改动。

接口：`GET /api/writing/diagnoses`（可用 `level`、`limit` 筛选）与 `GET /api/writing/diagnoses/{id}`。

### 作文诊断与学习记忆

作文页可主动启用[学习记忆](learning-memory.md)。近 90 天、同级别的已保存最终评审中，语法、任务、内容与连贯性意见经原文引用与类别校验后，可作为后续出题的参考；表达建议不作为确定问题记忆。相同题文只取最新评审，忽略记忆不删除原稿、诊断或成绩。

作文评审仍先按现有流程独立打分，评分图不读取历史记忆。评分完成后，才将历史记忆与本次最终评审中的同类别有效证据关联，生成额外复习提示，并通过 `learning_context` SSE 事件返回、保存到诊断快照。当前相同题文的历史记录会被排除。类别相同不证明具体错误复发，未匹配到证据也不表示该问题已解决。

记忆提取可能增加一次有时间上限的模型调用；失败时返回降级说明，不影响已完成的标准评分。原稿诊断整理本身仍复用评审，不额外调用模型。未增加修改稿比较、延迟复测或长期能力分。

### 测试命令

```powershell
uv run pytest tests/test_reading.py tests/test_reading_diagnosis.py tests/test_listening_practice.py -q
uv run pytest tests/test_writing_diagnosis.py tests/test_writing_graph.py tests/test_writing_reliability.py -q
uv run pytest tests/test_writing_memory.py tests/test_writing_memory_integration.py -q
cd vocab-frontend
npm run test:unit -- --run src/components/__tests__/ReadingDiagnosis.spec.ts src/components/__tests__/ListeningCoach.spec.ts
npm run test:unit -- --run src/components/__tests__/WritingDiagnosisPanel.spec.ts
npm run test:unit -- --run src/components/__tests__/WritingMemory.spec.ts
npm run build
```

测试检查答案隐藏、记录恢复、跳过、版本冲突、无证据回退、观察分支和前端过期响应。自动测试不能证明诊断教学效果，需要使用真实错题人工核对。
