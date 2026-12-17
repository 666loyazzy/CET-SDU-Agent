# 模型与语音配置

文字任务统一读取服务器上的 `OPENAI_API_KEY`、`OPENAI_BASE_URL`、`OPENAI_MODEL`：对话、作文多智能体、阅读与听力出题、模拟题、词汇记忆、错题诊断、字幕翻译、口语回复和发音建议。主配置存在时，旧的模块独立配置不再抢占路由。

当前部署使用 `https://api.deepseek.com/v1` 与 `deepseek-flash`。作文页面可选同一服务支持的模型；模型名和请求参数由统一解析器处理。结构化任务保留 JSON 校验，失败时不使用思考内容冒充结果。

语音合成由听力和口语共用 `backend/speech_synthesis.py`：

- `TTS_PROVIDER=auto`：有 `TTS_API_KEY` 时使用 MiniMax；否则使用 Edge 在线英语语音。
- `TTS_PROVIDER=edge`：使用 `TTS_EDGE_VOICE` 与 `TTS_EDGE_MALE_VOICE`，无需另填密钥。
- `TTS_PROVIDER=minimax`：使用显式的 `TTS_API_KEY`、`TTS_BASE_URL`、`TTS_MODEL`。

语音识别和向量检索使用各自服务的专用配置。文字模型密钥不会发送到其他厂商的语音或向量接口。

服务启动不再批量生成题库。练习按需生成、补充当前组合；认证、余额和权限错误会停止重复尝试，并返回对应的中文提示。完整模拟题仍需全部题目与实际音频准备完成后才能开始。

生产环境密钥只保存在服务器 `/etc/cet-agent.env`，权限为 `0600`；代码包和 Git 提交不包含运行时环境文件。后端本次更新基于上游新增功能合并。前端保留 `20261104-studyflow-live` 的界面，`20261104-studyflow-live2d` 仅优化角色加载、纹理和缓存。
