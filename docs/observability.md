# Observabilidade

Padrão para apps publicados. Bibliotecas não têm telemetria.

## Sinais

- **Traces e métricas** por OpenTelemetry (OTLP) até um coletor. Base pronta para Node em `.template/addons/otel-node/` (no fork, copie antes do `init`).
- **Logs** em JSON na saída padrão, com `trace_id` e `span_id`.
- Um fluxo do usuário aparece como um único trace, do pedido ao banco e às chamadas externas.

## Identificação

Todo sinal leva `service.name`, `service.namespace`, `service.version` (o commit), `service.instance.id`, `deployment.environment.name` e `customer.id`. Ambientes nunca se somam em painel ou alerta.

## Dado pessoal

Nome, e-mail, mensagem, IP, user agent, cookies, query string, corpo e parâmetros de consulta nunca vão para a telemetria. A lista do que sai é fechada, e o CI prova com valores-isca contra a imagem.

## Comportamento

- Sem destino configurado, o app funciona igual.
- Destino lento ou fora do ar não atrasa nem derruba requisição.
- Vale com várias cópias: nada é agregado entre cópias dentro do app.

## Pronto quando

- Os testes e a prova da imagem passam.
- Em homologação, o trace do fluxo principal é encontrado e a busca pelas iscas volta vazia.
- Memória e tempo de subida medidos antes e depois, dentro do limite do container.

## Painéis, SLO e alertas

Genéricos e como código em `.template/addons/observability-platform/`, com o passo a passo para projeto novo e existente. Vão para o repositório da plataforma, não para o do app.
