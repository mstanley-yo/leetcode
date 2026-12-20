import tomllib
from dataclasses import dataclass
from pathlib import Path

from leetcode.errors import LeetCodeError

# src/leetcode/settings.py -> repo root (the directory holding pyproject.toml). Editable install only.
REPO_ROOT = Path(__file__).resolve().parents[2]
CONFIG_PATH = REPO_ROOT / "lc.toml"
DEFAULT_PROBLEMS_DIR = "problems"


@dataclass(frozen=True)
class Settings:
    problems_dir: Path

    @classmethod
    def load(cls, config_path: Path = CONFIG_PATH, repo_root: Path = REPO_ROOT) -> "Settings":
        data: dict = {}
        if config_path.is_file():
            try:
                data = tomllib.loads(config_path.read_text(encoding="utf-8"))
            except tomllib.TOMLDecodeError as e:
                raise LeetCodeError(f"{config_path.name}: {e}") from e

        unknown = set(data) - {"problems"}
        if unknown:
            raise LeetCodeError(f"{config_path.name}: unknown table(s): {', '.join(sorted(unknown))}")
        problems = data.get("problems", {})
        unknown = set(problems) - {"dir"}
        if unknown:
            raise LeetCodeError(f"{config_path.name}: unknown key(s) in [problems]: {', '.join(sorted(unknown))}")

        path = Path(problems.get("dir", DEFAULT_PROBLEMS_DIR)).expanduser()
        if not path.is_absolute():
            path = repo_root / path
        return cls(problems_dir=path)
