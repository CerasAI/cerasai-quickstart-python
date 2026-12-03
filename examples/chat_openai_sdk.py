import os
from openai import OpenAI


def main() -> None:
    client = OpenAI(
        api_key=os.environ["CERASAI_API_KEY"],
        base_url="https://api.cerasai.cloud/v1",
    )
    model = os.environ.get("CERASAI_MODEL", "deepseek-ai/DeepSeek-V4.1-Flash-1017")
    response = client.chat.completions.create(
        model=model,
        messages=[{"role": "user", "content": "Hello from the official OpenAI Python SDK!"}],
        max_tokens=256,
    )
    print(response.choices[0].message.content)


if __name__ == "__main__":
    main()
