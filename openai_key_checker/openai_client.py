import requests

from .config import DEFAULT_API_URL, DEFAULT_REQUEST_TIMEOUT
from .models import CheckResult


class OpenAIKeyClient:
    def __init__(self, api_url: str = DEFAULT_API_URL, timeout: int = DEFAULT_REQUEST_TIMEOUT):
        self.api_url = api_url
        self.timeout = timeout

    def check_key(self, key: str) -> CheckResult:
        try:
            response = requests.get(
                self.api_url,
                headers={"Authorization": f"Bearer {key}"},
                timeout=self.timeout,
            )
        except requests.RequestException as exc:
            return CheckResult(
                status="network_error",
                http_code=None,
                models_count=None,
                limit="",
                remaining="",
                reset="",
                error=str(exc)[:500],
            )

        headers = response.headers
        status = "valid" if response.status_code == 200 else "invalid"
        models_count = None
        error = ""

        if response.status_code == 200:
            try:
                models_count = len(response.json().get("data", []))
            except ValueError:
                models_count = None
        else:
            error = self._extract_error(response)

        return CheckResult(
            status=status,
            http_code=response.status_code,
            models_count=models_count,
            limit=headers.get("x-ratelimit-limit-requests", ""),
            remaining=headers.get("x-ratelimit-remaining-requests", ""),
            reset=headers.get("x-ratelimit-reset-requests", ""),
            error=error[:500],
        )

    @staticmethod
    def _extract_error(response: requests.Response) -> str:
        try:
            return response.json().get("error", {}).get("message", "")
        except ValueError:
            return response.text[:200]
