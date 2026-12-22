---
name: text-subtitles
description: Rules for adding text, subtitles, captions, and styled text (花字/Flower Text).
metadata:
  tags: text, subtitles, captions, font, styled-text, flower-text
---

# Text & Subtitles

Use `add_text_simple()` for plain or styled titles (with `TextStyle`, `TextBorder`, `TextBackground`, and `TextShadow`), `add_rich_text()` for keyword-highlighted text, or `import_srt()` for SRT subtitles.

## 1. Plain Text (普通文字)

```python
project.add_text_simple(
    text="Hello World",
    start_time="0s",
    duration="3s",
    clip_settings=draft.ClipSettings(transform_y=-0.8),  # Vertical position: -1.0 (bottom) to 1.0 (top)
    font_size=12.0,         # Scale factor (approximate)
    color_rgb=(1, 1, 1),    # RGB tuple (0-1)
    anim_in=None            # Optional animation identifier (e.g. "打字机_I")
)
```

### Constraints
- **Vertical Position (`clip_settings.transform_y`)**:
- `-0.8` is standard for subtitles.
- `0.0` is centered.
- `0.8` is for titles/headers.
- **Duration**: MUST be specified explicitly (e.g., `"3s"`).

## 2. Styled Titles (Font, Border, Background, Shadow)

When the user asks for **styled titles, outlines, backgrounds, or shadows**, pass `pyJianYingDraft` styling objects into `add_text_simple()`.

```python
project.add_text_simple(
    text="Styled Title",
    start_time="5s",
    duration="3s",
    style=draft.TextStyle(size=10.0, bold=True, color=(1.0, 0.9, 0.2)),
    border=draft.TextBorder(color=(0.0, 0.0, 0.0), alpha=1.0, width=40.0),
    background=draft.TextBackground(color="#000000", alpha=0.6, round_radius=0.2),
    shadow=draft.TextShadow(alpha=0.8, color=(0.0, 0.0, 0.0)),
    clip_settings=draft.ClipSettings(transform_y=0.0),
    anim_in="复古打字机",
)
```

> **Note**: `data/cloud_text_styles.csv` is an optional reference index of locally scanned style IDs (no standalone wrapper method is exposed in `JyProject`). Proprietary effect bundles are not shipped in this repository.

### AI Decision Guide
- **User says "add subtitle / 字幕"** -> Use `add_text_simple()` or `add_narrated_subtitles()`.
- **User says "add styled title / outline / shadow / 标题样式"** -> Use `add_text_simple()` with `style`, `border`, `background`, `shadow`.
- **User says "highlight keywords / 关键词高亮"** -> Use `add_rich_text()`.
- **User says "add text animation / 文字动画"** -> Use `anim_in`, `anim_out`, or `anim_loop` in `add_text_simple()`.

## 3. Auto-Layering (Anti-Collision)

If you add multiple text clips that overlap in time on the same logical track (e.g., all named "Subtitle"), the wrapper will **automatically** create new layers/tracks to prevent collision crashes.
You do not need to manually calculate tracks for overlapping text.

## 4. Rich Text & Keyword Highlighting (富文本/高亮)

Use `add_rich_text()` to highlight specific keywords within a text clip.

```python
project.add_rich_text(
    text="Wait for the 99% logic to complete.",
    highlights=[
        {"word": "99%", "color": (1, 0, 0), "bold": True, "size": 15.0}, # Red, Bold, Larger
        {"word": "logic", "italic": True}                              # Italic
    ],
    start_time="2s",
    duration="3s",
    font_size=12.0
)
```

**Note**: Highlighting is based on substring matching. If multiple matches exist, all will be highlighted.

## 5. Importing SRT Subtitles

```python
project.import_srt(os.path.expanduser("~/assets/subs.srt"), track_name="Subtitles")
```

## Data Context
- `data/cloud_text_styles.csv`: Index of scanned flower text style IDs (proprietary effect bundles are not shipped in this repo).
- `data/text_animations.csv`: Index of available text intro/outro animations.
