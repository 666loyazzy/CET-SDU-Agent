"""Shared, process-local generation gate for the three demand-driven pools."""

from __future__ import annotations

import hashlib
import re
import time
from dataclasses import dataclass

from fastapi import HTTPException

from backend.config import settings

COOLDOWN_SECONDS = 60


@dataclass(frozen=True)
class GenerationProblem:
    status_code: int
    detail: str
    retry_after: int = 0


_blocked: GenerationProblem | None = None
_blocked_until = 0.0
_blocked_configuration = ""


def _configuration() -> tuple[bool, str]:
    """Use the primary chat provider, never a judge or speech credential."""
    route = settings.text_model()
    key, base, model = route.api_key, route.base_url, route.model
    value = (key or "").strip()
    usable = bool(value and base and model) and not any(
        marker in value.lower() for marker in ("xxx", "placeholder", "your-api", "your_api")
    )
    fingerprint = hashlib.sha256("\0".join((route.protocol, base, model, value)).encode()).hexdigest()
    return usable, fingerprint


def generation_problem() -> GenerationProblem | None:
    configured, fingerprint = _configuration()
    if not configured:
        return GenerationProblem(503, "未配置可用的主 API 密钥，暂时无法生成题目。")
    if _blocked and fingerprint == _blocked_configuration and time.monotonic() < _blocked_until:
        return GenerationProblem(
            _blocked.status_code, _blocked.detail,
            max(1, int(_blocked_until - time.monotonic()) + 1),
        )
    return None


def generation_enabled() -> bool:
    return generation_problem() is None


def provider_status(exc: BaseException | str) -> int | None:
    """Keep status codes even when an older generator wraps the provider error."""
    current: BaseException | str | None = exc
    seen: set[int] = set()
    while current is not None and id(current) not in seen:
        seen.add(id(current))
        status = getattr(current, "status_code", None)
        if status is None:
            status = getattr(getattr(current, "response", None), "status_code", None)
        if isinstance(status, int):
            return status
        message = str(current).lower()
        match = re.search(r"(?:error code|status(?:_code)?|http(?:/\d(?:\.\d)?)?)[\s:='\"]+(\d{3})\b", message)
        if match:
            return int(match.group(1))
        if "insufficient balance" in message or "insufficient_quota" in message or "余额不足" in message:
            return 402
        if "authentication" in message or "invalid api key" in message or "验证失败" in message:
            return 401
        if "permissiondenied" in message or "permission denied" in message:
            return 403
        current = getattr(current, "__cause__", None) or getattr(current, "__context__", None)
    return None


def record_failure(exc: BaseException | str) -> GenerationProblem:
    """Block further queue work briefly on authentication/billing failures."""
    global _blocked, _blocked_until, _blocked_configuration
    status = provider_status(exc)
    details = {
        401: "AI 服务密钥无效，请检查主 API 配置。",
        402: "AI 服务余额不足，请充值后再试。",
        403: "AI 服务无访问权限，请检查主 API 配置。",
        429: "AI 服务请求较多，请稍后再试。",
    }
    problem = GenerationProblem(
        503 if status in (401, 403, 429) else 402 if status == 402 else 502,
        details.get(status, "题目生成暂时失败，请稍后重试。"),
    )
    if status in (401, 402, 403):
        _blocked = problem
        _blocked_until = time.monotonic() + COOLDOWN_SECONDS
        _blocked_configuration = _configuration()[1]
        problem = GenerationProblem(problem.status_code, problem.detail, COOLDOWN_SECONDS)
    return problem


def http_error(problem: GenerationProblem) -> HTTPException:
    return HTTPException(
        status_code=problem.status_code, detail=problem.detail,
        headers={"Retry-After": str(problem.retry_after)} if problem.retry_after else None,
    )


def require_generation() -> None:
    if problem := generation_problem():
        raise http_error(problem)
