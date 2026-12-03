import asyncio
from typing import Optional, Tuple


def _resolve_edge_voice(speaker: str) -> str:
    """Resolve an Edge-TTS voice identifier from a Neural voice name or legacy speaker alias."""
    raw = (speaker or "").strip()
    lower = raw.lower()
    if "neural" in lower:
        return raw
    if "female" in lower:
        return "zh-CN-XiaoxiaoNeural"
    if "male" in lower:
        return "zh-CN-YunxiNeural"
    return "zh-CN-XiaoxiaoNeural"


async def _run_edge_tts(text: str, output_file: str, voice: str = "zh-CN-YunxiNeural"):
    try:
        import edge_tts

        actual_path = output_file
        if output_file.endswith(".ogg") and not output_file.endswith(".mp3"):
            actual_path = output_file + ".mp3"

        communicate = edge_tts.Communicate(text, voice)
        await communicate.save(actual_path)
        return True, actual_path
    except Exception as e:
        return False, f"Edge-TTS Error: {str(e)}"


async def generate_voice_with_meta(
    text: str,
    output_path: str,
    speaker: str = "zh_male_huoli",
    *,
    backend: Optional[str] = None,
    allow_fallback: bool = True,
    sami_retries: int = 0,
) -> Tuple[Optional[str], Optional[str]]:
    """
    Generate voiceover audio via Edge-TTS.

    Note: The unofficial SAMI internal backend was removed for compliance reasons.
    Parameters `backend`, `allow_fallback`, and `sami_retries` are retained for compatibility.
    Returns: (audio_path, backend_used)
    """
    _ = sami_retries
    if backend == "sami":
        print(
            "[!] Internal SAMI TTS backend has been removed for compliance reasons.",
            flush=True,
        )
        if not allow_fallback:
            return None, None

    voice = _resolve_edge_voice(speaker)
    ok_edge, res_edge = await _run_edge_tts(text, output_path, voice)
    if ok_edge:
        print(f"[+] Edge-TTS Success ({voice}): {res_edge}", flush=True)
        return res_edge, "edge"
    print(f"[!] Edge-TTS Failed: {res_edge}", flush=True)
    return None, None


async def generate_voice(
    text: str,
    output_path: str,
    speaker: str = "zh_male_huoli",
    *,
    backend: Optional[str] = None,
    allow_fallback: bool = True,
    sami_retries: int = 0,
):
    path, _backend_used = await generate_voice_with_meta(
        text,
        output_path,
        speaker,
        backend=backend,
        allow_fallback=allow_fallback,
        sami_retries=sami_retries,
    )
    return path


if __name__ == "__main__":
    asyncio.run(generate_voice("测试智能配音系统集成成功。", "test.ogg"))
