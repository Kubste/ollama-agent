from pathlib import Path
from typing import Final

def get_project_root() -> Path:
    start_path = Path.cwd()

    for parent in [start_path] + list(start_path.parents):
        if (parent / ".git").exists(): return parent

PROJECT_ROOT: Final[Path] = get_project_root()
SRC_DIR: Final[Path] = PROJECT_ROOT / "src"
AGENT_DIR: Final[Path] = SRC_DIR / "agent"
APP_DIR: Final[Path] = SRC_DIR / "app"
TOOLS_DIR: Final[Path] = SRC_DIR / "tools"
UTILS_DIR: Final[Path] = SRC_DIR / "utils"
DATA_DIR: Final[Path] = PROJECT_ROOT / "data"
DATA_PATH: Final[Path] = DATA_DIR / "sales.csv"