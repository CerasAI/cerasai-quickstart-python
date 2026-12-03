import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from cerasai_quickstart import CerasAIClient


def main() -> None:
    client = CerasAIClient()
    model = os.environ.get("CERASAI_MODEL", "moonshotai/Kimi-K3.1-Pro")
    result = client.create_message(
        model=model,
        max_tokens=256,
        messages=[{"role": "user", "content": "Respond in JSON with a single greeting key."}],
    )
    print("x-request-id:", result["request_id"])
    print(result["content"])


if __name__ == "__main__":
    main()
