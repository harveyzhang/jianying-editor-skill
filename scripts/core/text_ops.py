import asyncio
import copy
import os
import re
import threading
from typing import Union

import pyJianYingDraft as draft
from utils.formatters import safe_tim


class TextOpsMixin:
    """
    JyProject 的文本与字幕 Mixin。
    """

    def add_text_simple(
        self,
        text: str,
        start_time: Union[str, int] = None,
        duration: Union[str, int] = "3s",
        track_name: str = "Subtitles",
        **kwargs,
    ):
        if start_time is None:
            start_time = self.get_track_duration(track_name)
        self._ensure_track(draft.TrackType.text, track_name)

        start_us = safe_tim(start_time)
        dur_us = safe_tim(duration)

        # 兼容高层参数：动画参数不透传给 TextSegment，避免底层 __init__ 报 unexpected kw。
        anim_in = kwargs.pop("anim_in", None)
        anim_out = kwargs.pop("anim_out", None)
        anim_loop = kwargs.pop("anim_loop", None)
        anim_in_duration = kwargs.pop("anim_in_duration", None)
        anim_out_duration = kwargs.pop("anim_out_duration", None)
        anim_loop_duration = kwargs.pop("anim_loop_duration", None)
        font_size = kwargs.pop("font_size", None)
        color_rgb = kwargs.pop("color_rgb", None)

        # 仅透传 TextSegment 支持的字段
        allowed_keys = {
            "font",
            "style",
            "clip_settings",
            "border",
            "background",
            "shadow",
            "rich_spans",
        }
        text_kwargs = {k: v for k, v in kwargs.items() if k in allowed_keys}
        # 统一默认字幕样式：字号 5 + 黑色描边
        if "style" not in text_kwargs:
            style_kwargs = {"size": float(font_size) if font_size is not None else 5.0}
            if color_rgb is not None:
                style_kwargs["color"] = tuple(color_rgb)
            text_kwargs["style"] = draft.TextStyle(**style_kwargs)
        if "border" not in text_kwargs:
            text_kwargs["border"] = draft.TextBorder(color=(0.0, 0.0, 0.0), alpha=1.0, width=40.0)
        if "clip_settings" not in text_kwargs:
            text_kwargs["clip_settings"] = draft.ClipSettings(transform_y=-0.8)

        seg = draft.TextSegment(text, draft.Timerange(start_us, dur_us), **text_kwargs)

        # 为动画名称做同义词+模糊解析，支持如 "Typewriter" -> "复古打字机"
        if anim_in:
            intro_enum = self._resolve_enum(draft.TextIntro, str(anim_in))
            if intro_enum:
                seg.add_animation(intro_enum, duration=anim_in_duration)
        if anim_out:
            outro_enum = self._resolve_enum(draft.TextOutro, str(anim_out))
            if outro_enum:
                seg.add_animation(outro_enum, duration=anim_out_duration)
        if anim_loop:
            loop_enum = self._resolve_enum(draft.TextLoopAnim, str(anim_loop))
            if loop_enum:
                seg.add_animation(loop_enum, duration=anim_loop_duration)

        self.script.add_segment(seg, track_name)
        return seg

    def add_rich_text(
        self,
        text: str,
        highlights: list,
        start_time: Union[str, int] = None,
        duration: Union[str, int] = "3s",
        track_name: str = "Subtitles",
        **kwargs,
    ):
        """
        添加富文本字幕，支持按关键词高亮。
        highlights 格式: [{"word": "99%", "color": (1,0,0), "bold": True}, ...]
        """
        # 按字符计算覆盖样式，再合并为覆盖全文 [0, len(text)] 的连续区间，
        # 避免未高亮文字缺少样式区间而被客户端以默认大字号渲染。
        char_overrides = [{} for _ in range(len(text))]
        for h in highlights or []:
            word = h.get("word")
            if not word:
                continue
            override = {
                k: h[k]
                for k in ("color", "size", "bold", "italic", "underline")
                if h.get(k) is not None
            }
            start = 0
            while True:
                idx = text.find(word, start)
                if idx == -1:
                    break
                for pos in range(idx, idx + len(word)):
                    char_overrides[pos].update(override)
                start = idx + len(word)

        spans = []
        if text:
            seg_start = 0
            seg_style = char_overrides[0]
            for i in range(1, len(text)):
                if char_overrides[i] != seg_style:
                    spans.append(draft.RichTextSpan(seg_start, i, **seg_style))
                    seg_start = i
                    seg_style = char_overrides[i]
            spans.append(draft.RichTextSpan(seg_start, len(text), **seg_style))

        if spans:
            kwargs["rich_spans"] = spans
        return self.add_text_simple(text, start_time, duration, track_name, **kwargs)

    def set_subtitle_keywords(self, keywords_config: dict):
        """设置字幕关键词高亮配置，注入 draft_info.json 的 config 节点"""
        self.script.subtitle_keywords_config = keywords_config

    def import_srt(
        self,
        srt_path: str,
        track_name: str = "Subtitles",
        **kwargs,
    ):
        """导入 SRT 字幕文件到指定文本轨道，底层委托给 ScriptFile.import_srt。"""
        if not srt_path or not os.path.exists(srt_path):
            raise FileNotFoundError(f"SRT file not found: {srt_path}")
        return self.script.import_srt(srt_path, track_name, **kwargs)

    def add_narrated_subtitles(
        self,
        text: str,
        speaker: str = "zh_female_xiaopengyou",
        start_time: Union[str, int] = None,
        track_name: str = "Subtitles",
        clip_settings=None,
    ):
        if start_time is None:
            start_time = self.get_track_duration(track_name)
        curr_us = safe_tim(start_time)
        if clip_settings is None:
            clip_settings = draft.ClipSettings(transform_y=-0.8)
        chosen_backend = None

        parts = [p for p in re.split(r"([，。！？、\n\r]+)", text) if p.strip()]
        sentences = []
        for i in range(0, len(parts), 2):
            s = parts[i]
            if i + 1 < len(parts):
                s += parts[i + 1]
            sentences.append(s.strip())

        for s in sentences:
            clean_text = s.rstrip("，。！？、\n\r ")
            if not clean_text:
                continue

            audio_seg, backend_used = self.add_tts_intelligent(
                clean_text,
                speaker=speaker,
                start_time=curr_us,
                tts_backend=chosen_backend,
                allow_fallback=(chosen_backend is None),
                return_backend=True,
            )
            if audio_seg:
                if chosen_backend is None:
                    chosen_backend = backend_used
                actual_dur_us = audio_seg.target_timerange.duration
                subtitle_style = draft.TextStyle(size=5.0)
                subtitle_border = draft.TextBorder(color=(0.0, 0.0, 0.0), alpha=1.0, width=40.0)
                self.add_text_simple(
                    clean_text,
                    start_time=curr_us,
                    duration=actual_dur_us,
                    track_name=track_name,
                    clip_settings=copy.deepcopy(clip_settings),
                    style=subtitle_style,
                    border=subtitle_border,
                )
                curr_us += actual_dur_us + 100000
            else:
                if chosen_backend is not None:
                    raise RuntimeError(
                        f"TTS segment failed under locked backend '{chosen_backend}'. "
                        "Stopped to avoid mixed voice providers."
                    )
        return curr_us

    def add_tts_intelligent(
        self,
        text: str,
        speaker: str = "zh_male_huoli",
        start_time: Union[str, int] = None,
        track_name: str = "VoiceOver",
        tts_backend: str = None,
        allow_fallback: bool = True,
        return_backend: bool = False,
    ):
        import uuid

        from universal_tts import generate_voice_with_meta

        if start_time is None:
            start_time = self.get_track_duration(track_name)

        temp_dir = os.path.join(self.root, self.name, "temp_assets")
        os.makedirs(temp_dir, exist_ok=True)
        output_file = os.path.join(temp_dir, f"tts_{uuid.uuid4().hex[:8]}.mp3")

        async def _generate():
            return await generate_voice_with_meta(
                text,
                output_file,
                speaker,
                backend=tts_backend,
                allow_fallback=allow_fallback,
                sami_retries=0,
            )

        try:
            asyncio.get_running_loop()
            loop_running = True
        except Exception:
            loop_running = False

        if loop_running:
            box = {"path": None, "err": None}

            def _worker():
                try:
                    box["path"] = asyncio.run(_generate())
                except Exception as e:
                    box["err"] = e

            t = threading.Thread(target=_worker, daemon=True)
            t.start()
            t.join()
            if box["err"] is not None:
                raise box["err"]
            actual_path, backend_used = box["path"] if box["path"] else (None, None)
        else:
            actual_path, backend_used = asyncio.run(_generate())

        if not actual_path:
            return (None, None) if return_backend else None
        seg = self.add_media_safe(actual_path, start_time, track_name=track_name)
        return (seg, backend_used) if return_backend else seg

    async def add_tts_intelligent_async(
        self,
        text: str,
        speaker: str = "zh_male_huoli",
        start_time: Union[str, int] = None,
        track_name: str = "VoiceOver",
    ):
        import uuid

        from universal_tts import generate_voice

        if start_time is None:
            start_time = self.get_track_duration(track_name)

        temp_dir = os.path.join(self.root, self.name, "temp_assets")
        os.makedirs(temp_dir, exist_ok=True)
        output_file = os.path.join(temp_dir, f"tts_{uuid.uuid4().hex[:8]}.mp3")
        actual_path = await generate_voice(text, output_file, speaker)
        if not actual_path:
            return None
        return self.add_media_safe(actual_path, start_time, track_name=track_name)
