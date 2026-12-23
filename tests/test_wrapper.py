# ruff: noqa: E402

import asyncio
import json
import os
import shutil
import sys
import unittest
from unittest.mock import patch

# Bootstrap path
current_dir = os.path.dirname(os.path.abspath(__file__))
skill_root = os.path.dirname(current_dir)
scripts_path = os.path.join(skill_root, "scripts")
vendor_path = os.path.join(scripts_path, "vendor")
if scripts_path not in sys.path:
    sys.path.insert(0, scripts_path)
if vendor_path not in sys.path:
    sys.path.insert(0, vendor_path)

from cloud_manager import CloudManager
from core.mocking_ops import MockAudioMaterial, MockVideoMaterial
from draft_inspector import cmd_summary
from jy_wrapper import JyProject, draft
from universal_tts import _resolve_edge_voice, generate_voice_with_meta
from utils.formatters import find_draft_content_path, is_capcut_root, safe_tim
from utils.media_normalizer import should_normalize_video_for_jianying
from utils.skill_path import _build_candidates


class TestJyWrapper(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # 使用临时目录作为测试环境
        cls.test_output = os.path.join(current_dir, "output")
        if os.path.exists(cls.test_output):
            shutil.rmtree(cls.test_output)
        os.makedirs(cls.test_output)

        # 准备一个假的素材文件用于测试 (空文件即可，只要路径存在)
        cls.test_media = os.path.join(cls.test_output, "test_video.mp4")
        with open(cls.test_media, "wb") as f:
            f.write(b"\x00" * 1024)

    def test_01_initialization(self):
        """测试项目初始化与路径探测"""
        p = JyProject("TestInit", drafts_root=self.test_output, overwrite=True)
        self.assertTrue(os.path.exists(os.path.join(self.test_output, "TestInit")))
        self.assertIsInstance(p.script, draft.ScriptFile)

    def test_02_add_text_simple(self):
        """测试文本添加与模糊匹配"""
        p = JyProject("TestText", drafts_root=self.test_output, overwrite=True)
        # 测试模糊匹配 "Typewriter" -> "复古打字机"
        seg = p.add_text_simple("Hello", "0s", "3s", anim_in="Typewriter")
        self.assertIsNotNone(seg)
        # 验证是否真的添加到了轨道
        # 注意：这里需要根据底层库的具体结构来断言
        # 兼容 Dict/List
        tracks_iter = (
            p.script.tracks.values() if isinstance(p.script.tracks, dict) else p.script.tracks
        )

        found = False
        for track in tracks_iter:
            t_type = getattr(track, "track_type", None) or getattr(track, "type", None)
            if t_type == draft.TrackType.text:
                if len(track.segments) > 0:
                    found = True
                    break
        self.assertTrue(found, "Text segment should be added to a text track")

    def test_03_ensure_track_logic(self):
        """测试轨道去重逻辑"""
        p = JyProject("TestTrack", drafts_root=self.test_output)
        p._ensure_track(draft.TrackType.text, "MyTrack")
        p._ensure_track(draft.TrackType.text, "MyTrack")

        count = 0
        tracks_iter = (
            p.script.tracks.values() if isinstance(p.script.tracks, dict) else p.script.tracks
        )
        for t in tracks_iter:
            if hasattr(t, "name") and t.name == "MyTrack":
                count += 1
        self.assertEqual(count, 1, "Track should not be duplicated")

    def test_04_add_transition_simple(self):
        """测试转场添加 (API 稳定性测试)"""
        p = JyProject("TestTrans", drafts_root=self.test_output)
        # 需要两个片段
        p.add_media_safe(self.test_media, "0s", "3s", track_name="V1")
        p.add_media_safe(self.test_media, "3s", "3s", track_name="V1")

        # 尝试添加转场
        # 注意：由于我们用的是假素材，add_media_safe 可能会因为读取时长失败。
        # 此时 add_media_safe 应该返回 None 且打印错误，但不 Crash。
        # 我们这里主要测试 Wrapper 的健壮性。
        p.add_transition_simple("BlackFade", duration="0.5s", track_name="V1")
        # 只要不报错 Crash 就算通过

    def test_05_project_name_sanitization(self):
        """测试 project_name 会被安全化且不越界到 root 外"""
        p = JyProject("..\\..\\Bad:Name*", drafts_root=self.test_output, overwrite=True)
        self.assertNotIn("..", p.name)
        self.assertNotIn(":", p.name)
        self.assertTrue(os.path.abspath(p.draft_dir).startswith(os.path.abspath(self.test_output)))

    def test_06_cloud_url_guard(self):
        """测试云下载 URL 安全校验：阻断 localhost/私网地址"""
        cm = CloudManager()
        self.assertTrue(cm._is_safe_download_url("https://example.com/a.mp4"))
        self.assertFalse(cm._is_safe_download_url("http://127.0.0.1/test.mp4"))
        self.assertFalse(cm._is_safe_download_url("http://localhost/test.mp4"))

    def test_07_cloud_header_guard(self):
        """测试下载响应头校验：拦截 html 和超大文件"""
        cm = CloudManager()

        class Resp:
            def __init__(self, headers):
                self.headers = headers

        self.assertFalse(cm._validate_response_headers(Resp({"Content-Type": "text/html"})))
        self.assertFalse(cm._validate_response_headers(Resp({"Content-Type": "application/json"})))
        self.assertFalse(
            cm._validate_response_headers(
                Resp({"Content-Type": "video/mp4", "Content-Length": str(1024 * 1024 * 1024)})
            )
        )
        self.assertTrue(
            cm._validate_response_headers(
                Resp({"Content-Type": "video/mp4", "Content-Length": "1024"})
            )
        )

    def test_08_safe_join_root_guard(self):
        """测试安全路径拼接：阻断越界路径"""
        p = JyProject("SafeJoin", drafts_root=self.test_output, overwrite=True)
        with self.assertRaises(ValueError):
            p._safe_join_root("..", "..", "Windows")

    def test_09_safe_tim_int_us_not_scaled(self):
        """测试 safe_tim 对 int 输入按微秒处理，避免 55h 级别放大"""
        self.assertEqual(safe_tim(200000), 200000)  # 0.2s
        self.assertEqual(safe_tim(1.5), 1500000)  # float 仍按秒解析

    def test_10_safe_tim_explicit_units(self):
        """测试 safe_tim 支持 ms/us 和复合单位字符串"""
        self.assertEqual(safe_tim("500ms"), 500000)
        self.assertEqual(safe_tim("200000us"), 200000)
        self.assertEqual(safe_tim("1m2.5s"), 62500000)
        self.assertEqual(safe_tim("1h2m3s500ms"), 3723500000)

    def test_11_audio_auto_layering(self):
        """测试音频轨道重叠时自动创建后缀轨道"""
        p = JyProject("TestAudioLayer", drafts_root=self.test_output, overwrite=True)

        def fake_audio_material(path):
            return MockAudioMaterial(f"mat_{os.path.basename(path)}", 3000000, "TestAudio", path)

        with patch("core.media_ops.draft.AudioMaterial", side_effect=fake_audio_material):
            first = p.add_audio_safe(
                "voice_a.mp3", start_time="0s", duration="2s", track_name="AudioTrack"
            )
            second = p.add_audio_safe(
                "voice_b.mp3", start_time="1s", duration="2s", track_name="AudioTrack"
            )

        self.assertIsNotNone(first)
        self.assertIsNotNone(second)
        self.assertIn("AudioTrack", p.script.tracks)
        self.assertIn("AudioTrack_1", p.script.tracks)
        self.assertEqual(len(p.script.tracks["AudioTrack"].segments), 1)
        self.assertEqual(len(p.script.tracks["AudioTrack_1"].segments), 1)

    def test_12_draft_inspector_reads_draft_info(self):
        """测试 draft_inspector 兼容 v5.9+ 的 draft_info.json"""
        p = JyProject("TestInspectorInfo", drafts_root=self.test_output, overwrite=True)
        p.add_text_simple("Hello", "0s", "1s")
        p.save()

        res = cmd_summary(
            root=self.test_output,
            name=None,
            path=os.path.join(self.test_output, "TestInspectorInfo"),
        )

        self.assertTrue(res["ok"], res.get("reason"))
        self.assertEqual(res["data"]["name"], "TestInspectorInfo")
        self.assertGreaterEqual(res["data"]["track_count"], 1)

    def test_13_late_transition_material_registered(self):
        """测试片段上轨后再添加转场时，保存前能补齐转场素材"""
        p = JyProject("TestLateTransition", drafts_root=self.test_output, overwrite=True)
        p._ensure_track(draft.TrackType.video, "V1")
        mat = MockVideoMaterial("video_mat", 3000000, "Video", "video.mp4")
        mat.width = 1920
        mat.height = 1080
        seg = draft.VideoSegment(mat, draft.trange(0, 3000000))

        p.script.add_segment(seg, "V1")
        self.assertEqual(len(p.script.materials.transitions), 0)

        seg.add_transition(next(iter(draft.TransitionType)), duration="0.5s")
        p.script.register_all_segment_extras()

        self.assertEqual(len(p.script.materials.transitions), 1)
        self.assertEqual(p.script.materials.transitions[0].global_id, seg.transition.global_id)

    def test_14_cloud_find_asset_allows_missing_static_url(self):
        """测试 CSV 中 URL 为空的云音乐仍可按 ID 命中，供运行时刷新 URL"""
        cm = CloudManager()
        asset = cm.find_asset("7176685873453500417")

        self.assertIsNotNone(asset)
        self.assertEqual(asset["id"], "7176685873453500417")
        self.assertEqual(asset.get("source_db"), "cloud_music_library.csv")

    def test_15_cloud_resolve_url_by_id_disabled_without_external_request(self):
        """测试已移除非公开云端 ID 解析接口且不发起未授权外部请求"""
        cm = CloudManager()
        asset = {
            "id": "7176685873453500417",
            "name": "More of My Time (Lofi)",
            "url": "",
            "source_db": "cloud_music_library.csv",
            "type": "VLOG",
        }

        with patch("cloud_manager.requests.post") as mocked_post:
            url = cm._resolve_url_by_id(asset)

        self.assertIsNone(url)
        self.assertEqual(asset["url"], "")
        mocked_post.assert_not_called()

    def test_16_macos_media_staging_copies_into_draft_dir(self):
        """测试 macOS 下素材会复制进草稿目录内部，避免剪映沙盒权限问题"""
        p = JyProject("TestMacStage", drafts_root=self.test_output, overwrite=True)

        with patch("core.media_ops.sys.platform", "darwin"):
            staged = p._stage_media_for_jianying(self.test_media)

        self.assertTrue(staged.startswith(os.path.join(p.draft_dir, "media")))
        self.assertTrue(os.path.exists(staged))
        self.assertNotEqual(os.path.abspath(self.test_media), os.path.abspath(staged))

    def test_17_video_normalizer_detects_jianying_unfriendly_geometry(self):
        """测试非常规视频参数会触发剪映兼容转码"""
        with patch(
            "utils.media_normalizer._probe_video",
            return_value={
                "codec_name": "h264",
                "pix_fmt": "yuv420p",
                "width": 2046,
                "height": 1080,
            },
        ):
            self.assertTrue(should_normalize_video_for_jianying("bad.mp4"))

        with patch(
            "utils.media_normalizer._probe_video",
            return_value={
                "codec_name": "h264",
                "pix_fmt": "yuv420p",
                "width": 1920,
                "height": 1080,
            },
        ):
            self.assertFalse(should_normalize_video_for_jianying("ok.mp4"))

    def test_18_staged_media_and_local_material_id_stable(self):
        """测试本地视频导入时自动暂存自包含且生成非空稳定的 local_material_id"""
        real_video = os.path.join(skill_root, "assets", "video.mp4")
        p = JyProject("TestStageAndId", drafts_root=self.test_output, overwrite=True)
        seg = p.add_media_safe(real_video)
        self.assertIsNotNone(seg)
        # 路径应被暂存至 materials 目录
        self.assertTrue(
            seg.material_instance.path.startswith(os.path.join(p.draft_dir, "materials"))
        )
        # local_material_id 必须非空且等于文件名 stem
        expected_stem = os.path.splitext(os.path.basename(seg.material_instance.path))[0]
        self.assertEqual(seg.material_instance.local_material_id, expected_stem)
        self.assertTrue(len(seg.material_instance.local_material_id) > 0)

    def test_19_cloud_music_download_failure_aborts_without_dummy_path(self):
        """测试云音乐下载失败时不会注入不存在的虚拟文件路径"""
        p = JyProject("TestCloudMusicFail", drafts_root=self.test_output, overwrite=True)
        with patch.object(p.cloud_manager, "download_asset", return_value=None):
            seg = p.add_cloud_music("non_existent_music_id_99999")
            self.assertIsNone(seg)
            # 音频轨道不应存在失效段
            tracks = [t for t in p.script.tracks if t.type == draft.TrackType.audio]
            for t in tracks:
                self.assertEqual(len(t.segments), 0)

    def test_20_capcut_non_ascii_project_name_sanitized(self):
        """测试 CapCut 环境下非 ASCII 中文项目名被自动转为 ASCII 并补齐 CapCut 元数据"""
        capcut_root = os.path.join(
            self.test_output, "CapCut", "User Data", "Projects", "com.lveditor.draft"
        )
        p = JyProject("Demo_中文剪辑项目", drafts_root=capcut_root, overwrite=True)
        self.assertTrue(p.name.isascii())
        self.assertIn("Demo", p.name)
        p.save()
        info_path = find_draft_content_path(p.draft_dir)
        self.assertIsNotNone(info_path)
        with open(info_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        self.assertEqual(data["platform"]["app_source"], "cc")
        self.assertEqual(data["platform"]["app_id"], 359289)
        self.assertEqual(data["new_version"], "189.0.0")

    def test_21_jianying_root_keeps_chinese_name_when_capcut_app_exists(self):
        """测试双装环境下明确操作剪映目录时不会被 CapCut 误判改名或写入 cc 签名"""
        jy_root = os.path.join(
            self.test_output, "JianyingPro", "User Data", "Projects", "com.lveditor.draft"
        )
        real_exists = os.path.exists

        def fake_exists(path):
            if path == "/Applications/CapCut.app":
                return True
            return real_exists(path)

        env_clean = {k: v for k, v in os.environ.items() if k != "JY_TARGET_APP"}
        with (
            patch.dict(os.environ, env_clean, clear=True),
            patch("sys.platform", "darwin"),
            patch("os.path.exists", side_effect=fake_exists),
        ):
            self.assertFalse(is_capcut_root(jy_root))
            p = JyProject("中文剪映工程", drafts_root=jy_root, overwrite=True)
            self.assertEqual(p.name, "中文剪映工程")
            p.save()
            info_path = find_draft_content_path(p.draft_dir)
            self.assertIsNotNone(info_path)
            with open(info_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            self.assertNotEqual(data.get("platform", {}).get("app_source"), "cc")

    def test_22_universal_tts_edge_only_and_voice_mapping(self):
        """测试已移除 SAMI 且 Edge TTS 音色映射正确"""
        out_path = os.path.join(self.test_output, "unused.ogg")
        res = asyncio.run(
            generate_voice_with_meta("你好", out_path, backend="sami", allow_fallback=False)
        )
        self.assertEqual(res, (None, None))
        self.assertEqual(_resolve_edge_voice("zh-CN-YunxiNeural"), "zh-CN-YunxiNeural")
        self.assertEqual(_resolve_edge_voice("en-US-AriaNeural"), "en-US-AriaNeural")
        self.assertEqual(_resolve_edge_voice("zh_male_huoli"), "zh-CN-YunxiNeural")
        self.assertEqual(_resolve_edge_voice("zh_female_xiaopengyou"), "zh-CN-XiaoxiaoNeural")

    def test_23_skill_path_supports_major_agents(self):
        """测试 skill_path 候选覆盖主流 AI Agent 目录"""
        candidates = [p.replace("\\", "/") for p in _build_candidates(skill_root)]
        for marker in (".claude/", ".codex/", ".cursor/", ".agent/", ".agents/", ".trae/"):
            self.assertTrue(
                any(marker in c for c in candidates),
                f"Expected agent path marker {marker} in skill candidates",
            )

    def test_24_video_normalizer_handles_missing_ffprobe(self):
        """测试系统缺少 ffprobe 时视频探测安全降级而不抛出 FileNotFoundError"""
        from unittest.mock import patch

        from utils.media_normalizer import should_normalize_video_for_jianying

        with patch(
            "utils.media_normalizer.subprocess.run",
            side_effect=FileNotFoundError("ffprobe"),
        ):
            self.assertFalse(should_normalize_video_for_jianying("any.mp4"))

    def test_25_import_srt_wrapper(self):
        """测试 JyProject.import_srt 导入字幕并在缺失文件时抛出 FileNotFoundError"""
        p = JyProject("TestImportSrt", drafts_root=self.test_output, overwrite=True)
        srt_path = os.path.join(self.test_output, "sample.srt")
        with open(srt_path, "w", encoding="utf-8") as f:
            f.write(
                "1\n00:00:00,000 --> 00:00:01,500\nFirst subtitle\n\n"
                "2\n00:00:01,500 --> 00:00:03,000\nSecond subtitle\n"
            )

        p.import_srt(srt_path, track_name="Subtitles")
        p.save()

        sub_track = p.script.tracks.get("Subtitles")
        self.assertIsNotNone(sub_track)
        self.assertEqual(len(sub_track.segments), 2)

        with self.assertRaises(FileNotFoundError):
            p.import_srt(os.path.join(self.test_output, "missing.srt"), track_name="Subtitles")

    def test_26_from_template_clones_existing_draft(self):
        """测试 JyProject.from_template 安全克隆草稿及路径/重名校验"""
        base = JyProject("TemplateBase", drafts_root=self.test_output, overwrite=True)
        base.add_text_simple("Base title", "0s", "2s", track_name="Subtitles")
        base.save()

        cloned = JyProject.from_template(
            "TemplateBase",
            "ClonedDraft",
            drafts_root=self.test_output,
            overwrite=True,
        )
        cloned.add_text_simple("Cloned extra", "2s", "2s", track_name="Subtitles")
        cloned.save()

        base_info = find_draft_content_path(os.path.join(self.test_output, "TemplateBase"))
        cloned_info = find_draft_content_path(os.path.join(self.test_output, "ClonedDraft"))
        self.assertTrue(os.path.exists(base_info))
        self.assertTrue(os.path.exists(cloned_info))
        self.assertNotEqual(base_info, cloned_info)

        with self.assertRaises(ValueError):
            JyProject.from_template(
                "../Escape",
                "BadClone",
                drafts_root=self.test_output,
                overwrite=True,
            )

        with self.assertRaises(ValueError):
            JyProject.from_template(
                "TemplateBase",
                "TemplateBase",
                drafts_root=self.test_output,
                overwrite=True,
            )

    def test_27_add_rich_text_covers_full_text_range(self):
        """测试 add_rich_text 生成覆盖全文的连续样式区间，未高亮文字保持基础字号"""
        p = JyProject("TestRichFull", drafts_root=self.test_output, overwrite=True)
        text = "支持 macOS 剪映 12.0 自动化草稿"
        seg = p.add_rich_text(
            text,
            highlights=[{"word": "12.0", "color": (1.0, 0.85, 0.2), "bold": True}],
            font_size=6.0,
        )
        styles = json.loads(seg.export_material()["content"])["styles"]
        idx = text.find("12.0")
        self.assertEqual(
            [s["range"] for s in styles],
            [[0, idx], [idx, idx + 4], [idx + 4, len(text)]],
        )
        for s in styles:
            self.assertEqual(s["size"], 6.0)
        self.assertTrue(styles[1]["bold"])
        self.assertEqual(styles[1]["fill"]["content"]["solid"]["color"], [1.0, 0.85, 0.2])
        for s in (styles[0], styles[2]):
            self.assertFalse(s["bold"])
            self.assertEqual(s["fill"]["content"]["solid"]["color"], [1.0, 1.0, 1.0])

    def test_28_tts_output_uses_clean_mp3_extension(self):
        """测试 Edge TTS 输出路径为干净的 .mp3 而非 .ogg.mp3"""
        import types

        class FakeCommunicate:
            def __init__(self, text, voice):
                pass

            async def save(self, path):
                with open(path, "wb") as f:
                    f.write(b"")

        fake_module = types.SimpleNamespace(Communicate=FakeCommunicate)
        out_ogg = os.path.join(self.test_output, "sample.ogg")
        with patch.dict(sys.modules, {"edge_tts": fake_module}):
            res = asyncio.run(generate_voice_with_meta("你好", out_ogg))
        self.assertEqual(res, (os.path.join(self.test_output, "sample.mp3"), "edge"))

    def test_29_jianying_metadata_patches_duration_without_capcut_signature(self):
        """测试剪映专业版草稿保存后补齐时长元数据且不写入 CapCut 签名"""
        jy_root = os.path.join(
            self.test_output, "JianyingPro", "User Data", "Projects", "com.lveditor.draft"
        )
        env_clean = {k: v for k, v in os.environ.items() if k != "JY_TARGET_APP"}
        with patch.dict(os.environ, env_clean, clear=True):
            p = JyProject("MetaDuration", drafts_root=jy_root, overwrite=True)
            p.add_text_simple("meta", "0s", "3s")
            p.save()
        with open(os.path.join(p.draft_dir, "draft_meta_info.json"), "r", encoding="utf-8") as f:
            meta = json.load(f)
        self.assertGreaterEqual(meta["tm_duration"], 3_000_000)
        with open(find_draft_content_path(p.draft_dir), "r", encoding="utf-8") as f:
            info = json.load(f)
        self.assertNotEqual(info.get("platform", {}).get("app_source"), "cc")

    def test_30_media_ops_forwards_speed_volume_and_clip_settings(self):
        """测试 add_clip / add_media_safe / add_audio_safe 正确透传 speed/volume/clip_settings"""
        video_path = os.path.join(skill_root, "assets", "video.mp4")
        cover_path = os.path.join(skill_root, "assets", "cover.png")
        audio_path = os.path.join(skill_root, "assets", "audio.mp3")
        p = JyProject("TestMediaKwargs", drafts_root=self.test_output, overwrite=True)

        vseg = p.add_clip(
            video_path,
            source_start="1s",
            duration="2s",
            target_start="0s",
            speed=2.0,
            volume=0.4,
            clip_settings=draft.ClipSettings(scale_x=0.5, scale_y=0.5),
        )
        self.assertIsNotNone(vseg)
        self.assertEqual(vseg.target_timerange.duration, 1_000_000)
        self.assertEqual(vseg.source_timerange.start, 1_000_000)
        self.assertEqual(vseg.source_timerange.duration, 2_000_000)
        self.assertEqual(vseg.speed.speed, 2.0)
        self.assertEqual(vseg.volume, 0.4)
        self.assertEqual(vseg.clip_settings.scale_x, 0.5)

        pip = p.add_media_safe(
            cover_path,
            start_time="0s",
            duration="3s",
            track_name="PiP",
            clip_settings=draft.ClipSettings(
                scale_x=0.35, scale_y=0.35, transform_x=0.5, transform_y=0.5
            ),
        )
        self.assertIsNotNone(pip)
        self.assertEqual(pip.material_instance.material_type, "photo")
        self.assertEqual(pip.target_timerange.duration, 3_000_000)
        self.assertEqual(pip.clip_settings.scale_x, 0.35)

        aseg = p.add_audio_safe(
            audio_path,
            start_time="0s",
            duration="3s",
            volume=0.25,
            speed=1.5,
        )
        self.assertIsNotNone(aseg)
        self.assertEqual(aseg.volume, 0.25)
        self.assertEqual(aseg.speed.speed, 1.5)
        self.assertEqual(aseg.target_timerange.duration, 2_000_000)

        with self.assertRaises(ValueError):
            p.add_clip(video_path, source_start="0s", duration="1s", speed=0)

    def test_31_video_keyframes_and_scene_effect(self):
        """测试视频关键帧缩放与画面特效写入草稿 JSON"""
        video_path = os.path.join(skill_root, "assets", "video.mp4")
        p = JyProject("TestKeyframesFx", drafts_root=self.test_output, overwrite=True)
        seg = p.add_clip(video_path, source_start="0s", duration="2s", target_start="0s")
        self.assertIsNotNone(seg)
        seg.add_keyframe(draft.KeyframeProperty.uniform_scale, 0, 1.0)
        seg.add_keyframe(draft.KeyframeProperty.uniform_scale, 2_000_000, 1.4)
        eff = p.add_effect_simple("CCD闪光", start_time="0s", duration="2s")
        self.assertIsNotNone(eff)
        p.save()

        info_path = find_draft_content_path(p.draft_dir)
        with open(info_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        self.assertTrue(len(data.get("materials", {}).get("video_effects", [])) >= 1)
        video_tracks = [t for t in data.get("tracks", []) if t.get("type") == "video"]
        self.assertTrue(video_tracks)
        kf_refs = video_tracks[0]["segments"][0].get("common_keyframes", [])
        self.assertTrue(len(kf_refs) >= 1)

    def test_32_auto_exporter_platform_dispatch(self):
        """测试 auto_exporter 按平台正确分派 Linux 与 macOS 分支"""
        import auto_exporter

        with patch("sys.platform", "linux"):
            code, res = auto_exporter.auto_export("Demo", "out.mp4")
            self.assertEqual(code, 2)
            self.assertEqual(res["code"], "unsupported_platform")

        with (
            patch("sys.platform", "darwin"),
            patch.object(
                auto_exporter,
                "_auto_export_macos",
                return_value=(0, {"ok": True, "code": "ok"}),
            ) as mock_mac,
        ):
            code, res = auto_exporter.auto_export("Demo", "out.mp4")
            self.assertEqual(code, 0)
            self.assertTrue(res["ok"])
            mock_mac.assert_called_once_with("Demo", "out.mp4", None, None)

    @classmethod
    def tearDownClass(cls):
        # 清理测试产物
        if os.path.exists(cls.test_output):
            shutil.rmtree(cls.test_output, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
