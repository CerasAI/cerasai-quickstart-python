from __future__ import annotations

import json
import math
import os
import pathlib
import urllib.request

MODELS_URL = os.environ.get("CERASAI_MODELS_URL", "https://api.cerasai.cloud/v1/models")
START_MARKER = "<!-- CERASAI_MODELS_START -->"
END_MARKER = "<!-- CERASAI_MODELS_END -->"


def format_usd(value: object) -> str:
    if value is None or isinstance(value, bool) or value == "":
        return "—"
    try:
        num = float(value)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return "—"
    if not math.isfinite(num):
        return "—"
    formatted = f"{num:,.4f}".rstrip("0")
    whole, _, frac = formatted.partition(".")
    if len(frac) < 2:
        frac = frac.ljust(2, "0")
    return f"${whole}.{frac}"


def format_maker(owned_by: object) -> str:
    key = str(owned_by or "").strip().lower()
    if key in {"z.ai", "zai"}:
        return "Z.ai"
    if key == "deepseek":
        return "DeepSeek"
    if key in {"moonshot-ai", "moonshot"}:
        return "Moonshot AI"
    if not key:
        return "CerasAI"
    return " ".join(part.capitalize() for part in key.replace("_", "-").split("-") if part)


def render_models_table(models: list[dict]) -> str:
    lines = [
        "| Model ID | Maker | Input / 1M | Cached Input / 1M | Output / 1M |",
        "| --- | --- | ---: | ---: | ---: |",
    ]
    for model in models:
        pricing = model.get("pricing") or {}
        lines.append(
            f"| `{model['id']}` | {format_maker(model.get('owned_by'))} | "
            f"{format_usd(pricing.get('input_per_1m_usd'))} | "
            f"{format_usd(pricing.get('cached_input_per_1m_usd'))} | "
            f"{format_usd(pricing.get('output_per_1m_usd'))} |"
        )
    lines.append("")
    lines.append(
        "_Auto-synced from [`GET https://api.cerasai.cloud/v1/models`](https://api.cerasai.cloud/v1/models)._"
    )
    return "\n".join(lines)


def main() -> None:
    req = urllib.request.Request(
        MODELS_URL,
        headers={"Accept": "application/json", "User-Agent": "cerasai-readme-sync/1.0"},
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        if resp.status != 200:
            raise RuntimeError(f"Failed to fetch {MODELS_URL}: HTTP {resp.status}")
        payload = json.loads(resp.read().decode("utf-8"))

    models = [
        m for m in (payload.get("data") or [])
        if isinstance(m, dict) and isinstance(m.get("id"), str) and m["id"].strip()
    ]
    if not models:
        raise RuntimeError(f"No active models returned by {MODELS_URL}")

    readme_path = pathlib.Path(__file__).resolve().parent.parent / "README.md"
    current = readme_path.read_text(encoding="utf-8")
    start_idx = current.find(START_MARKER)
    end_idx = current.find(END_MARKER)
    if start_idx == -1 or end_idx == -1 or end_idx <= start_idx:
        raise RuntimeError("README.md is missing CERASAI_MODELS_START / CERASAI_MODELS_END markers.")

    rendered = render_models_table(models)
    updated = (
        current[: start_idx + len(START_MARKER)]
        + "\n"
        + rendered
        + "\n"
        + current[end_idx:]
    )
    if updated != current:
        readme_path.write_text(updated, encoding="utf-8", newline="\n")
        print(f"Updated README.md with {len(models)} active models from {MODELS_URL}.")
    else:
        print(f"README.md is already up to date ({len(models)} active models).")


if __name__ == "__main__":
    main()