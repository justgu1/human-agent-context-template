#!/usr/bin/env bash
# Prova da telemetria contra a imagem: os sinais saem e nenhum valor-isca aparece
# neles nem no log. Ajuste `exercitar` para o que o seu app faz com dado pessoal.
# uso: bash scripts/smoke-telemetry.sh <imagem> [arquivo-de-variaveis]
set -euo pipefail

IMAGE=${1:?informe a imagem}
ENV_FILE=${2:-}
NET=smoke-telemetria
PORT=${SMOKE_PORT:-14321}
APP_PORT=${APP_PORT:-3000}
URL=http://127.0.0.1:$PORT
TOKEN=token-de-teste
tmp=$(mktemp -d)

cleanup() {
  docker rm -f smoke-collector smoke-app >/dev/null 2>&1 || true
  docker network rm "$NET" >/dev/null 2>&1 || true
}
trap 'cleanup; rm -rf "$tmp"' EXIT
cleanup
chmod 755 "$tmp"

fail() {
  echo "FALHOU: $1" >&2
  docker logs smoke-app 2>&1 | tail -30 >&2 || true
  exit 1
}

cat >"$tmp/collector.yaml" <<EOF
extensions:
  bearertokenauth:
    token: $TOKEN
receivers:
  otlp:
    protocols:
      http:
        endpoint: 0.0.0.0:4318
        auth:
          authenticator: bearertokenauth
exporters:
  debug:
    verbosity: detailed
service:
  extensions: [bearertokenauth]
  pipelines:
    traces:
      receivers: [otlp]
      exporters: [debug]
    metrics:
      receivers: [otlp]
      exporters: [debug]
EOF
chmod 644 "$tmp/collector.yaml"

# pedidos com valores-isca em tudo o que o visitante controla
exercitar() {
  curl -s -o /dev/null "$URL/?q=IscaQuery" -H 'user-agent: IscaAgente' \
    -H 'cookie: x=IscaCookie' -H 'x-forwarded-for: 203.0.113.77'
}

docker network create "$NET" >/dev/null
docker run -d --name smoke-collector --network "$NET" -v "$tmp:/etc/smoke:ro" \
  otel/opentelemetry-collector-contrib:0.158.0 --config=/etc/smoke/collector.yaml >/dev/null
docker run -d --name smoke-app --network "$NET" -p "127.0.0.1:$PORT:$APP_PORT" \
  ${ENV_FILE:+--env-file "$ENV_FILE"} \
  -e OTEL_EXPORTER_OTLP_ENDPOINT=http://smoke-collector:4318 \
  -e "OTEL_EXPORTER_OTLP_HEADERS=authorization=Bearer%20$TOKEN" \
  -e OTEL_RESOURCE_ATTRIBUTES=service.name=app,deployment.environment.name=teste \
  -e OTEL_METRIC_EXPORT_INTERVAL=2000 \
  "$IMAGE" >/dev/null
curl -s --retry 40 --retry-delay 1 --retry-all-errors -o /dev/null "$URL/" || fail "o app não subiu"
exercitar
sleep 10

out=$(docker logs smoke-collector 2>&1)
web=$(docker logs smoke-app 2>&1)
grep -qE 'Name +: ' <<<"$out" || fail "nenhum span"
grep -q 'http.server.request.duration' <<<"$out" || fail "sem a métrica HTTP"
leaked=$(grep -oiE 'isca[a-z-]*(@example\.com)?|203\.0\.113\.77' <<<"$out$web" | sort -u || true)
[ -z "$leaked" ] || fail "dado pessoal na telemetria ou no log: $leaked"

# destino fora do ar não derruba o app
docker stop smoke-collector >/dev/null
curl -sf -m 5 -o /dev/null "$URL/" || fail "sem o coletor o app parou de responder"
echo "telemetria ok"
