from dataclasses import dataclass

import requests


RELEASES_API_URL = "https://api.github.com/repos/Damask-asm/OpenAiKeyChecker/releases/latest"
RELEASES_PAGE_URL = "https://github.com/Damask-asm/OpenAiKeyChecker/releases/latest"


@dataclass(frozen=True)
class UpdateInfo:
    available: bool
    current_version: str
    latest_version: str
    release_url: str
    asset_url: str
    message: str


def check_for_updates(current_version: str, timeout: int = 8) -> UpdateInfo:
    if current_version == "dev":
        return UpdateInfo(
            available=False,
            current_version=current_version,
            latest_version=current_version,
            release_url=RELEASES_PAGE_URL,
            asset_url="",
            message="Это dev-сборка. Проверка обновлений доступна в релизной версии.",
        )

    try:
        response = requests.get(RELEASES_API_URL, timeout=timeout)
        response.raise_for_status()
        payload = response.json()
    except requests.RequestException as exc:
        return UpdateInfo(
            available=False,
            current_version=current_version,
            latest_version=current_version,
            release_url=RELEASES_PAGE_URL,
            asset_url="",
            message=f"Не удалось проверить обновления: {exc}",
        )

    tag_name = str(payload.get("tag_name", "")).strip()
    latest_version = tag_name.removeprefix("v")
    release_url = payload.get("html_url") or RELEASES_PAGE_URL
    asset_url = _find_windows_zip(payload.get("assets", []))

    if not latest_version:
        return UpdateInfo(
            available=False,
            current_version=current_version,
            latest_version=current_version,
            release_url=release_url,
            asset_url=asset_url,
            message="GitHub Release не содержит номера версии.",
        )

    available = _version_tuple(latest_version) > _version_tuple(current_version)
    message = (
        f"Доступна новая версия {latest_version}."
        if available
        else f"Установлена актуальная версия {current_version}."
    )
    return UpdateInfo(
        available=available,
        current_version=current_version,
        latest_version=latest_version,
        release_url=release_url,
        asset_url=asset_url,
        message=message,
    )


def _find_windows_zip(assets: list[dict]) -> str:
    for asset in assets:
        name = str(asset.get("name", "")).lower()
        if name.endswith(".zip") and ("windows" in name or "win" in name):
            return asset.get("browser_download_url", "")
    return ""


def _version_tuple(version: str) -> tuple[int, ...]:
    parts = []
    for part in version.split("."):
        digits = "".join(ch for ch in part if ch.isdigit())
        parts.append(int(digits or 0))
    while len(parts) < 3:
        parts.append(0)
    return tuple(parts)
