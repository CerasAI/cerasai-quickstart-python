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

### Active Models
<!-- CERASAI_MODELS_START -->
| Model ID | Maker | Input / 1M | Cached Input / 1M | Output / 1M |
| --- | --- | ---: | ---: | ---: |
| `zai-org/GLM-5.3-Flash` | Z.ai | $0.15 | $0.03 | $0.50 |
| `deepseek-ai/DeepSeek-V4.1-Flash-1017` | DeepSeek | $0.30 | $0.006 | $1.20 |
| `zai-org/GLM-5.3` | Z.ai | $1.40 | $0.26 | $4.40 |
| `deepseek-ai/DeepSeek-V4.1-Flash-1017-Fast` | DeepSeek | $0.33 | $0.0066 | $1.32 |
| `zai-org/GLM-5.3-Fast` | Z.ai | $1.54 | $0.286 | $4.84 |
| `zai-org/GLM-5.3-Flash-Fast` | Z.ai | $0.165 | $0.033 | $0.55 |
| `moonshotai/Kimi-K3.1-Pro` | Moonshot AI | $6.00 | $0.30 | $30.00 |

_Auto-synced from [`GET https://api.cerasai.cloud/v1/models`](https://api.cerasai.cloud/v1/models)._
<!-- CERASAI_MODELS_END -->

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
