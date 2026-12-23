---
name: jianying-editor
description: 面向主流 AI Agents（Claude Code、Codex、Antigravity、Cursor、Trae、OpenCode）的剪映 / CapCut 自动化剪辑 Skill，提供高级 Python 封装 (JyWrapper)，支持跨平台草稿生成（Windows/macOS）、CapCut macOS 实验性兼容、素材自包含导入、Edge TTS 配音与字幕对齐、Web 动效录屏合成及 Windows 5.9 及以下自动导出。
---

# JianYing Editor Skill

Use this skill when the user wants to automate video editing, generate editable JianYing Pro / CapCut drafts, or manipulate timeline media assets in Python across major AI Agents (Claude Code, Codex, Antigravity, Cursor, Trae, OpenCode).

Agent execution playbook: [docs/agent-playbook.md](docs/agent-playbook.md)
Minimal command SOP: [docs/minimal-command-sop.md](docs/minimal-command-sop.md)
Natural language usage guide: [usage.md](usage.md)
Draft inspector CLI:
`python <SKILL_ROOT>/scripts/draft_inspector.py list --limit 20`
`python <SKILL_ROOT>/scripts/draft_inspector.py summary --name "DraftName"`
`python <SKILL_ROOT>/scripts/draft_inspector.py show --name "DraftName" --kind content --json`
For generic editing requests, always follow the "Quick Edit Runtime Template" and "Acceptance Checklist" in that playbook.

## 🚨 重要开发原则 (CRITICAL DEVELOPER RULES)
1. **脚本位置**：**禁止在 Skill 内部目录创建剪辑脚本**。所有的剪辑逻辑实现代码（`.py` 脚本）必须存放在用户当前项目的**根目录**（或项目工作目录），以保持 Skill 库的纯净和可升级性。
2. **版本、平台与合规边界**：
   - **双平台适配**：草稿生成支持 Windows 与 macOS（含路径探测、`ffprobe` 兜底、`hevc` 免转码、macOS 剪映专业版 `12.0.0` 新建草稿实测兼容与 macOS CapCut 实验性兼容）；若本机同时安装剪映和 CapCut，可通过 `JY_TARGET_APP=jianying` 或 `capcut` 显式指定目标应用。
   - **Auto-healing 与二次读取边界**：新建草稿面向明文 `draft_info.json` 架构设计（已实测 macOS 剪映 `12.0.0` 可直接打开并导出）；`draft_inspector.py` 与 `from_template()` 等二次读取能力仅适用于尚未被新版客户端重新保存的明文草稿。若草稿损坏，使用 `overwrite=True` 初始化 `JyProject` 可自动修复。
   - **导出边界**：`scripts/auto_exporter.py` 支持 Windows `<= 5.9`（UI Automation）与 macOS 剪映专业版 `12.0.0`（实验性，原生 `osascript` + `CoreGraphics`，零重依赖，需辅助功能权限并自动将默认 `.mov` 无损转封装为 `.mp4`）；若宿主无辅助功能权限，也可由用户手动导出或交由具备 GUI / Computer Use 能力的宿主 Agent 接力完成。
3. **配音与素材选择**：
   - **配音**：默认使用公开稳定的 `edge-tts`（`add_tts_intelligent` / `add_narrated_subtitles`），支持直接传入 Edge Neural 音色名（如 `zh-CN-YunxiNeural`、`zh-CN-XiaoxiaoNeural`）或旧别名；非公开远程 SAMI 接口已移除。
   - **音乐与素材**：优先使用用户提供的本地音视频文件（`add_media_safe` / `add_audio_safe`）、Skill 自带演示素材（`assets/`），或通过 `sync_jy_assets.py` 扫描本机已下载的合法缓存；**不再通过非公开云接口按 ID 自动拉取远程素材**。

## 规则指南 (Rules)

Read the individual rule files for specific tasks and constraints:

