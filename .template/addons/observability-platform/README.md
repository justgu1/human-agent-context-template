# Painéis, SLO, sondas e alertas

Para um cluster com kube-prometheus-stack, Loki, Tempo e OpenTelemetry Collector, aplicado por kustomize/GitOps. O app segue `.template/addons/otel-node` (ou emite os mesmos nomes).

## O que há aqui

| Arquivo | O que é |
|---|---|
| `gerar.py` | fonte única dos 7 painéis e das regras de alerta, por ambiente |
| `rules/slo.yaml` | séries do SLO e versão em uso |
| `blackbox/blackbox.yaml` | sondas internas |
| `alerting/entrega.yaml` | contato e política de notificação |
| `collector-dependencias.yaml` | trecho do Collector que mede banco, cache e e-mail pelos spans |

## Atributos e rotas

- Obrigatórios no recurso: `service.name`, `service.namespace`, `service.version`, `deployment.environment.name`, `customer.id`. O Collector precisa copiá-los para rótulos das métricas, trocando ponto por sublinhado.
- A rota é o padrão (`/produto/[id]`), nunca o caminho com valores.
- `/version` é a rota de verificação e fica fora do SLO. Ajuste em `rules/slo.yaml` o que conta como página.
- Métricas do produto usadas nos painéis: troque `app_contact_submissions_total` pelo acontecimento principal do seu produto.

## Projeto novo

1. Copie esta pasta para o repositório da plataforma.
2. Preencha o bloco `CONFIGURAÇÃO` de `gerar.py` e as sondas em `blackbox/blackbox.yaml`.
3. Rode `python3 gerar.py` e versione `dashboards/` e `alerting/regras-*.yaml`.
4. No kustomize, gere um ConfigMap por ambiente para os painéis (rótulo `grafana_dashboard: "1"`) e um para os arquivos de `alerting/` (rótulo `grafana_alert: "1"`), com o sidecar do Grafana ligado.
5. Defina `ALERT_EMAIL` no Grafana a partir de um segredo.
6. Antes do merge, carregue o provisionamento em um Grafana descartável da mesma versão: um alerta inválido impede o Grafana de subir.
7. Depois do merge, dispare um alerta de teste por uma regra real e confirme o recebimento.
8. Faça uma verificação de fora do servidor (serviço de uptime): se o servidor cair, o Grafana cai junto.

## Projeto existente

1. Confira se as métricas e os rótulos chegam com os nomes acima.
2. Acrescente a sonda do serviço e, se for outro cliente, o `customer.id` dele. Os painéis filtram pelos rótulos, sem painel novo.
3. Revise limites e metas: os daqui são um ponto de partida.

## Cuidados

- Contador de uma cópia recém-subida nasce com o primeiro valor: por isso as somas usam o incremento "ou o próprio valor".
- Tirar uma regra do arquivo não a apaga no Grafana; use `deleteRules`.
- Com pouco tráfego, alertas de proporção exigem um volume mínimo.
