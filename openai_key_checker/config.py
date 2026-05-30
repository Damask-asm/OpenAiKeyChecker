from pathlib import Path
import sys


APP_TITLE = "Учебный валидатор API-ключей"
APP_MIN_SIZE = (1180, 720)

SOURCE_ROOT = Path(__file__).resolve().parent.parent
RESOURCE_ROOT = Path(getattr(sys, "_MEIPASS", SOURCE_ROOT))
APP_DATA_DIR = Path(sys.executable).resolve().parent if getattr(sys, "frozen", False) else SOURCE_ROOT

DB_PATH = APP_DATA_DIR / "openai_keys.sqlite3"
ASSETS_DIR = RESOURCE_ROOT / "assets"
APP_ICON_PATH = ASSETS_DIR / "app.ico"

DEFAULT_API_URL = "http://localhost:8000/v1/models"
DEFAULT_REQUEST_TIMEOUT = 15

DISCLAIMER_TEXT = (
    "Программа предназначена только для образовательных целей. "
    "Автор не несет ответственности за использование программы."
)

AUTHOR_NAME = "Andrew Khramov"
AUTHOR_GITHUB = "https://github.com/Damask-asm"
AUTHOR_SITE = "https://andrewdev.dev/"