- [rules/setup.md](rules/setup.md) - **Mandatory** initialization code for all scripts (supports all major Agent directories).
- [rules/core.md](rules/core.md) - Core operations: Saving, Exporting, and Draft management.
- [rules/cli.md](rules/cli.md) - CLI contracts and machine-readable output conventions.
- [rules/media.md](rules/media.md) - Importing assets & **AI Video Analysis Optimization (30m/360p)**.
- [rules/text.md](rules/text.md) - Adding Subtitles, Text, and Captions.
- [rules/keyframes.md](rules/keyframes.md) - **Advanced**: Adding Keyframe animations.
- [rules/effects.md](rules/effects.md) - Searching for and applying Filters, Effects, and Transitions.
- [rules/recording.md](rules/recording.md) - Screen Recording & Smart Zoom automation.
- [rules/web-vfx.md](rules/web-vfx.md) - Advanced: Web-to-Video generation.
- [rules/generative.md](rules/generative.md) - Chain of Thought for generative editing.
- [rules/audio-voice.md](rules/audio-voice.md) - Edge TTS Voiceover & Local BGM sourcing.

## 🎯 Agent Quick Routing

- 本地素材 + 配乐混剪：`rules/media.md` + `rules/audio-voice.md` -> `examples/my_first_vlog.py`
- 智能配音与字幕 (Script-to-Video)：`rules/text.md` + `rules/audio-voice.md` -> 核心 API `add_narrated_subtitles`
- 旁白与字幕对齐：`rules/text.md` + `rules/audio-voice.md` -> `examples/cloud_video_music_tts_demo.py`
- 录屏与智能变焦：`rules/recording.md` -> `tools/recording/recorder.py`
- 批量导出/无头导出：`rules/core.md` + `rules/cli.md` -> `examples/robust_auto_export.py`
- 影视解说生成：`rules/generative.md` -> `scripts/movie_commentary_builder.py`

## 📖 经典示例 (Examples)

Refer to these for complete workflows:
- [examples/my_first_vlog.py](examples/my_first_vlog.py) - A complete vlog creation demo with background music and animated text.
- [examples/simple_clip_demo.py](examples/simple_clip_demo.py) - Quick-start tutorial for basic cutting and track management.
- [examples/compound_clip_demo.py](examples/compound_clip_demo.py) - Professional nested project (Compound Clip) automation.
- [examples/cloud_video_music_tts_demo.py](examples/cloud_video_music_tts_demo.py) - Multi-voice Edge TTS / subtitle alignment workflow.
- [examples/web_to_video_intro_demo.py](examples/web_to_video_intro_demo.py) - Web-to-Video intro demo (HTML animation -> timeline clip).
- [examples/robust_auto_export.py](examples/robust_auto_export.py) - Stable export workflow and failure handling.
- [examples/auto_exposure_align_demo.py](examples/auto_exposure_align_demo.py) - CV-assisted exposure alignment workflow.
- [examples/video_transcribe_and_match.py](examples/video_transcribe_and_match.py) - AI-driven workflow (Transcribe Video -> Match B-Roll via AI semantics -> Assemble Draft).

## 🧠 提示词与集成工具 (Prompts & Integrated Tools)

Use these templates and scripts for complex tasks:
- **Asset Search**: Find filters, transitions, and animations by Chinese/English name:
  ```bash
  python <SKILL_ROOT>/scripts/asset_search.py "复古" -c filters
  ```
- **Movie Commentary Builder**: Generate 60s commentary videos from a storyboard JSON:
  ```bash
  python <SKILL_ROOT>/scripts/movie_commentary_builder.py --video "video.mp4" --json "storyboard.json"
  ```
- **Sync Local JianYing Cache**: Index already-cached audio/styles from your local JianYing drafts:
  ```bash
  python <SKILL_ROOT>/scripts/sync_jy_assets.py
  python <SKILL_ROOT>/scripts/build_cloud_music_library.py
  python <SKILL_ROOT>/scripts/build_cloud_text_styles_library.py
  ```
- **README to Tutorial**: Convert a project's README.md into a full installation tutorial video script:
  - Read prompt: `prompts/readme_to_tutorial.md`
  - Inject content into `{{README_CONTENT}}` variable
