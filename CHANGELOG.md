# Changelog

## v1.9.0 - 2026-12-22
- **macOS JianYing Pro `12.0.0` Full Editing Verification & Native Auto-Export**:
  - Fixed `add_media_safe()`, `add_audio_safe()`, and `_add_video_safe()` in `scripts/core/media_ops.py` dropping `**kwargs` (`speed`, `volume`, `change_pitch`, `clip_settings`, `source_start`); added `speed > 0` validation.
  - Fixed `add_effect_simple()` in `scripts/core/vfx_ops.py` to register `seg.effect_inst` in `materials.video_effects` so scene effects are persisted into `draft_info.json`.
  - Added native zero-dependency macOS auto-export (`_auto_export_macos`) in `scripts/auto_exporter.py` using stdlib `osascript` + `ctypes` CoreGraphics (`HomePageDraft` -> `文件 -> 导出` -> `ExportOkBtn` -> `automationcloseBtn`, with optional `ffmpeg -c copy` remux to `.mp4` and clear `accessibility_permission_required` diagnostics).
  - Fixed `add_rich_text()` in `scripts/core/text_ops.py` to emit contiguous full-range `[0, len(text)]` style spans so non-highlighted characters keep the base font size instead of falling back to oversized rendering in JianYing Pro `12.0.0`.
  - Forwarded optional `font_size` and `color_rgb` kwargs in `add_text_simple()`, and added optional `clip_settings` parameter (with deep copy per cue) to `add_narrated_subtitles()` so narration subtitles can avoid overlapping SRT tracks.
  - Fixed Edge-TTS double `.ogg.mp3` filename suffix in `scripts/universal_tts.py` and `scripts/core/text_ops.py` (now produces clean `.mp3`).
  - Split `_patch_draft_metadata()` from `_patch_capcut_metadata()` in `scripts/core/mocking_ops.py` (and called it in `scripts/jy_wrapper.py`) so both JianYing Pro and CapCut drafts receive duration, material size, and default cover metadata without injecting CapCut signatures into JianYing drafts.
  - Improved `scripts/draft_inspector.py` non-plaintext JSON error message to clearly state that `draft_inspector` reads plaintext JSON drafts only.
  - Added regression unit tests `test_27`–`test_32` covering rich-text spans, clean `.mp3` TTS suffix, JianYing metadata patching, `media_ops` kwargs forwarding, keyframes/effects JSON output, and `auto_exporter` platform dispatch (32/32 tests passing).
  - Updated `README.md`, `SKILL.md`, `rules/core.md`, and `.github/workflows/ci.yml` (including `scripts/core/media_ops.py`).

## v1.8.2 - 2026-12-21
- **License, Docs & API Alignment**:
  - Restored pure standard MIT text in `LICENSE` and moved third-party `pyJianYingDraft` Apache-2.0 attribution to `THIRD_PARTY_LICENSES.md` for clean GitHub SPDX detection.
  - Added GitHub Issue Forms (`.github/ISSUE_TEMPLATE/bug_report.yml`, `question_or_feature.yml`, `config.yml`).
  - Implemented `JyProject.import_srt()` (`scripts/core/text_ops.py`) and `JyProject.from_template()` (`scripts/core/project_base.py`) with path safety checks and unit tests (`test_25`, `test_26`).
  - Fixed docs/API mismatches in `rules/text.md`, `rules/effects.md`, `rules/core.md`, `docs/api.md`, `data/cloud_text_styles.csv`, and `scripts/build_cloud_text_styles_library.py`; removed nonexistent `add_styled_text()` and `add_effect()` references and fixed YAML frontmatter typo in `rules/effects.md`.
  - Added `tools/validate_docs_api.py` and wired it (plus `scripts/core/text_ops.py`) into `.github/workflows/ci.yml`.
  - Updated `README.md` with CI/Release/MIT/Python badges, a short English summary, `npx skills add` installation option, and link to `THIRD_PARTY_LICENSES.md`.

## v1.8.1 - 2026-12-03
- **Cross-Platform CI & Reliability Fixes**:
  - Handled missing `ffprobe` (`OSError`/`FileNotFoundError`) cleanly in `scripts/utils/media_normalizer.py` (`_probe_video`) with regression coverage in `tests/test_wrapper.py` (`test_24_video_normalizer_handles_missing_ffprobe`).
  - Configured `sys.stdout`/`sys.stderr` UTF-8 reconfiguration in `scripts/utils/env_setup.py` and `PYTHONUTF8: "1"` in `.github/workflows/ci.yml` to prevent `cp1252` `UnicodeEncodeError` on Windows consoles.
  - Simplified README and SKILL.md compatibility notes and cleaned sensitive wording.

