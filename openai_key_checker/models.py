from dataclasses import dataclass


@dataclass(frozen=True)
class KeyRecord:
    id: int
    key_mask: str
    status: str
    http_code: int | None
    models_count: int | None
    rate_limit_requests: str
    rate_remaining_requests: str
    rate_reset_requests: str
    last_checked: str
    error: str


@dataclass(frozen=True)
class CheckResult:
    status: str
    http_code: int | None
    models_count: int | None
    limit: str
    remaining: str
    reset: str
    error: str

