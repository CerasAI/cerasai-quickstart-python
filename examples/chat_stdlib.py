import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from cerasai_quickstart import CerasAIClient


def main() -> None:
    client = CerasAIClient()
    model = os.environ.get("CERASAI_MODEL", "deepseek-ai/DeepSeek-V4.1-Flash-1017")
    result = client.create_chat_completion(
        model=model,
        messages=[{"role": "user", "content": "Explain prefix prompt caching in two concise sentences."}],
        max_tokens=256,
    )
    print("x-request-id:", result["request_id"])
    message = result["choices"][0]["message"]
    if message.get("reasoning_content"):
        print("\n[Reasoning]\n" + message["reasoning_content"])
    print("\n[Answer]\n" + str(message.get("content", "")))
    print("\n[Usage]", result.get("usage"))


if __name__ == "__main__":
    main()