## v1.8.0 - 2026-12-03
- **Community Security & Compliance Continuation** (based on `luoluoluo22` v1.7.0 `32c5692`):
  - Removed the deprecated `is.gd` Windows one-line remote script installer from README.
  - Removed hardcoded unofficial remote endpoints, `APP_KEY`/`APP_ID`, local client cache/log device-ID scraping, and fake client headers from `scripts/universal_tts.py` and `scripts/cloud_manager.py`; standardized TTS on `edge-tts` (`_resolve_edge_voice` with `Neural` and `female`/`male` fixes).
  - Removed bundled proprietary JianYing effect assets, personal donation QR codes, and outdated `index.html`.
- **Multi-Agent Support & Cross-Platform Tooling**:
  - Expanded `scripts/utils/skill_path.py` and docs to support Claude Code, Codex, Antigravity, Cursor, Trae, OpenCode, and `.agents/skills` (workspace and user home layouts).
  - Marked `uiautomation` as `sys_platform == "win32"` in `requirements.txt` and dropped unused `websockets`.
  - Enabled cross-platform CI matrix (`ubuntu-latest`, `macos-latest`, `windows-latest`) in `.github/workflows/ci.yml`.
- **macOS CapCut Desktop Compatibility** (adapted from PR #1 by `@tonylawx`, with dual-install fix):
  - Added macOS CapCut draft root probing and `is_capcut_root()` guard in `scripts/utils/formatters.py` (fixed dual-install bug where presence of `/Applications/CapCut.app` misrouted JianyingPro drafts).
  - Added CapCut metadata/cover patching (`_patch_capcut_metadata`) and ASCII project name slugging when targeting CapCut.
  - Allowed `hevc` codec on macOS without unnecessary transcoding in `scripts/utils/media_normalizer.py`.
  - Deduplicated `_get_default_projects_root()` in `build_cloud_music_library.py` and `build_cloud_text_styles_library.py`.
  - Expanded `tests/test_wrapper.py` to 23 unit tests.

## v1.7.0 - 2026-09-11
- **Draft Self-containment & Media Missing Fix** (Contributed by @shaozheliu, #23):
  - Fixed JianYing Pro 5.9+ "media missing" error caused by empty `local_material_id` and external transient file cleanup.
  - Generates stable, non-empty `local_material_id` based on filename stem for `VideoMaterial` and `AudioMaterial`.
  - Automatically stages imported assets into the draft's internal directory to ensure self-contained project bundles.
  - Removed dummy cloud music fallbacks (`cloud_music_xxx.mp3`); aborts cleanly on download failure to prevent corrupted drafts.
- **macOS Compatibility & Resilient Media Probing** (Contributed by @twodogegg, #20):
  - Added primary detection for modern macOS JianYing draft root and `.agents` skill installations.
  - Added `ffprobe` fallback probing when `pymediainfo` or `libmediainfo` is unavailable.
  - Added video geometry and codec normalization for odd dimensions or incompatible streams.
  - Added safe platform detection for auto exporter with clear unsupported notices on non-Windows environments.
  - Expanded unit test coverage with 19 test cases.

## v1.6.0 - 2026-04-19
- **Core Enhancements**:
  - **Intelligent TTS (Narrated Subtitles)**: Unified `add_narrated_subtitles` API for one-click script-to-video workflow.
  - **Auto-healing System**: Modernized draft generator to support `draft_info.json` (v5.9+) and automatic repair of corrupted projects.
- **MacOS Compatibility**:
  - Full path resolution for Apple Silicon and Intel Macs.
  - Integrated `avfoundation` for high-performance screen recording on macOS.
- **Ecosystem Tools**:
  - `build_cloud_music_library.py`: Automated scanning of local drafts to index used cloud assets.
  - `web_recorder.py`: Pro-grade recording engine for web-based VFX assets.
- **Bug Fixes & API Polish**:
  - Fixed `pyJianYingDraft` export issues for `Transition`, `Filter`, and `Mask`.
  - Refactored `VfxOpsMixin` to use correct segment-level API calls.
  - Improved error handling for cloud music fallbacks.

## v1.5.0 - 2026-03-04
- Security hardening:
  - sanitized draft project names and blocked path traversal/out-of-root delete.
  - restored TLS verification for SAMI TTS by default.
  - added cloud download URL/header/size guards.
- API/CLI standardization:
  - unified machine-readable `--json` output for key scripts.
  - added strict mode for validator (`--strict`).
  - centralized runtime config (`scripts/utils/config.py`).
- Quality engineering:
  - expanded unit tests for security guards.
  - added repo hygiene and data schema checks.
  - added CI lint/format/test/schema pipeline.
- Repo organization:
  - removed tracked runtime artifacts and cache binaries.
  - added compatibility wrappers and common logger utility.
