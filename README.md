# Campaign AI Backend Service

A standalone Python API service for generating campaign message suggestions for the existing CPaaS template-management experience. It currently supports SMS, WhatsApp, RCS, and Email request types and uses a locally hosted Llama 3 model through Ollama.

> **Project status:** Backend foundation and local LLM provider are implemented. This service is **not production-ready**. CPaaS token verification, tenant authorization, permission checks, rate limiting, audit logging, and production deployment controls are still outstanding. See [Security status and limitations](#security-status-and-limitations).

## Contents
<img width="1920" height="1080" alt="Screenshot from 2026-12-14 15-08-05" src="https://github.com/user-attachments/assets/397953fc-78d7-4136-aae0-f38dbbebd734" />
<img width="1920" height="1080" alt="Screenshot from 2026-12-14 15-08-08" src="https://github.com/user-attachments/assets/c9281368-0fbf-44ab-9a3d-a29a754df7a8" />


- [What the service does](#what-the-service-does)
- [Architecture and request flow](#architecture-and-request-flow)
- [Technology stack](#technology-stack)
- [Requirements](#requirements)
- [Local setup](#local-setup)
- [Configuration](#configuration)
- [Run the service](#run-the-service)
- [API reference](#api-reference)
- [Validation rules](#validation-rules)
- [Tests](#tests)
- [Project structure](#project-structure)
- [Security status and limitations](#security-status-and-limitations)
- [Known limitations and next steps](#known-limitations-and-next-steps)

## What the service does

The API accepts a campaign brief and generation settings, constructs a channel-aware prompt, asks Ollama to generate message variants, validates the model response, and returns the variants to the calling application.

Current capabilities:

- Four channel values: `sms`, `whatsapp`, `rcs`, and `email`.
- Request validation with Pydantic models.
- Configurable number of suggestions (5–10).
- Prompt construction using channel, keyword, language, tone, audience, campaign goal, required placeholders, and additional instructions.
- Local LLM inference through Ollama (default model: `llama3:latest`).
- Structured JSON response parsing.
- Server-side checks for expected variant count, duplicate IDs, body length, character count, required placeholders, and email subject requirements.
- Health-check endpoint and interactive OpenAPI documentation.
- CORS origin allowlist configuration.

The service currently returns generated content for preview and editing. It does not send campaigns and does not write generation records to MySQL.

## Architecture and request flow

```text
Existing React application
        |
        | POST /api/v1/generations
        v
FastAPI route and Pydantic request validation
        |
        v
CPaaS Authorization header dependency
        |
        v
Channel rules + prompt builder
        |
        v
Ollama provider
        |
        | HTTP POST to Ollama /api/chat
        v
Llama 3 running locally through Ollama
        |
        | Structured JSON response
        v
Response parsing + content validation
        |
        v
FastAPI JSON response
        |
        v
React review / edit / insert experience
```

The Ollama provider currently uses Python's standard-library `urllib.request` for the local HTTP request and `asyncio.to_thread()` to run its synchronous request without blocking the async route's event loop.

## Technology stack

| Technology | Role |
| --- | --- |
| CPython 3.14 free-threaded build | Python runtime; the intended environment has the GIL disabled |
| FastAPI | HTTP API framework |
| Granian | ASGI server |
| Pydantic | Request and response schemas and validation |
| pydantic-settings | Environment-based configuration |
| Ollama | Local model runtime and inference API |
| Llama 3 | Campaign text generation model |
| `asyncio` and `urllib` | Async integration and HTTP communication with Ollama |
| `unittest` | Current automated unit tests |

LangChain, LangGraph, MCP, Redis, Celery, a vector database, and an LLM observability platform are **not currently integrated**.

## Requirements

- Linux development environment (commands below use the current project path).
- CPython 3.14 free-threaded build with the GIL disabled.
- [uv](https://docs.astral.sh/uv/) for installing the free-threaded interpreter and managing the virtual environment.
- Ollama installed and running locally.
- The Llama 3 model pulled into Ollama.
- Git (if cloning the repository).

### Verify the Python runtime

This project is intended to run with the free-threaded interpreter, not a regular GIL-enabled Python build.

After creating the environment, verify it:

```bash
.venv/bin/python -c 'import sys; print(sys.version); print("GIL enabled:", sys._is_gil_enabled())'
```

Expected output includes:

```text
GIL enabled: False
```

Do not use the system Python or a regular Conda interpreter to create or run this project's virtual environment.

## Local setup

From the backend project directory:

```bash
cd /home/sagar/campaign-ai-project

# Install the free-threaded CPython 3.14 build.
uv python install 3.14t

# Create the virtual environment with that interpreter.
uv venv --python 3.14t .venv

# Install backend dependencies into the project environment.
uv pip install --python .venv/bin/python -r requirements.txt

# Create local configuration.
cp .env.example .env
```

Start Ollama in a separate terminal if it is not already running:

```bash
ollama serve
```

Pull the configured model if it is not already available:

```bash
ollama pull llama3:latest
```

Check that Ollama responds:

```bash
ollama list
```

The default Ollama endpoint is `http://127.0.0.1:11434`.

## Configuration

Copy `.env.example` to `.env` and adjust values for the local environment.

| Variable | Example/default | Description |
| --- | --- | --- |
| `APP_NAME` | `Campaign AI Service` | Service display name |
| `APP_ENV` | `development` | Environment label |
| `HOST` | `127.0.0.1` | Documented bind host; pass the desired host to Granian when launching |
| `PORT` | `8001` | Documented service port; pass the desired port to Granian when launching |
| `LOG_LEVEL` | `info` | Log-level setting |
| `CORS_ORIGINS` | `http://localhost:3000` | Comma-separated allowed browser origins |
| `OLLAMA_BASE_URL` | `http://127.0.0.1:11434` | Ollama server URL |
| `OLLAMA_MODEL` | `llama3:latest` | Model name available in Ollama |
| `OLLAMA_TIMEOUT_SECONDS` | `120` in the example file | Maximum wait for the Ollama HTTP response |

Keep `.env` out of version control. Do not put CPaaS passwords, access tokens, signing keys, or other secrets in source code or commit them to the repository.

## Run the service

From the project directory:

```bash
.venv/bin/granian --interface asgi --host 127.0.0.1 --port 8001 app.main:app
```

The API will be available at:

- Health check: http://127.0.0.1:8001/health
- Interactive Swagger UI: http://127.0.0.1:8001/docs
- OpenAPI schema: http://127.0.0.1:8001/openapi.json

Check service health:

```bash
curl http://127.0.0.1:8001/health
```

Expected response:

```json
{
  "status": "ok",
  "service": "campaign-ai"
}
```

## API reference

### Generate campaign variants

`POST /api/v1/generations`

The endpoint expects an Authorization header using the Bearer scheme. **The current dependency only checks that the header has Bearer-token syntax; it does not cryptographically verify the token or authorize a tenant. Do not treat this as production authentication.** See [Security status and limitations](#security-status-and-limitations).

Example request body:

```json
{
  "channel": "whatsapp",
  "keyword": "Diwali",
  "count": 5,
  "tone": "warm and festive",
  "language": "English",
  "audience": "existing customers",
  "campaign_goal": "promote the festive offer",
  "required_placeholders": ["{{1}}", "{{2}}"],
  "additional_instructions": "Keep the call to action clear."
}
```

Example local request (use a disposable development value, never paste a real token into documentation):

```bash
curl -X POST http://127.0.0.1:8001/api/v1/generations \
  -H 'Content-Type: application/json' \
  -H 'Authorization: Bearer development-placeholder' \
  -d '{
    "channel": "whatsapp",
    "keyword": "Diwali",
    "count": 5,
    "tone": "warm and festive",
    "language": "English",
    "required_placeholders": ["{{1}}"]
  }'
```

A successful response has this shape:

```json
{
  "request_id": "generated-request-id",
  "channel": "whatsapp",
  "variants": [
    {
      "id": "variant-1",
      "content": "Example campaign message with {{1}}",
      "subject": null,
      "character_count": 43
    }
  ],
  "model": "llama3:latest",
  "message": "Campaign suggestions generated successfully. Review before using."
}
```

The example response is illustrative; actual message content is generated by the model. A request can fail if Ollama is unavailable, times out, returns malformed structured output, or the generated content fails validation.

### Request fields

| Field | Type | Required | Current constraints |
| --- | --- | --- | --- |
| `channel` | string | Yes | `sms`, `whatsapp`, `rcs`, `email` |
| `keyword` | string | Yes | 2–120 characters; cannot be blank |
| `count` | integer | No | Default 5; minimum 5, maximum 10 |
| `tone` | string | No | Maximum 60 characters |
| `language` | string | No | Default English; 2–40 characters |
| `audience` | string | No | Maximum 160 characters |
| `campaign_goal` | string | No | Maximum 160 characters |
| `required_placeholders` | string array | No | Maximum 30 entries; entries cannot be blank |
| `additional_instructions` | string | No | Maximum 1,000 characters |

## Validation rules

The current initial channel limits are:

| Channel | Maximum body length | Subject |
| --- | ---: | --- |
| SMS | 1,024 characters | Not applicable |
| WhatsApp | 1,024 characters | Not applicable |
| RCS | 2,500 characters | Not applicable |
| Email | 10,000 characters | Maximum 150 characters; required |

The server checks:

- The model returned the requested number of variants.
- Variant IDs are unique.
- Message content is not empty.
- Reported character count matches the actual body length.
- The body does not exceed the configured channel limit.
- Every required placeholder appears in each generated body exactly as supplied.
- Email variants include a subject within the configured subject limit.
- Non-email variants do not include a subject.

These are initial service rules. Confirm the exact CPaaS template/editor rules before production. For example, rich RCS cards and WhatsApp interactive components can have additional component-specific constraints that are not represented by the current plain-text body validation.

## Tests

Run the current unit test suite with the project's free-threaded interpreter:

```bash
.venv/bin/python -m unittest discover -s tests -v
```

The current tests cover prompt construction, placeholder validation, email subject validation, character-count checks, variant count checks, Ollama response parsing, invalid provider output, and the current Authorization-header format check.

A passing unit suite does not prove successful live model generation, CPaaS authentication, tenant authorization, frontend integration, or production readiness. Those require separate integration and end-to-end tests.

## Project structure

```text
campaign-ai-project/
├── app/
│   ├── api/
│   │   ├── routes/
│   │   │   ├── generation.py       # Campaign generation endpoint
│   │   │   └── health.py           # Health check
│   │   └── dependencies.py         # Authorization-header dependency
│   ├── core/
│   │   ├── channel_rules.py        # Channel instructions and limits
│   │   └── config.py               # Environment-backed settings
│   ├── schemas/
│   │   └── generation.py           # Pydantic request/response models
│   ├── services/
│   │   ├── content_validation.py   # Generated content validation
│   │   ├── ollama_provider.py      # Local Ollama integration
│   │   └── prompt_builder.py       # Prompt construction
│   └── main.py                     # FastAPI application and CORS
├── docs/
│   └── cpaas-auth-integration.md   # CPaaS auth investigation notes
├── scripts/
│   └── smoke_ollama.py             # Local provider smoke test
├── sql/
│   └── 01_database_inventory.sql   # Read-only DB inventory queries
├── tests/
│   └── test_generation_core.py     # Unit tests
├── .env.example
└── requirements.txt
```

## Security status and limitations

Security is incomplete. The following distinctions are important:

### Implemented

- Pydantic request validation and bounded input fields.
- Channel-specific content limits and generated-output validation.
- Prompt instructions that tell the model not to invent unsupported prices, discounts, dates, URLs, guarantees, or business claims.
- CORS origin allowlist configuration.
- A dependency that requires an Authorization header in Bearer format before the generation route runs.
- Local model execution, avoiding a required paid external LLM API for the current setup.

### Not yet implemented or not verified

- Cryptographic CPaaS token signature verification, issuer/audience/expiry checks, or token introspection.
- Trusted tenant membership validation and server-side campaign-generation permission checks.
- Rate limiting, abuse detection, and distributed concurrency controls.
- Dedicated prompt-injection defenses beyond basic prompt construction; prompt wording alone is not a security boundary.
- Sensitive-data detection/redaction and formal content moderation.
- Audit logging, LLM tracing, and production monitoring.
- Secrets manager integration, TLS termination, hardened deployment, dependency scanning, and security testing.

**Important authorization warning:** `app/api/dependencies.py` currently checks only the Bearer header format. Any non-empty value in that format passes this dependency. It does not establish the caller's identity. The generation route must not be exposed to untrusted users or deployed as a production service until the CPaaS auth owner supplies a trusted verification contract and the backend implements token verification, tenant membership, and permission enforcement. Never trust `X-TENANT-ID` by itself as proof of tenant access.

Do not use real customer data or secrets in development prompts unless the organization's data-handling requirements have been reviewed. Generated campaign content should be reviewed by a user before it is used or sent.

## Known limitations and next steps

1. Obtain the CPaaS token-verification contract (trusted issuer/JWKS or introspection), tenant-membership source, and campaign-generation permission semantics.
2. Implement and test server-side authentication, tenant isolation, and authorization. Fail closed until complete.
3. Run live generation tests for SMS, WhatsApp, RCS, and Email, including slow-model and malformed-output cases.
4. Benchmark local CPU inference and decide whether a background-job queue or different model/runtime is needed.
5. Add rate limiting, bounded concurrency, abuse controls, and safe request-size limits.
6. Add sensitive-data controls, stronger prompt-injection mitigations, content moderation, and human-review policies.
7. Add audit events and LLM observability/evaluation.
8. Decide whether generation history should be persisted and define an approved database schema before implementing database writes.
9. Add integration/end-to-end tests and production deployment, secrets, TLS, and monitoring configuration.

## Operational notes

- The service uses a local Ollama model by default; Ollama must be running and the configured model must be available.
- Local CPU inference can be slow, especially for larger suggestion counts.
- The API currently generates suggestions only. It does not send SMS, WhatsApp, RCS, or Email campaigns.
- The service does not currently persist generation history or modify campaign/database records.
