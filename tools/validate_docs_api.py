import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS_DIR = os.path.join(ROOT, "scripts")
VENDOR_DIR = os.path.join(SCRIPTS_DIR, "vendor")
if SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, SCRIPTS_DIR)
if VENDOR_DIR not in sys.path:
    sys.path.insert(0, VENDOR_DIR)

from jy_wrapper import JyProject  # noqa: E402

INSTANCE_CALL_RE = re.compile(r"\b(?:project|proj|JyProject)\.([a-zA-Z_][a-zA-Z0-9_]*)\s*\(")
BACKTICK_CALL_RE = re.compile(
    r"`((?:add|import|export|replace|reconnect|from_template|set_subtitle|get_track|audit_timeline)[a-zA-Z0-9_]*)\([^`]*\)`"
)


def _target_files() -> list[str]:
    files = (
        glob.glob(os.path.join(ROOT, "rules", "*.md"))
        + glob.glob(os.path.join(ROOT, "docs", "*.md"))
        + [
            os.path.join(ROOT, "SKILL.md"),
            os.path.join(ROOT, "README.md"),
            os.path.join(ROOT, "usage.md"),
            os.path.join(ROOT, "data", "cloud_text_styles.csv"),
        ]
    )
    return sorted(f for f in files if os.path.exists(f))


def _check_rule_frontmatter(path: str, rel: str, errors: list[str]) -> None:
    with open(path, "r", encoding="utf-8") as f:
        lines = f.read().splitlines()
    if not lines or lines[0].strip() != "---":
        return
    for idx, line in enumerate(lines[1:], start=2):
        if line.strip() == "---":
            break
        if line.startswith("name:") and "`" in line:
            errors.append(f"{rel}:{idx}: stray backtick in frontmatter name field: {line!r}")


def validate() -> tuple[int, list[str]]:
    valid_attrs = set(dir(JyProject))
    errors: list[str] = []

    for path in _target_files():
        rel = os.path.relpath(path, ROOT).replace("\\", "/")
        if rel.startswith("rules/") and rel.endswith(".md"):
            _check_rule_frontmatter(path, rel, errors)

        with open(path, "r", encoding="utf-8") as f:
            for idx, line in enumerate(f, start=1):
                for m in INSTANCE_CALL_RE.finditer(line):
                    method = m.group(1)
                    if method not in valid_attrs:
                        errors.append(
                            f"{rel}:{idx}: missing JyProject attribute '{method}()' in: {line.strip()}"
                        )
                for m in BACKTICK_CALL_RE.finditer(line):
                    method = m.group(1)
                    if method not in valid_attrs:
                        errors.append(
                            f"{rel}:{idx}: missing backticked API '{method}()' in: {line.strip()}"
                        )

    return (1, errors) if errors else (0, [])


def main() -> int:
    code, errors = validate()
    if code != 0:
        print("Docs API validation failed:")
        for err in errors:
            print(f" - {err}")
        return 1
    print("Docs API validation passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