- **Screen Recorder & Smart Zoom**: Record your screen and auto-apply zoom keyframes:
  ```bash
  python <SKILL_ROOT>/tools/recording/recorder.py
  # Web preview capture (high performance)
  python <SKILL_ROOT>/scripts/web_recorder.py --url "http://localhost:3000" --duration 5
  # Or apply zoom to existing video:
  python <SKILL_ROOT>/scripts/jy_wrapper.py apply-zoom --name "Project" --video "v.mp4" --json "e.json"
  ```
- **Draft Inspector**: Examine draft structure and metadata (v5.9+ support):
  ```bash
  python <SKILL_ROOT>/scripts/draft_inspector.py list --limit 20
  python <SKILL_ROOT>/scripts/draft_inspector.py summary --name "DraftName"
  ```
- **Auto Exporter**: Headless export of a draft to MP4/SRT:
  ```bash
  python <SKILL_ROOT>/scripts/auto_exporter.py "DraftName" "output.mp4" --res 1080 --fps 60
  # For SRT only:
  python <SKILL_ROOT>/scripts/jy_wrapper.py export-srt --name "DraftName"
  ```
  Note: MP4 auto export uses Windows UI Automation (5.9 or lower). On macOS, generate the draft and export it manually from JianYing / CapCut.
- **Template Clone & Replacer**: 安全克隆模板生成副本（防止损坏原模板）：
  ```bash
  python <SKILL_ROOT>/scripts/jy_wrapper.py clone --template "酒店模板" --name "客户A_副本"
  ```
- **API Validator**: Run a quick diagnostic of your environment:
  ```bash
  python <SKILL_ROOT>/scripts/api_validator.py
  ```

## 🚀 快速开始示例

```python
import os
import sys

# 1. 环境初始化 (支持 Claude Code / Codex / Antigravity / Cursor / Trae / OpenCode)
current_dir = os.path.dirname(os.path.abspath(__file__))
home = os.path.expanduser("~")
env_root = os.getenv("JY_SKILL_ROOT", "").strip()
rel_dirs = [
    ".agents/skills/jianying-editor",
    ".agent/skills/jianying-editor",
    ".claude/skills/jianying-editor",
    ".codex/skills/jianying-editor",
    ".cursor/skills/jianying-editor",
    ".trae/skills/jianying-editor",
    "skills/jianying-editor",
]
candidates = [env_root, *[os.path.join(current_dir, d) for d in rel_dirs], *[os.path.abspath(d) for d in rel_dirs], *[os.path.join(home, d) for d in rel_dirs], os.path.dirname(current_dir)]
skill_root = next((p for p in candidates if p and os.path.exists(os.path.join(p, "scripts", "jy_wrapper.py"))), None)

if not skill_root:
    raise ImportError("Could not find jianying-editor skill root. Set JY_SKILL_ROOT if installed elsewhere.")
sys.path.insert(0, os.path.join(skill_root, "scripts"))
from jy_wrapper import JyProject

if __name__ == "__main__":
    # 2. 初始化工程 (支持 v5.9+ 及自修复)
    project = JyProject("New AI Video", overwrite=True)
    assets_dir = os.path.join(skill_root, "assets")

    # 3. Edge TTS 配音与同步字幕 (Script-to-Video)
    project.add_narrated_subtitles(
        text="欢迎使用剪映自动化 Skill，已适配主流 AI Agent 与跨平台草稿生成。",
        speaker="zh-CN-XiaoxiaoNeural",
    )

    # 4. 导入本地演示素材
    project.add_media_safe(os.path.join(assets_dir, "video.mp4"), "0s")
    project.add_audio_safe(os.path.join(assets_dir, "audio.mp3"), "0s", track_name="Audio")

    # 5. 添加带动画的标题
    project.add_text_simple("剪映自动化开启", start_time="1s", duration="3s", anim_in="复古打字机")

    project.save()
```

## 🛠️ 初始化与项目规范 (Initialization & Project Rules)

在初始化 `JyProject` 时，请务必根据主视频素材的比例设置分辨率。**默认值为横屏 (1920x1080)**。

### 🚨 脚本存放位置规范
**禁止在 Skill 安装目录下创建你的业务剪辑脚本**。
- **正确做法**：将你的剪辑 Python 脚本放在用户当前工作区根目录。
- **原因**：Skill 目录只应保存工具集源码，便于后续 `git pull` 升级，避免版本冲突。
