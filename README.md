# CerasAI Quickstart (Python)

Zero-dependency Python 3.10+ starter kit and OpenAI SDK examples for the [CerasAI Inference API](https://docs.cerasai.com) (`https://api.cerasai.cloud/v1`).

---

## English

### Features
- Standard-library client (`cerasai_quickstart.CerasAIClient`) requiring zero external packages
- OpenAI Chat Completions (`/v1/chat/completions`) sync and SSE streaming
- Anthropic Messages (`/v1/messages`) with `x-api-key`
- Public model catalog query (`GET /v1/models`)
- Automatic retry for `429`, `502`, and `503` honoring `Retry-After` and surfacing `x-request-id`
- Optional official `openai` SDK example (`examples/chat_openai_sdk.py`)

### Quickstart
```bash
export CERASAI_API_KEY="sk-ceras-your-api-key"
python examples/chat_stdlib.py
python examples/messages_stdlib.py
```

### Run Tests
```bash
python -m unittest discover -s tests -v
```

---

## Bahasa Indonesia

Starter kit Python 3.10+ tanpa dependensi eksternal beserta contoh SDK OpenAI untuk [API Inferensi CerasAI](https://docs.cerasai.com/id) (`https://api.cerasai.cloud/v1`).

### Fitur
- Klien pustaka standar (`cerasai_quickstart.CerasAIClient`) tanpa paket tambahan
- Mendukung Chat Completions (`/v1/chat/completions`) sinkron & streaming SSE, serta Anthropic Messages (`/v1/messages`)
- Penemuan katalog model publik (`GET /v1/models`)
- Percobaan ulang otomatis pada `429`, `502`, dan `503` sesuai `Retry-After` dengan pelacakan `x-request-id`

### Mulai Cepat & Pengujian
```bash
export CERASAI_API_KEY="sk-ceras-api-key-anda"
python -m unittest discover -s tests -v
python examples/chat_stdlib.py
```

## License
MIT — see [LICENSE](./LICENSE).
