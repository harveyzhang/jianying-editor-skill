import argparse
import ctypes
import os
import shutil
import subprocess
import sys
import time
from typing import Optional

from utils.cli_protocol import emit_result, make_result
from utils.env_setup import setup_env
from utils.errors import UserInputError
from utils.logging_utils import setup_logger

setup_env()
logger = setup_logger("auto_exporter")

import pyJianYingDraft as draft  # noqa: E402

MACOS_APP_PATH = "/Applications/VideoFusion-macOS.app"
MACOS_MAIN_BIN = "/Applications/VideoFusion-macOS.app/Contents/MacOS/VideoFusion-macOS"
MACOS_PROC_NAME = "VideoFusion-macOS"


def _run_osascript(script: str, timeout: int = 15) -> tuple[int, str, str]:
    proc = subprocess.run(
        ["osascript", "-e", script],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        timeout=timeout,
    )
    return proc.returncode, (proc.stdout or "").strip(), (proc.stderr or "").strip()


def _as_escape(value: str) -> str:
    return value.replace("\\", "\\\\").replace('"', '\\"')


def _macos_click(x: float, y: float) -> None:
    class CGPoint(ctypes.Structure):
        _fields_ = [("x", ctypes.c_double), ("y", ctypes.c_double)]

    cg = ctypes.CDLL("/System/Library/Frameworks/CoreGraphics.framework/CoreGraphics")
    cf = ctypes.CDLL("/System/Library/Frameworks/CoreFoundation.framework/CoreFoundation")
    cg.CGPreflightPostEventAccess.restype = ctypes.c_bool
    if not cg.CGPreflightPostEventAccess():
        raise PermissionError("macOS PostEvent/Accessibility permission required")

    cg.CGEventCreateMouseEvent.restype = ctypes.c_void_p
    cg.CGEventCreateMouseEvent.argtypes = [
        ctypes.c_void_p,
        ctypes.c_uint32,
        CGPoint,
        ctypes.c_uint32,
    ]
    cg.CGEventSetIntegerValueField.argtypes = [
        ctypes.c_void_p,
        ctypes.c_uint32,
        ctypes.c_int64,
    ]
    cg.CGEventPost.argtypes = [ctypes.c_uint32, ctypes.c_void_p]
    cf.CFRelease.argtypes = [ctypes.c_void_p]

    pt = CGPoint(float(x), float(y))
    for event_type, set_click_state in ((5, False), (1, True), (2, True)):
        evt = cg.CGEventCreateMouseEvent(None, event_type, pt, 0)
        if not evt:
            raise RuntimeError("Failed to create CoreGraphics mouse event")
        if set_click_state:
            # kCGMouseEventClickState = 1
            cg.CGEventSetIntegerValueField(evt, 1, 1)
        cg.CGEventPost(0, evt)
        cf.CFRelease(evt)
        time.sleep(0.08)


def _macos_parse_bounds(text: str) -> Optional[tuple[float, float, float, float]]:
    parts = [p.strip() for p in text.split(",")]
    if len(parts) != 4:
        return None
    try:
        x, y, w, h = (float(p) for p in parts)
        if w <= 0 or h <= 0:
            return None
        return x, y, w, h
    except ValueError:
        return None


def _macos_window_has_element(title_marker: str) -> bool:
    esc = _as_escape(title_marker)
    script = f"""
tell application "System Events"
  if not (exists process "{MACOS_PROC_NAME}") then return "false"
  tell process "{MACOS_PROC_NAME}"
    if (count of windows) is 0 then return "false"
    set hit to (every button of window 1 whose title is "{esc}" or name is "{esc}")
    return ((count of hit) > 0) as text
  end tell
end tell
"""
    rc, out, _ = _run_osascript(script)
    return rc == 0 and out.lower() == "true"


