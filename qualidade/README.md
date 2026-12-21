# Qualidade (C-06, C-07, QA-02)

| O quê | Onde | Quando roda |
|---|---|---|
| Contrato da API (Schemathesis contra `contratos/openapi.json`) | `app/tests/test_contrato.py` | CI, job python |
| Acessibilidade (axe, 1280 px e 320 px) | `web/scripts/a11y.mjs` | CI, job compose |
| Carga de uso (Locust) | `qualidade/locustfile.py` | À mão, no host (C-06) |

## Baseline de carga — 20/12/2026

Compose local com o lote real de 18/12/2026 (2 800 emendas da PB, 14 219 pagamentos) em
WSL2. 20 usuários (morador e jornalista), 60 s, contra a API direto:

```
uvx --from locust==2.* locust -f qualidade/locustfile.py --headless \
    -H http://127.0.0.1:8000 -u 20 -r 5 -t 60s --only-summary
```

| Medida | Valor |
|---|---|
| Requisições | 889, 0 erros |
| Vazão | ~15 req/s |
| Tempo p50 / p95 / p99 | 5 / 11 / 18 ms |
| Rota mais lenta (p95) | `/municipios/[codigo]`: 20 ms |

É a referência: rode de novo depois de mudar uma consulta e compare. No Render
gratuito, o primeiro acesso depois de 15 min parado leva ~1 min (o serviço acorda), e esse
tempo não aparece aqui.
