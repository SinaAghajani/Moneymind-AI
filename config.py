
import os
import sys
import shutil
from pathlib import Path


APP_NAME = "MoneyMind AI"
APP_VERSION = "1.1.9"

BASE_DIR = Path(__file__).resolve().parent

IS_FROZEN = getattr(sys, "frozen", False)

if IS_FROZEN:
    APP_DATA_ROOT = Path(
        os.environ.get(
            "LOCALAPPDATA",
            Path.home() / "AppData" / "Local"
        )
    ) / APP_NAME

    DATA_DIR = APP_DATA_ROOT / "data"
    BACKUP_DIR = APP_DATA_ROOT / "backups"
    EXPORT_DIR = APP_DATA_ROOT / "exports"

    DATABASE_PATH = DATA_DIR / "moneymind.db"

    BUNDLED_DATABASE_PATH = (
        Path(getattr(sys, "_MEIPASS", BASE_DIR))
        / "seed"
        / "moneymind.db"
    )

    LEGACY_DATABASE_PATH = (
        Path(sys.executable).resolve().parent
        / "data"
        / "moneymind.db"
    )

    if not DATABASE_PATH.exists():
        source_database = None

        if BUNDLED_DATABASE_PATH.is_file():
            source_database = BUNDLED_DATABASE_PATH

        elif LEGACY_DATABASE_PATH.is_file():
            source_database = LEGACY_DATABASE_PATH

        if source_database:
            DATA_DIR.mkdir(parents=True, exist_ok=True)
            shutil.copy2(
                source_database,
                DATABASE_PATH
            )

else:
    DATA_DIR = BASE_DIR / "data"
    BACKUP_DIR = BASE_DIR / "backups"
    EXPORT_DIR = BASE_DIR / "exports"

    DATABASE_PATH = DATA_DIR / "moneymind.db"


ASSETS_DIR = BASE_DIR / "assets"

DATABASE_URL = f"sqlite:///{DATABASE_PATH.as_posix()}"

DEFAULT_CURRENCY = "تومان"
DEFAULT_THEME = "dark"

THEMES = ["dark", "light"]

WINDOW_WIDTH = 1280
WINDOW_HEIGHT = 800
MIN_WINDOW_WIDTH = 1000
MIN_WINDOW_HEIGHT = 650


for directory in [
    DATA_DIR,
    BACKUP_DIR,
    EXPORT_DIR
]:
    directory.mkdir(
        parents=True,
        exist_ok=True
    )