def _macos_find_draft_card_bounds(draft_name: str) -> Optional[tuple[float, float, float, float]]:
    target = _as_escape(f"HomePageDraftTitle:{draft_name}")
    script = f"""
tell application "System Events"
  tell process "{MACOS_PROC_NAME}"
    set elems to UI elements of window 1
    set n to count of elems
    repeat with i from 1 to n
      set el to item i of elems
      set nm to ""
      set ds to ""
      try
        set nm to (name of el as text)
      end try
      try
        set ds to (description of el as text)
      end try
      if nm is "{target}" or ds is "{target}" then
        if i > 1 then
          set prevEl to item (i - 1) of elems
          set pnm to ""
          set pds to ""
          try
            set pnm to (name of prevEl as text)
          end try
          try
            set pds to (description of prevEl as text)
          end try
          if pnm is "HomePageDraft" or pds is "HomePageDraft" then
            set {{x, y}} to position of prevEl
            set {{w, h}} to size of prevEl
            return (x as text) & "," & (y as text) & "," & (w as text) & "," & (h as text)
          end if
        end if
        set {{x, y}} to position of el
        set {{w, h}} to size of el
        return (x as text) & "," & ((y - 60) as text) & "," & (w as text) & "," & (h as text)
      end if
    end repeat
    return ""
  end tell
end tell
"""
    rc, out, _ = _run_osascript(script, timeout=20)
    if rc != 0 or not out:
        return None
    return _macos_parse_bounds(out)


def _macos_get_export_window_info() -> Optional[tuple[str, str]]:
    script = f"""
tell application "System Events"
  tell process "{MACOS_PROC_NAME}"
    repeat with w in windows
      set wn to ""
      try
        set wn to (name of w as text)
      end try
      if wn starts with "导出-" then
        set pathVal to ""
        repeat with txtItem in (every static text of w)
          try
            set sv to (value of txtItem as text)
            if sv starts with "/" then
              set pathVal to sv
              exit repeat
            end if
          end try
          try
            set sn to (name of txtItem as text)
            if sn starts with "/" then
              set pathVal to sn
              exit repeat
            end if
          end try
        end repeat
        return wn & "|||" & pathVal
      end if
    end repeat
    return ""
  end tell
end tell
"""
    rc, out, _ = _run_osascript(script)
    if rc != 0 or not out or "|||" not in out:
        return None
    win_name, export_path = out.split("|||", 1)
    return win_name.strip(), export_path.strip()


def _macos_get_button_bounds(
    window_name: str, button_title: str
) -> Optional[tuple[float, float, float, float]]:
    w_esc = _as_escape(window_name)
    b_esc = _as_escape(button_title)
    script = f"""
tell application "System Events"
  tell process "{MACOS_PROC_NAME}"
    tell window "{w_esc}"
      set btns to (every button whose title is "{b_esc}" or name is "{b_esc}")
      if (count of btns) is 0 then return ""
      set b to item 1 of btns
      set {{x, y}} to position of b
      set {{w, h}} to size of b
      return (x as text) & "," & (y as text) & "," & (w as text) & "," & (h as text)
    end tell
  end tell
end tell
"""
    rc, out, _ = _run_osascript(script)
    if rc != 0 or not out:
        return None
    return _macos_parse_bounds(out)


def _macos_activate(window_name: Optional[str] = None) -> None:
    rc, _, err = _run_osascript(f'tell application "{MACOS_APP_PATH}" to activate')
    if rc != 0 and err:
        logger.warning("Failed to activate JianYing app: %s", err)

    target_window = f'window "{_as_escape(window_name)}"' if window_name else "window 1"
    raise_script = f"""
tell application "System Events"
  if exists process "{MACOS_PROC_NAME}" then
    tell process "{MACOS_PROC_NAME}"
      set frontmost to true
      try
        perform action "AXRaise" of {target_window}
      end try
    end tell
  end if
end tell
"""
    rc, _, err = _run_osascript(raise_script)
    if rc != 0 and err:
        logger.warning("Failed to raise JianYing window: %s", err)

    deadline = time.time() + 2.0
    while time.time() < deadline:
        rc, out, _ = _run_osascript(
            f'tell application "System Events" to tell process "{MACOS_PROC_NAME}" to get frontmost'
        )
        if rc == 0 and out.lower() == "true":
            return
        time.sleep(0.15)
    logger.warning("JianYing Pro did not become frontmost within 2s.")


