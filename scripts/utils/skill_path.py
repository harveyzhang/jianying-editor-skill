import os
from typing import List, Optional, Tuple

AGENT_SKILL_REL_DIRS = (
    (".agents", "skills", "jianying-editor"),
    (".agent", "skills", "jianying-editor"),
    (".claude", "skills", "jianying-editor"),
    (".codex", "skills", "jianying-editor"),
    (".cursor", "skills", "jianying-editor"),
    (".trae", "skills", "jianying-editor"),
    ("skills", "jianying-editor"),
)

HOME_AGENT_SKILL_REL_DIRS = (
    (".agents", "skills", "jianying-editor"),
    (".claude", "skills", "jianying-editor"),
    (".codex", "skills", "jianying-editor"),
    (".cursor", "skills", "jianying-editor"),
    (".gemini", "antigravity", "skills", "jianying-editor"),
    (".gemini", "config", "skills", "jianying-editor"),
)


def _build_candidates(start_dir: str) -> List[str]:
    """
    Build candidate skill roots across major AI Agents (workspace and home layouts).
    """
    cwd = os.getcwd()
    home = os.path.expanduser("~")
    parents = [start_dir, os.path.join(start_dir, ".."), os.path.join(start_dir, "..", "..")]
    editor_paths = [os.path.join(start_dir, *parts) for parts in AGENT_SKILL_REL_DIRS]
    editor_paths.extend(os.path.join(cwd, *parts) for parts in AGENT_SKILL_REL_DIRS)
    editor_paths.extend(os.path.join(home, *parts) for parts in HOME_AGENT_SKILL_REL_DIRS)
    return parents + editor_paths


def resolve_skill_root(start_dir: str) -> Tuple[Optional[str], List[str]]:
    """
    Resolve skill root by environment variable first, then candidate probing.
    Returns (resolved_root, attempted_paths).
    """
    attempted: List[str] = []

    env_root = os.getenv("JY_SKILL_ROOT", "").strip()
    if env_root:
        env_root = os.path.abspath(env_root)
        attempted.append(env_root)
        if os.path.exists(os.path.join(env_root, "scripts", "jy_wrapper.py")):
            return env_root, attempted

    for p in _build_candidates(start_dir):
        ap = os.path.abspath(p)
        attempted.append(ap)
        if os.path.exists(os.path.join(ap, "scripts", "jy_wrapper.py")):
            return ap, attempted

    return None, attempted


def ensure_skill_scripts_on_path(start_dir: str) -> str:
    """
    Resolve skill root and prepend its scripts path to sys.path.
    Raises ImportError with tried paths when not found.
    """
    import sys

    root, attempted = resolve_skill_root(start_dir)
    if not root:
        msg = "Could not find jianying-editor skill root.\nTried:\n- " + "\n- ".join(attempted)
        raise ImportError(msg)

    scripts_dir = os.path.join(root, "scripts")
    if scripts_dir not in sys.path:
        sys.path.insert(0, scripts_dir)
    return root
