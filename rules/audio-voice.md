---
name: audio-voice-generative
description: Rules for generating Edge TTS voiceover and importing local or synced BGM audio.
metadata:
  tags: tts, voiceover, bgm, audio, edge-tts
---

# Audio & Voice Rules

## 1) TTS via Edge-TTS (Preferred)

Use `project.add_tts_intelligent(...)` for narration. The runtime uses `edge-tts` (internal SAMI backend was removed for compliance reasons).

```python
seg = project.add_tts_intelligent(
    "你好，我是全自动剪辑助手。",
    speaker="zh-CN-YunxiNeural",
    start_time="0s",
    track_name="AudioTrack",
)
```

Supported speaker formats:

- Standard `edge-tts` Neural voices (recommended): e.g. `zh-CN-YunxiNeural`, `zh-CN-XiaoxiaoNeural`, `zh-CN-YunjianNeural`, `en-US-AriaNeural`
- Legacy aliases (auto-mapped to Edge Neural voices): `zh_male_huoli`, `zh_female_xiaopengyou`, `zh_female_inspirational`

## 2) TTS + Subtitles Sync

Use `project.add_narrated_subtitles(...)` when you need aligned narration and subtitles in one call.

```python
project.add_narrated_subtitles(
    "欢迎来到 AI 剪辑教程。今天我们演示自动旁白与字幕对齐。",
    speaker="zh-CN-XiaoxiaoNeural",
    start_time="1s",
    track_name="Subtitles",
)
```

## 3) BGM / SFX Sourcing

Use local audio files directly (preferred and deterministic):

```python
bgm = project.add_audio_safe("/path/to/bgm.mp3", start_time="0s", duration="12s", track_name="BGM_Track")
if bgm:
    bgm.volume = 0.6
```

If you have previously downloaded/played audio cached inside your own local JianYing installation, run `python scripts/sync_jy_assets.py` to populate `data/jy_cached_audio.csv` and import from the resulting local paths via `add_audio_safe(...)`.

> Note: Unofficial JianYing cloud asset ID auto-resolution has been removed for compliance reasons. `add_cloud_media()` / `add_cloud_music()` only work when an explicit safe URL or local cache entry is already present.

## 4) Mandatory Mixing Rule

When narration and background music coexist, set BGM volume to `0.6` by default.
