# 剪映 / CapCut AI 自动化剪辑 Skill (`jianying-editor-skill`)

[![CI](https://github.com/harveyzhang/jianying-editor-skill/actions/workflows/ci.yml/badge.svg)](https://github.com/harveyzhang/jianying-editor-skill/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/harveyzhang/jianying-editor-skill)](https://github.com/harveyzhang/jianying-editor-skill/releases)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
![Python 3.10–3.12](https://img.shields.io/badge/Python-3.10--3.12-blue.svg)

![封面图](assets/cover.png)

> **社区安全清理与延续说明（原始作者 `luoluoluo22`，MIT License）**
>
> 原仓库 `luoluoluo22/jianying-editor-skill`（v1.7.0）于 2026 年 10 月下旬变为 404 不可访问后，本仓库（作为全网最早的公开 fork）被 GitHub 自动转为独立根仓。
>
> 为保障社区用户安全与开源合规，v1.8+ 在保留原项目 `MIT` + `pyJianYingDraft` `Apache-2.0` 授权链的基础上，完成了以下清理与升级：
> 1. **移除供应链风险**：删除了原 README 中的 `is.gd` 短链 PowerShell 一键远程执行脚本，统一改为标准 `git clone` + `pip`/`uv` 安装。
> 2. **移除非公开接口与硬编码设备信息**：移除了 `universal_tts.py` 与 `cloud_manager.py` 中的非公开远程接口、硬编码 `APP_KEY`/设备标识及本地日志抓取路径；配音统一走标准 `edge-tts`，素材推荐优先使用本地文件或 `sync_jy_assets.py` 索引本机缓存。
> 3. **移除专有版权资产与个人元素**：删除了随仓分发的剪映专有特效资源与原作者个人收款码，并移除了失效的旧推广页。
> 4. **全主流 Agent 与 macOS CapCut 适配**：扩展适配 Claude Code、Codex、Antigravity、Cursor、Trae、OpenCode 等主流 AI Agent 目录；合入并修复了 `@tonylawx` 提交的 macOS CapCut 桌面版适配（PR #1，修复了同时安装剪映与 CapCut 时的路径误判问题）。
>
> **维护定位**：当前作为**社区延续版与低频安全维护仓**运作，欢迎附带单元测试的干净 PR（支持剪映 5.9 / 6.x 桌面版明文草稿与 macOS CapCut 实验性兼容）。

---

这是一个面向 AI Coding Agent 的视频剪辑自动化 Skill。通过自然语言告诉 AI 你的剪辑意图，AI 可以调用封装好的 Python 接口自动搭建剪映 / CapCut 草稿工程（多轨时间轴、Edge TTS 配音、对齐字幕、转场滤镜、关键帧、网页动效录屏等）。

支持主流 AI Agents：**Claude Code / Codex / Antigravity / Cursor / Trae / OpenCode**。

> **English Summary**: A clean, MIT-licensed community continuation of `jianying-editor-skill` (originally by `luoluoluo22`) for automating **JianYing Pro** (5.9/6.x plaintext drafts, plus verified **macOS JianYing Pro `12.0.0`** new-draft creation & export) and **macOS CapCut** (experimental) via Python (`JyProject`). Supports multi-track timelines, Edge TTS voiceover & subtitle alignment, SRT import, template cloning, transitions/effects, keyframes, and Web-to-Video recording across **Claude Code, Codex, Antigravity, Cursor, Trae, and OpenCode**.

## 平台支持与能力边界（请先阅读）

草稿生成支持 **Windows** 和 **macOS** 上的桌面版明文草稿工程；UI 自动导出仅支持 Windows 5.9 及以下老版本。

| 平台 / 版本 | 当前状态 | 说明 |
| --- | --- | --- |
| Windows · 剪映专业版（5.9 / 6.x 明文草稿） | ✅ 支持 | 支持草稿生成、素材自包含导入、Edge TTS 配音与字幕对齐、本地缓存素材索引、录屏变焦；UI 自动导出仅在剪映 **5.9 或更低版本**最稳 |
| macOS · 剪映专业版（新建草稿） | ✅ 实测支持（含 `12.0.0` 全流程导出） | 已真机实测 macOS 剪映专业版 **`12.0.0`**：支持从零新建草稿、裁切/变速/音量/画中画缩放/关键帧/画面特效/转场/富文本/Edge TTS/SRT、自动补齐封面与时长元数据，并通过内置 `scripts/auto_exporter.py`（实验性，零第三方依赖，需授予终端/IDE 辅助功能权限）自动导出 `1080p H.264/AAC` MP4；注：二次读取（`draft_inspector.py` / `from_template()`）仅适用于尚未被新版客户端重新保存的明文草稿 |
| macOS · CapCut 桌面版（实验性） | 🧪 实验性支持 | 感谢 `@tonylawx`（PR #1）：支持 CapCut 路径探测、非 ASCII 工程名自动转 ASCII Slug、平台签名与封面补齐；双装环境默认优先剪映，可用 `JY_TARGET_APP=capcut` 显式指定 |

### 能做什么

| 功能 | 说明 |
| --- | --- |
| **多轨素材编排** | 视频、音频、图片自动按时间轴导入、裁剪与防重叠分轨，自动暂存至草稿内防止媒体丢失 |
| **Edge TTS 配音与字幕对齐** | 通过 `edge-tts` 生成旁白语音，自动按句拆分并对齐生成字幕轨 |
| **特效 / 转场 / 滤镜** | 通过 `asset_search.py` 按中英文或同义词检索内置动画/转场/滤镜枚举并应用 |
| **关键帧与画中画** | 支持缩放、位移、透明度等关键帧与复合片段 |
| **网页动效转视频 (Web-to-Video)** | 使用 Playwright 录制 HTML/Canvas/GSAP/Three.js 动效并导入时间轴 |
| **录屏 + 智能变焦** | 录制桌面操作并自动对鼠标点击位置生成缩放关键帧与标记 |
| **模板克隆与草稿体检** | 支持克隆已有草稿、导出 SRT 字幕、用 `draft_inspector.py` 检查工程结构 |
| **自动导出** | `scripts/auto_exporter.py` 支持 Windows `<= 5.9`（UI Automation）与 macOS 剪映 `12.0.0`（实验性，原生 `osascript` + `CoreGraphics`，零重依赖，需辅助功能权限）自动导出 MP4 |

### 做不到什么

- **不是视频渲染引擎**：核心负责以代码方式搭建可继续精修的草稿工程，最终渲染回放由剪映 / CapCut 客户端完成。
- **无法调用客户端 GPU 实时特性与内置 AI**：如智能抠图、美颜、客户端内“一键成片”等按钮无法通过草稿文件触发。
- **内置配音与素材来源说明**：`add_narrated_subtitles` / `add_tts_intelligent` 默认使用公开稳定的 `edge-tts`；背景音乐与素材请使用本地音频/视频或通过 `sync_jy_assets.py` 扫描本机合法缓存（已移除非公开云端接口）。

---

## 🚀 快速开始 (Quick Start)

### 1. 安装 Skill 到你的 AI Agent

**方式 A：通过 `skills` CLI 一键安装（推荐）**

```bash
npx skills add harveyzhang/jianying-editor-skill
```

**方式 B：手动 `git clone` 到对应 Agent Skill 目录**

根据你使用的 AI Agent，将本仓库克隆到对应 Skill 目录（支持项目级或全局级）：

- **Claude Code**：
  ```bash
  # 项目级（全局可改为 ~/.claude/skills/jianying-editor）
  git clone https://github.com/harveyzhang/jianying-editor-skill.git .claude/skills/jianying-editor
  ```
- **Codex / 通用 Agent Skills 标准（OpenCode 等）**：
  ```bash
  # 项目级（全局可改为 ~/.codex/skills/jianying-editor 或 ~/.agents/skills/jianying-editor）
  git clone https://github.com/harveyzhang/jianying-editor-skill.git .agents/skills/jianying-editor
  ```
- **Antigravity / Gemini Code Assist**：
  ```bash
  git clone https://github.com/harveyzhang/jianying-editor-skill.git .agent/skills/jianying-editor
  ```
- **Cursor**：
  ```bash
  # 项目级（全局可改为 ~/.cursor/skills/jianying-editor）
  git clone https://github.com/harveyzhang/jianying-editor-skill.git .cursor/skills/jianying-editor
  ```
- **Trae IDE**：
  ```bash
  git clone https://github.com/harveyzhang/jianying-editor-skill.git .trae/skills/jianying-editor
  ```
- **通用项目目录**：
  ```bash
  git clone https://github.com/harveyzhang/jianying-editor-skill.git skills/jianying-editor
  ```

### 2. 安装 Python 依赖

建议使用虚拟环境（Python 3.10–3.12）与标准包管理器安装；`uiautomation` 已通过平台标记限制为仅 Windows 安装，macOS/Linux 可直接安装不报错：

```bash
cd <SKILL_ROOT>
pip install -r requirements.txt
# 如果使用 uv：
# uv pip install -r requirements.txt

# 可选：仅在使用 Web-to-Video 网页动效录制时需要安装 Chromium
playwright install chromium
```

如本地未安装 `ffmpeg` / `ffprobe`，建议安装（macOS 可执行 `brew install ffmpeg`），用于媒体探测兜底、录屏及异常分辨率转码。

### 3. 在对话中这样用

详细自然语言示例见 [**使用指南 (usage.md)**](usage.md) 与 [**Agent 执行手册 (docs/agent-playbook.md)**](docs/agent-playbook.md)：

- **"检查一下剪映自动化的环境是否正常"**（Agent 会运行 `scripts/api_validator.py` 探测依赖与草稿路径）
- **"帮我用 skill 自带的 assets 素材做一个带字幕和复古打字机标题的测试草稿"**
- **"把指定文件夹里的素材按顺序剪成竖屏 Vlog，配上指定 BGM 和 Edge TTS 旁白字幕"**
- **"用 HTML/Canvas 写一个 5 秒星空粒子片头并录制导入剪映时间轴"**

---

## 📦 草稿路径与环境变量

`JyProject` 会自动探测草稿目录；如你的草稿目录在自定义位置，或本机同时安装了剪映和 CapCut，可通过环境变量显式指定：

- `JY_PROJECTS_ROOT`：显式指定草稿根目录（优先级最高）
- `JY_TARGET_APP`：在 macOS 双装环境中显式指定目标应用（`jianying` 或 `capcut`）
- `JY_SKILL_ROOT`：在混合环境中显式指定 Skill 根目录

默认探测路径：
- **Windows**：`%LOCALAPPDATA%\JianyingPro\User Data\Projects\com.lveditor.draft`
- **macOS（剪映专业版）**：`~/Movies/JianyingPro/User Data/Projects/com.lveditor.draft`（及沙盒容器目录）
- **macOS（CapCut）**：`~/Movies/CapCut/User Data/Projects/com.lveditor.draft`

---

## 📂 目录结构

- `SKILL.md`：面向 AI Agent 的核心操作规约与路由入口
- `rules/`：分场景细则（初始化、媒体导入、字幕文本、转场特效、关键帧、配音、录屏、Web VFX）
- `scripts/`：高层封装 `jy_wrapper.py`、核心 Mixin、TTS、草稿检查器与资产工具
- `scripts/vendor/pyJianYingDraft/`：内嵌并适配的底层草稿引擎
- `references/`：底层接口参考资料与模板示例
- `examples/`：完整可运行示例脚本
- `assets/`：演示用视频、音频、字幕与封面素材
- `tests/`：单元测试（`python -m unittest -v`）
- `tools/`：录屏工具、仓库卫生与数据 Schema 校验脚本

---

## ⚠️ 常见问题 (FAQ)

1. **生成草稿后在客户端里看不到？**
   剪映 / CapCut 不会实时监听磁盘目录变化。生成草稿后请**重启客户端**，或随便进出一个已有草稿刷新列表。
2. **macOS 上同时装了剪映和 CapCut，如何确保不写错应用？**
   默认按目标目录路径判断，双装时优先剪映；若要强制针对 CapCut 或剪映，设置环境变量 `JY_TARGET_APP=capcut` 或 `JY_TARGET_APP=jianying`，或传入对应 `drafts_root`。
3. **如何更新？**
   进入已克隆的 Skill 目录执行 `git pull` 即可（请勿把业务剪辑脚本保存在 Skill 目录内部）。

---

## 📅 更新日志 (Changelog)

完整变更请查看 [CHANGELOG.md](CHANGELOG.md) 与 [VERSION](VERSION)。

- **v1.9.0 (2026-12-22)**：macOS 剪映 `12.0.0` 全流程实测与自动导出——修复 `media_ops.py` 吞掉 `speed`/`volume`/`change_pitch`/`clip_settings` 的 Bug 与 `vfx_ops.py` `add_effect_simple()` 漏注册 `video_effects` 素材的 Bug；新增 `scripts/auto_exporter.py` 零第三方依赖 macOS 自动导出实现（实验性）；修复 `add_rich_text()` 未高亮文字字号异常放大并支持 `font_size`/`color_rgb` 透传；修复 Edge-TTS `.ogg.mp3` 双后缀；为剪映专业版补齐草稿时长/体积/封面元数据并优化 `draft_inspector.py` 提示；新增 `add_narrated_subtitles` 自定义 `clip_settings`（32 项单测）。
- **v1.8.2 (2026-12-21)**：开源规范与 API 一致性加固——拆分 `THIRD_PARTY_LICENSES.md` 恢复 GitHub 标准 MIT 识别；新增 GitHub Issue 模板；补齐 `JyProject.import_srt()` 与 `JyProject.from_template()` 封装；修复 `rules/text.md`、`rules/effects.md`、`rules/core.md`、`data/cloud_text_styles.csv` 与代码方法名不一致问题，并新增 `tools/validate_docs_api.py` 纳入三端 CI；优化 README 首屏徽章、英文简介与 `npx skills add` 安装方式。
- **v1.8.1 (2026-12-03)**：跨平台稳定性修复——修复无 `ffprobe` 环境下的降级逻辑与 Windows 控制台 UTF-8 输出兼容性，并精简文档兼容说明。
- **v1.8.0 (2026-12-03)**：社区安全清理与合规延续版——移除 `is.gd` 远程执行、非公开远程接口、硬编码设备标识与专有资源；扩展全主流 AI Agent 支持与跨平台 CI；吸收并修复 PR #1 的 macOS CapCut 适配。
- **v1.7.0 (2026-09-11)**：剪映 5.9+ 媒体自包含与防丢修复（`#23`）、macOS 沙盒与 `ffprobe` 兜底及 19 项单测（`#20`）。
- **v1.6.0 (2026-06-24)**：macOS 新版剪映草稿探测与 `add_narrated_subtitles` 完善。
- **v1.5.0 (2026-04-19 / 2026-03-04)**：工程自修复、安全路径加固、CLI `--json` 协议与卫生检查。

---

## 🤝 贡献者 (Contributors)

感谢原作者与各位社区贡献者对本项目的开创与持续完善！

<table>
  <tr>
    <td align="center">
      <a href="https://github.com/luoluoluo22">
        <img src="https://github.com/luoluoluo22.png" width="80px;" alt="luoluoluo22"/><br />
        <sub><b>luoluoluo22</b></sub>
      </a><br />
      <sub>原作者 / Original Creator (v1.0–v1.7)</sub>
    </td>
    <td align="center">
      <a href="https://github.com/twodogegg">
        <img src="https://github.com/twodogegg.png" width="80px;" alt="twodogegg"/><br />
        <sub><b>twodogegg</b></sub>
      </a><br />
      <sub>macOS 兼容 / ffprobe 回退 / 单测体系 (#20)</sub>
    </td>
    <td align="center">
      <a href="https://github.com/shaozheliu">
        <img src="https://github.com/shaozheliu.png" width="80px;" alt="shaozheliu"/><br />
        <sub><b>shaozheliu</b></sub>
      </a><br />
      <sub>修复 5.9+ 媒体丢失 / 素材自包含 (#23)</sub>
    </td>
    <td align="center">
      <a href="https://github.com/Maxinsomnia">
        <img src="https://github.com/Maxinsomnia.png" width="80px;" alt="Maxinsomnia"/><br />
        <sub><b>Maxinsomnia</b></sub>
      </a><br />
      <sub>macOS 剪映 5.9+ 架构支持 (#15)</sub>
    </td>
    <td align="center">
      <a href="https://github.com/tonylawx">
        <img src="https://github.com/tonylawx.png" width="80px;" alt="tonylawx"/><br />
        <sub><b>tonylawx</b></sub>
      </a><br />
      <sub>macOS CapCut 适配与非 ASCII 路径净化 (PR #1)</sub>
    </td>
    <td align="center">
      <a href="https://github.com/harveyzhang">
        <img src="https://github.com/harveyzhang.png" width="80px;" alt="harveyzhang"/><br />
        <sub><b>harveyzhang</b></sub>
      </a><br />
      <sub>安全合规清理 / 全 Agent 适配 / 社区延续维护 (v1.8.0)</sub>
    </td>
  </tr>
</table>

---

## 🙏 致谢与开源协议 (Acknowledgements & License)

- **本项目许可**：本项目基于 [MIT License](LICENSE) 开源（保留原作者 `luoluoluo22` 版权声明）；第三方组件许可汇总见 [THIRD_PARTY_LICENSES.md](THIRD_PARTY_LICENSES.md)。
- **底层依赖致谢**：本项目底层草稿数据映射与基础控制层内嵌并适配了开源项目 [**pyJianYingDraft**](https://github.com/GuanYixuan/pyJianYingDraft)（作者：[GuanYixuan (管奕轩)](https://github.com/GuanYixuan)）。
  - 该底层模块遵循 [Apache License 2.0](scripts/vendor/pyJianYingDraft/LICENSE)；
  - 修改说明详见 [scripts/vendor/README.md](scripts/vendor/README.md)。
