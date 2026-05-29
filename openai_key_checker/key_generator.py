import secrets
import string


OLD_KEY_ALPHABET = string.ascii_letters + string.digits
NEW_KEY_ALPHABET = string.ascii_letters + string.digits + "-_"


def generate_old_key() -> str:
    left = "".join(secrets.choice(OLD_KEY_ALPHABET) for _ in range(20))
    right = "".join(secrets.choice(OLD_KEY_ALPHABET) for _ in range(20))
    return f"sk-{left}T3BlbkFJ{right}"


def generate_new_key() -> str:
    body = "".join(secrets.choice(NEW_KEY_ALPHABET) for _ in range(148))
    return f"sk-proj-{body}"


def generate_old_keys(count: int) -> list[str]:
    return [generate_old_key() for _ in range(max(0, count))]


def generate_new_keys(count: int) -> list[str]:
    return [generate_new_key() for _ in range(max(0, count))]

