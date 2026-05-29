from pathlib import Path


APP_TITLE = "Учебный валидатор API-ключей"
APP_MIN_SIZE = (1180, 720)

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "openai_keys.sqlite3"

DEFAULT_API_URL = "http://localhost:8000/v1/models"

DISCLAIMER_TEXT = (
    "Программа предназначена только для образовательных целей. "
    "Автор не несет ответственности за использование программы."
)
