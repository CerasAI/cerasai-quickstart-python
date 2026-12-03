from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request
from typing import Any, Iterator

DEFAULT_BASE_URL = "https://api.cerasai.cloud/v1"
DEFAULT_USER_AGENT = "cerasai-quickstart-python/1.0"
RETRYABLE_STATUSES = {429, 502, 503}


class CerasAIError(RuntimeError):
    def __init__(
        self,
        message: str,
        *,
        status: int = 0,
        code: str | None = None,
        error_type: str | None = None,
        request_id: str | None = None,
        retry_after: int | None = None,
    ) -> None:
        super().__init__(message)
        self.status = status
        self.code = code
        self.error_type = error_type
        self.request_id = request_id
        self.retry_after = retry_after


class CerasAIClient:
    def __init__(
        self,
        api_key: str | None = None,
        base_url: str | None = None,
        *,
        timeout: float = 60.0,
        max_retries: int = 2,
        base_delay_sec: float = 0.25,
        user_agent: str = DEFAULT_USER_AGENT,
    ) -> None:
        self.api_key = (api_key if api_key is not None else os.environ.get("CERASAI_API_KEY", "")).strip()
        self.base_url = (base_url or os.environ.get("CERASAI_BASE_URL") or DEFAULT_BASE_URL).rstrip("/")
        self.timeout = timeout
        self.max_retries = max(0, max_retries)
        self.base_delay_sec = max(0.0, base_delay_sec)
        self.user_agent = user_agent

    def _open(
        self,
        path: str,
        *,
        method: str = "GET",
        headers: dict[str, str] | None = None,
        body: dict[str, Any] | None = None,
        require_auth: bool = True,
    ) -> tuple[Any, str | None]:
        if require_auth and not self.api_key:
            raise CerasAIError(
                "CERASAI_API_KEY is required for authenticated endpoints.",
                status=401,
                code="missing_api_key",
                error_type="authentication_error",
            )

        url = f"{self.base_url}{path}"
        req_headers = {
            "User-Agent": self.user_agent,
            "Accept": "application/json",
            **dict(headers or {}),
        }
        raw_body: bytes | None = None
        if body is not None:
            raw_body = json.dumps(body).encode("utf-8")
            req_headers["Content-Type"] = "application/json"

        for attempt in range(self.max_retries + 1):
            req = urllib.request.Request(url, data=raw_body, headers=req_headers, method=method)
            try:
                resp = urllib.request.urlopen(req, timeout=self.timeout)
                return resp, resp.headers.get("x-request-id")
            except urllib.error.HTTPError as exc:
                status = exc.code
                request_id = exc.headers.get("x-request-id") if exc.headers else None
                retry_raw = exc.headers.get("Retry-After") if exc.headers else None
                retry_after: int | None = None
                if retry_raw and retry_raw.isdigit():
                    retry_after = int(retry_raw)

                if status in RETRYABLE_STATUSES and attempt < self.max_retries:
                    delay = float(retry_after) if retry_after and retry_after > 0 else self.base_delay_sec * (2**attempt)
                    exc.close()
                    time.sleep(delay)
                    continue

                raw_err = exc.read().decode("utf-8", errors="replace")
                exc.close()
                payload: dict[str, Any] = {}
                try:
                    parsed = json.loads(raw_err)
                    if isinstance(parsed, dict):
                        payload = parsed
                except json.JSONDecodeError:
                    pass

                err_obj = payload.get("error") if isinstance(payload.get("error"), dict) else {}
                raise CerasAIError(
                    str(err_obj.get("message") or f"CerasAI API returned HTTP {status}"),
                    status=status,
                    code=err_obj.get("code"),
                    error_type=err_obj.get("type"),
                    request_id=request_id or payload.get("request_id"),
                    retry_after=retry_after,
                ) from None

        raise CerasAIError("Exhausted retries without a response.")

    def list_models(self) -> dict[str, Any]:
        resp, request_id = self._open("/models", method="GET", require_auth=False)
        with resp:
            data = json.loads(resp.read().decode("utf-8"))
        data["request_id"] = request_id
        return data

    def create_chat_completion(
        self,
        *,
        model: str,
        messages: list[dict[str, Any]],
        **kwargs: Any,
    ) -> dict[str, Any]:
        if not model or not messages:
            raise CerasAIError(
                "Both 'model' and non-empty 'messages' are required.",
                status=400,
                code="invalid_request",
                error_type="invalid_request_error",
            )
        payload = {"model": model, "messages": messages, **kwargs, "stream": False}
        resp, request_id = self._open(
            "/chat/completions",
            method="POST",
            headers={"Authorization": f"Bearer {self.api_key}"},
            body=payload,
        )
        with resp:
            data = json.loads(resp.read().decode("utf-8"))
        data["request_id"] = request_id
        return data

    def stream_chat_completion(
        self,
        *,
        model: str,
        messages: list[dict[str, Any]],
        **kwargs: Any,
    ) -> Iterator[dict[str, Any]]:
        if not model or not messages:
            raise CerasAIError(
                "Both 'model' and non-empty 'messages' are required.",
                status=400,
                code="invalid_request",
                error_type="invalid_request_error",
            )
        stream_options = kwargs.pop("stream_options", {"include_usage": True})
        payload = {
            "model": model,
            "messages": messages,
            **kwargs,
            "stream": True,
            "stream_options": stream_options,
        }
        resp, request_id = self._open(
            "/chat/completions",
            method="POST",
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Accept": "text/event-stream",
            },
            body=payload,
        )
        with resp:
            for raw_line in resp:
                line = raw_line.decode("utf-8", errors="replace").strip()
                if not line.startswith("data:"):
                    continue
                content = line[5:].strip()
                if not content or content == "[DONE]":
                    continue
                chunk = json.loads(content)
                chunk["request_id"] = request_id
                yield chunk

    def create_message(
        self,
        *,
        model: str,
        max_tokens: int,
        messages: list[dict[str, Any]],
        anthropic_version: str = "2023-06-01",
        **kwargs: Any,
    ) -> dict[str, Any]:
        if not model or max_tokens < 1 or not messages:
            raise CerasAIError(
                "'model', positive 'max_tokens', and non-empty 'messages' are required.",
                status=400,
                code="invalid_request",
                error_type="invalid_request_error",
            )
        payload = {
            "model": model,
            "max_tokens": max_tokens,
            "messages": messages,
            **kwargs,
            "stream": False,
        }
        resp, request_id = self._open(
            "/messages",
            method="POST",
            headers={
                "x-api-key": self.api_key,
                "anthropic-version": anthropic_version,
            },
            body=payload,
        )
        with resp:
            data = json.loads(resp.read().decode("utf-8"))
        data["request_id"] = request_id
        return data