def _ensure_jianying_macos_running(wait_s: int = 25) -> None:
    chk = subprocess.run(
        ["pgrep", "-f", f"^{MACOS_MAIN_BIN}"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    if chk.returncode != 0:
        if not os.path.exists(MACOS_APP_PATH):
            raise FileNotFoundError(f"JianYing app not found at {MACOS_APP_PATH}")
        subprocess.run(["open", "-a", MACOS_APP_PATH], check=True)

    deadline = time.time() + wait_s
    while time.time() < deadline:
        rc, out, err = _run_osascript(
            f'tell application "System Events" to tell process "{MACOS_PROC_NAME}" to get count of windows'
        )
        if "not allowed assistive access" in err.lower() or "-1719" in err:
            raise PermissionError(err)
        if rc == 0 and out.isdigit() and int(out) >= 1:
            return
        time.sleep(0.8)
    raise RuntimeError("Timed out waiting for JianYing Pro window on macOS.")


def _deliver_exported_file(source_path: str, output_path: str) -> str:
    abs_src = os.path.abspath(source_path)
    abs_dst = os.path.abspath(output_path)
    out_dir = os.path.dirname(abs_dst)
    if out_dir and not os.path.exists(out_dir):
        os.makedirs(out_dir, exist_ok=True)
    if abs_src == abs_dst:
        return abs_dst

    if (
        abs_dst.lower().endswith(".mp4")
        and abs_src.lower().endswith(".mov")
        and shutil.which("ffmpeg")
    ):
        proc = subprocess.run(
            [
                "ffmpeg",
                "-y",
                "-v",
                "error",
                "-i",
                abs_src,
                "-c",
                "copy",
                "-movflags",
                "+faststart",
                abs_dst,
            ],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        if proc.returncode == 0 and os.path.exists(abs_dst) and os.path.getsize(abs_dst) > 0:
            try:
                os.remove(abs_src)
            except OSError:
                pass
            return abs_dst

    shutil.move(abs_src, abs_dst)
    return abs_dst


def _auto_export_macos(
    draft_name: str,
    output_path: str,
    resolution: str = None,
    framerate: str = None,
    timeout: int = 600,
) -> tuple[int, dict]:
    if resolution or framerate:
        logger.info(
            "macOS auto-export uses draft native export settings (requested res=%s fps=%s ignored).",
            resolution,
            framerate,
        )

    try:
        _ensure_jianying_macos_running()
    except PermissionError:
        return 2, make_result(
            False,
            "accessibility_permission_required",
            "Grant macOS Accessibility permission to Terminal/IDE under System Settings -> Privacy & Security -> Accessibility.",
            {"draft": draft_name, "output": output_path, "platform": "darwin"},
        )
    except Exception as e:
        return 1, make_result(
            False,
            "export_failed",
            str(e),
            {"draft": draft_name, "output": output_path, "platform": "darwin"},
        )

    # Return to homepage if currently in an editor window.
    if _macos_window_has_element("MainWindowTitleBarExportBtn"):
        logger.info("Closing current editor window to return to homepage...")
        _run_osascript(f"""
tell application "System Events"
  tell process "{MACOS_PROC_NAME}"
    set closeBtn to first button of window 1 whose subrole is "AXCloseButton"
    click closeBtn
  end tell
end tell
""")
        deadline = time.time() + 10
        while time.time() < deadline:
            if not _macos_window_has_element("MainWindowTitleBarExportBtn"):
                break
            time.sleep(0.5)

    # Find and open the target draft card on homepage.
    logger.info("Opening draft '%s' in macOS JianYing Pro...", draft_name)
    card_bounds = None
    deadline = time.time() + 20
    while time.time() < deadline:
        card_bounds = _macos_find_draft_card_bounds(draft_name)
        if card_bounds:
            break
        time.sleep(0.8)
    if not card_bounds:
        return 1, make_result(
            False,
            "draft_not_found",
            f"Draft '{draft_name}' was not found on JianYing Pro homepage.",
            {"draft": draft_name, "output": output_path, "platform": "darwin"},
        )

    try:
        _macos_activate()
        time.sleep(0.5)
        cx, cy, cw, ch = card_bounds
        logger.info("Clicking draft card at (%.1f, %.1f)...", cx + cw / 2.0, cy + ch * 0.35)
        _macos_click(cx + cw / 2.0, cy + ch * 0.35)
    except PermissionError:
        return 2, make_result(
            False,
            "accessibility_permission_required",
            "Grant macOS Accessibility permission to Terminal/IDE under System Settings -> Privacy & Security -> Accessibility.",
            {"draft": draft_name, "output": output_path, "platform": "darwin"},
        )

    deadline = time.time() + 25
    editor_ready = False
    while time.time() < deadline:
        if _macos_window_has_element("MainWindowTitleBarExportBtn"):
            editor_ready = True
            break
        time.sleep(0.7)
    if not editor_ready:
        return 1, make_result(
            False,
            "export_failed",
            f"Timed out waiting for editor window to open for draft '{draft_name}'.",
            {"draft": draft_name, "output": output_path, "platform": "darwin"},
        )

    # Allow editor timeline initialization to settle before invoking File -> Export.
    time.sleep(1.5)
    export_info = None
    ok_bounds = None
    for attempt in range(2):
        logger.info(
            "Opening Export dialog via native File -> 导出 menu (attempt %d)...", attempt + 1
        )
        rc, _, err = _run_osascript(
            f'tell application "System Events" to tell process "{MACOS_PROC_NAME}" to click menu item "导出" of menu "文件" of menu bar 1'
        )
        if rc != 0:
            if attempt == 1:
                return 1, make_result(
                    False,
                    "export_failed",
                    f"Failed to invoke File -> 导出 menu: {err}",
                    {"draft": draft_name, "output": output_path, "platform": "darwin"},
                )
            time.sleep(1.5)
            continue

        deadline = time.time() + 10
        while time.time() < deadline:
            export_info = _macos_get_export_window_info()
            if export_info:
                ok_bounds = _macos_get_button_bounds(export_info[0], "ExportOkBtn")
                if ok_bounds:
                    break
            time.sleep(0.5)
        if export_info and ok_bounds:
            break
        time.sleep(1.0)

    if not export_info or not ok_bounds:
        return 1, make_result(
            False,
            "export_failed",
            "Timed out waiting for macOS JianYing Export dialog.",
            {"draft": draft_name, "output": output_path, "platform": "darwin"},
        )

    export_win_name, detected_path = export_info
    default_export_path = detected_path or os.path.expanduser(f"~/Movies/{draft_name}.mov")
    start_ts = time.time()

    try:
        _macos_activate(export_win_name)
        time.sleep(0.2)
        ox, oy, ow, oh = ok_bounds
        logger.info("Triggering export via ExportOkBtn (source=%s)...", default_export_path)
        _macos_click(ox + ow / 2.0, oy + oh / 2.0)
    except PermissionError:
        return 2, make_result(
            False,
            "accessibility_permission_required",
            "Grant macOS Accessibility permission to Terminal/IDE under System Settings -> Privacy & Security -> Accessibility.",
            {"draft": draft_name, "output": output_path, "platform": "darwin"},
        )

    # Wait for automationcloseBtn + stable freshly-written file on disk.
    deadline = time.time() + timeout
    completed = False
    while time.time() < deadline:
        close_bounds = _macos_get_button_bounds(export_win_name, "automationcloseBtn")
        file_ready = False
        if os.path.exists(default_export_path):
            try:
                mtime = os.path.getmtime(default_export_path)
                sz1 = os.path.getsize(default_export_path)
                if mtime >= start_ts - 2 and sz1 > 0:
                    time.sleep(0.5)
                    sz2 = os.path.getsize(default_export_path)
                    file_ready = sz1 == sz2
            except OSError:
                file_ready = False
        if close_bounds and file_ready:
            try:
                _macos_activate(export_win_name)
                time.sleep(0.15)
                bx, by, bw, bh = close_bounds
                _macos_click(bx + bw / 2.0, by + bh / 2.0)
            except PermissionError:
                pass
            completed = True
            break
        time.sleep(0.6)

    if not completed:
        return 1, make_result(
            False,
            "export_timeout",
            f"Timed out after {timeout}s waiting for export to complete.",
            {"draft": draft_name, "output": output_path, "source_export": default_export_path},
        )

    final_output = _deliver_exported_file(default_export_path, output_path)
    logger.info("Export succeeded: %s", final_output)
    return 0, make_result(
        True,
        "ok",
        "",
        {
            "draft": draft_name,
            "output": final_output,
            "source_export": default_export_path,
            "platform": "darwin",
            "resolution": resolution,
            "fps": framerate,
        },
    )


def auto_export(
    draft_name: str, output_path: str, resolution: str = None, framerate: str = None
) -> tuple[int, dict]:
    if sys.platform == "darwin":
        return _auto_export_macos(draft_name, output_path, resolution, framerate)

    if sys.platform != "win32":
        return 2, make_result(
            False,
            "unsupported_platform",
            "Auto export supports Windows UI Automation (<=5.9) and macOS JianYing Pro (experimental).",
            {
                "draft": draft_name,
                "output": output_path,
                "platform": sys.platform,
                "manual_export_required": True,
            },
        )

    missing = [
        name
        for name in ("JianyingController", "ExportResolution", "ExportFramerate")
        if not hasattr(draft, name)
    ]
    if missing:
        return 2, make_result(
            False,
            "automation_unavailable",
            f"pyJianYingDraft automation API unavailable: {', '.join(missing)}",
            {"draft": draft_name, "output": output_path, "manual_export_required": True},
        )

    res_map = {
        "480": draft.ExportResolution.RES_480P,
        "720": draft.ExportResolution.RES_720P,
        "1080": draft.ExportResolution.RES_1080P,
        "2K": draft.ExportResolution.RES_2K,
        "4K": draft.ExportResolution.RES_4K,
        "8K": draft.ExportResolution.RES_8K,
    }
    fr_map = {
        "24": draft.ExportFramerate.FR_24,
        "25": draft.ExportFramerate.FR_25,
        "30": draft.ExportFramerate.FR_30,
        "50": draft.ExportFramerate.FR_50,
        "60": draft.ExportFramerate.FR_60,
    }

    target_res = res_map.get(str(resolution).upper() if resolution else "")
    target_fr = fr_map.get(str(framerate) if framerate else "")

    if resolution and target_res is None:
        raise UserInputError(
            f"Unsupported resolution: {resolution} (allowed: {', '.join(res_map.keys())})"
        )
    if framerate and target_fr is None:
        raise UserInputError(
            f"Unsupported framerate: {framerate} (allowed: {', '.join(fr_map.keys())})"
        )

    try:
        output_dir = os.path.dirname(os.path.abspath(output_path))
        if output_dir and not os.path.exists(output_dir):
            os.makedirs(output_dir, exist_ok=True)

        logger.info("Preparing export: draft=%s", draft_name)
        ctrl = draft.JianyingController()
        ctrl.export_draft(draft_name, output_path, resolution=target_res, framerate=target_fr)
        logger.info("Export succeeded: %s", output_path)
        return 0, make_result(
            True,
            "ok",
            "",
            {
                "draft": draft_name,
                "output": output_path,
                "resolution": resolution,
                "fps": framerate,
            },
        )
    except Exception as e:
        logger.error("Export failed: %s", e)
        logger.error("Hint: restart JianYing and keep it on Home/Edit page before retry.")
        return 1, make_result(
            False,
            "export_failed",
            str(e),
            {"draft": draft_name, "output": output_path},
        )


def main() -> int:
    parser = argparse.ArgumentParser(description="Headless draft exporter")
    parser.add_argument("name", help="Draft name")
    parser.add_argument("output", help="Output mp4 path")
    parser.add_argument("--res", help="Resolution: 480/720/1080/2K/4K/8K")
    parser.add_argument("--fps", help="Framerate: 24/25/30/50/60")
    parser.add_argument("--json", action="store_true", help="Output JSON summary")
    args = parser.parse_args()
    try:
        code, summary = auto_export(args.name, args.output, args.res, args.fps)
    except UserInputError as e:
        logger.error(str(e))
        summary = make_result(
            False, "invalid_input", str(e), {"draft": args.name, "output": args.output}
        )
        code = 2
    emit_result(summary, args.json)
    return code


if __name__ == "__main__":
    raise SystemExit(main())
