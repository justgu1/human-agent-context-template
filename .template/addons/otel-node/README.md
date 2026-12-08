# OpenTelemetry para app Node

Base levada do projeto piloto. Vale para servidor Node 22.15+ em ESM. O guia geral está em `docs/observability.md`.

## Usar

1. Copie `telemetry/` para a raiz do app, `src/*.ts` para o código do servidor e `scripts/` para os scripts.
2. Instale as dependências de `dependencies.json` (as versões andam juntas: atualize todas de uma vez).
3. Suba o app com `node --import ./telemetry/register.mjs <entrada>` e copie `telemetry/` para a imagem.
4. Defina no ambiente:
   - `OTEL_EXPORTER_OTLP_ENDPOINT` (vazio: tudo desligado) e `OTEL_EXPORTER_OTLP_HEADERS`, este vindo de segredo;
   - `OTEL_RESOURCE_ATTRIBUTES=service.name=...,service.namespace=...,deployment.environment.name=...,customer.id=...`;
   - `GIT_SHA` na imagem, que vira `service.version`.
5. Nomeie a requisição pelo padrão da rota, nunca pelo caminho (exemplo em Astro: `src/route-middleware.astro.ts`).
6. Adapte `exercitar`, em `scripts/smoke-telemetry.sh`, aos formulários do app e rode no CI contra a imagem.

## Regras

- `telemetry/policy.mjs` é uma lista fechada: atributo novo entra por revisão, nunca com dado pessoal.
- Log é uma linha JSON por evento (`log()`); erro entra só por tipo e código (`errorFields`).
- Contexto de trace vindo de fora é ignorado em app público.
- Chamada externa tem tempo limite, para a falha aparecer rápido no trace e no alerta.
- Instrumente em `sdk.mjs` os clientes que o app usa e remova os que não usa.
