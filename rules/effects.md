---
name: effects
description: Searching for and applying effects, filters, and transitions.
metadata:
  tags: effects, filters, transitions, search, asset_id
---

# Effects, Filters & Transitions

Jianying uses unique string IDs (e.g., `734521...`) for local assets. These IDs change or vary by version.
**You MUST NOT guess IDs.** You MUST search for them first.

## 1. Search for Asset IDs

Use the `asset_search.py` script to find the correct ID for a request.

```bash
# Syntax
python <SKILL_ROOT>/scripts/asset_search.py "<Keyword>" -c <Category>

# Categories (-c):
# - filters (滤镜)
# - video_scene_effects (画面特效)
# - transitions (转场)
# - text_animations (文字动画)

# Example: Search for "Glitch" effects
python <SKILL_ROOT>/scripts/asset_search.py "故障" -c video_scene_effects
# Output: [Found] Name: 故障_I, ID: 1234567...
```

## 2. Apply in Code

Use the implemented `JyProject` wrapper methods `add_effect_simple()` and `add_transition_simple()`:

```python
# Add a scene effect on its own track
project.add_effect_simple("故障_I", start_time="0s", duration="3s", track_name="EffectTrack")

# Add a transition between video clips (pass the segment or track_name)
video_seg = project.add_media_safe("/path/to/video.mp4", start_time="0s", duration="5s", track_name="VideoTrack")
project.add_transition_simple("叠化", video_segment=video_seg, duration="1s")
# Or attach to the last segment on a named track:
# project.add_transition_simple("叠化", duration="1s", track_name="VideoTrack")
```

Enum names support Chinese/English synonyms resolved through `scripts/utils/constants.py`. Verify available names with `scripts/asset_search.py` before calling.
