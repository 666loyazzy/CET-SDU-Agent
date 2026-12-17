# CET SDU Agent · V2.1

面向大学英语四、六级备考的本地学习助手。前端使用 Vue 3 和 TypeScript，主服务使用 FastAPI 与 SQLite，发音分析使用独立的 Python 环境。

从首页可以进入词汇、阅读、听力、翻译、作文、真题带练、限时模考、口语、发音训练、进度、游戏和方法市场。模考包括 2025 年 12 月和 2026 年 6 月的四、六级试卷，每级 6 套。每期同级别第 1、3 套共用听力。整卷提交后支持逐题复盘、音频回听、范文对照和翻译分句讲解。

## Windows 首次安装

准备好 Git、uv、Python 3.12 和 Node.js 22（含 npm）。在仓库根目录打开 PowerShell，依次执行以下命令。安装依赖时需要联网。

~~~powershell
Set-Location .\cet-agent
uv sync --locked --python 3.12
uv venv --python 3.12 .speech-venv
uv pip install --python .\.speech-venv\Scripts\python.exe -r .\speech_service\requirements.txt
.\.venv\Scripts\python.exe -m scripts.import_timed_papers .\resources\timed-exam-sources
Set-Location .\vocab-frontend
npm.cmd ci
npm.cmd run build
Set-Location ..\..
& '.\启动 CET-V2.1.cmd'
~~~

以后直接双击根目录的 **启动 CET-V2.1.cmd**。默认访问 [首页](http://127.0.0.1:8000/vocab/#/)，发音服务使用本机 8001 端口。按 Ctrl+C 可停止服务。更改前端源码后需重新构建。

## 配置与数据

- 首次启动会在本地创建新数据库，并从静态词表和根目录的 `听力/` 载入基础内容。请保持目录结构。旧电脑的历史练习、个人题库、用户自建方法和模型设置不会随 Git 迁移。
- 在「设置 → 模型配置」中配置自己的模型。也可以参照 [环境变量示例](cet-agent/.env.example) 在本地创建 `cet-agent/.env`。API 密钥、配置文件、用户数据和备份请勿提交。
- 导入命令只读取 `cet-agent/resources/timed-exam-sources/` 中的 24 份 DOCX 和 8 份 MP3。重复执行可更新试卷目录，保留既有答卷快照。真题练习与参考解析可离线使用，AI 出题、在线评审、语音识别和合成等功能依赖相应服务。
- 运行数据位于 `cet-agent/data/` 和浏览器本地存储。模考的主观题单独评阅，客观题统计答对题数，不提供官方 710 分换算。

## 语音合成开发配置

打开「设置 → 模型配置 → 语音合成」，选择 **MiniMax · 语音合成**。开发阶段使用 MiniMax T2A v2，基础 URL 填 `https://api.minimaxi.chat/v1`，模型 ID 选 `speech-2.8-turbo`。请使用自己的 MiniMax API Key。程序会在基础 URL 后自动追加 `/t2a_v2`。

| 用途 | 音色 ID | 语速 |
| --- | --- | --- |
| 口语对话（露娜） | `Portuguese_SmartYoungGirl` | 1.0× |
| 听力正文女声 | `English_intellect_female_1` | 四级 1.0×，六级 1.25× |
| 听力正文男声 | `English_Resonant_Man` | 四级 1.0×，六级 1.25× |
| 六级备用男声 | `Indonesian_casual_reporter_vv2` | 1.25× |
| 题目旁白与选项 | `English_radiant_girl` | 1.0× |

六级启用备用男声后，奇数编号的听力材料使用备用男声，偶数编号使用正文男声，同一篇内保持一致。更改设置后，已有 AI 听力需点击「重新生成音频」才会更新，真题原声保持不变。

**角色预设**由程序按角色自动选择。奶龙使用 `English_Resonant_Man`（语速系数 0.94，音调 +5），塔菲使用 `English_UpbeatWoman`（0.96，+5），晓艳老师使用 `English_CalmWoman`（1.09，+2）。实际语速为口语语速乘以角色系数，范围为 0.5–2.0 倍。

**合成请求参数**由程序设置，无需手填。默认音量 `vol=1`、音调 `pitch=0`，角色预设可调整音调。输出为 MP3 单声道，采样率 32,000 Hz，码率 128,000 bit/s。语言增强 `language_boost=auto`，非流式请求 `stream=false`，返回编码 `output_format=hex`。

## 目录与文档

| 目录 | 内容 |
| --- | --- |
| `cet-agent/backend/` | 主服务、模型调用、学习记录和能力画像 |
| `cet-agent/vocab-frontend/` | Vue 源码、角色和界面素材 |
| `cet-agent/frontend/static/` | 主服务静态文件和词表 |
| `cet-agent/speech_service/` | 本地发音分析与参考音频 |
| `cet-agent/skill/` | 教学方法和练习模板 |
| `cet-agent/scripts/`、`cet-agent/tests/` | 启动、数据导入、检查脚本和测试 |

[项目开发说明](cet-agent/README.md) · [模型配置](cet-agent/docs/model-settings.md) · [学习进度](cet-agent/docs/learning-progress-v21.md) · [发音训练](cet-agent/docs/pronunciation.md)

## 素材来源

限时模考试卷与配套解析采用瑞斯拜英语整理版本，来源路径见 [导入脚本](cet-agent/scripts/import_timed_papers.py)。字体、角色模型、音视频、试题等素材各自保留原有权利和许可。对外发布前请核对相应素材的使用和再分发授权。
