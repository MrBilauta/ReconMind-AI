# Deployment Guide

## Local Docker

```bash
make docker-build
make docker-up
curl http://localhost:8000/api/v1/health
```

The compose stack includes:
- `api` — the HexStrike FastAPI service
- `prometheus` — metrics scraping
- `grafana` — dashboards (admin / `${GRAFANA_ADMIN_PASSWORD}`)
- `nginx` — reverse proxy in front of the API

## Environment variables

See `.env.example`. The most important:

| Variable | Purpose |
|---|---|
| `ENVIRONMENT` | `development` \| `staging` \| `production` |
| `API_PORT` | Port for the FastAPI server (default `8000`) |
| `OPENAI_API_KEY` | OpenAI API key (if using OpenAI) |
| `ANTHROPIC_API_KEY` | Anthropic API key (if using Claude) |
| `ENABLE_TRACING` | Emit OpenTelemetry traces |
| `SECRET_KEY` | Replace in production |

## Production checklist

- [ ] Set `ENVIRONMENT=production`
- [ ] Set a strong `SECRET_KEY`
- [ ] Restrict `CORS_ORIGINS` to your real domains
- [ ] Configure `OTLP_ENDPOINT` and enable tracing
- [ ] Mount persistent volumes for `data/`, `logs/`, `reports/`
- [ ] Run behind TLS-terminating reverse proxy (nginx / cloud LB)
- [ ] Configure backups for `data/` and `reports/`
