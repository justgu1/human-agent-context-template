#!/usr/bin/env python3
"""Gera os painéis e as regras de alerta de cada ambiente a partir de uma fonte só.

Rode `python3 gerar.py` depois de mudar este arquivo e versione o
resultado em `dashboards/` e `alerting/regras-*.yaml`.
"""

import json
from pathlib import Path

AQUI = Path(__file__).parent

# ------------------------------------------------------------- CONFIGURAÇÃO
# Ajuste ao seu cluster. O primeiro ambiente é o que pode acionar alerta de página.
AMBIENTES = ("prod", "homolog")
NAMESPACES = {"prod": "app-prod", "homolog": "app-homolog"}
PODS_APP = "app.*"            # pods das aplicações instrumentadas
SERVICO = "app"               # service.name, para o alerta feito a partir de log
GRAFANA = "https://grafana.example.com"

PROM = {"type": "prometheus", "uid": "prometheus"}
LOKI = {"type": "loki", "uid": "loki"}
TEMPO = {"type": "tempo", "uid": "tempo"}


# ---------------------------------------------------------------- consultas

def filtro(env, extra=""):
    base = (
        f'deployment_environment_name="{env}", customer_id=~"$cliente", '
        'service_namespace=~"$projeto", service_name=~"$servico"'
    )
    return f"{base}, {extra}" if extra else base


def http(env, extra=""):
    return filtro(env, 'http_route!="/version"' + (f", {extra}" if extra else ""))


def delta(serie, janela):
    """Quanto um contador andou, contando a série que acabou de nascer."""
    return f"(({serie} - {serie} offset {janela}) or {serie})"


def novos(serie):
    """O que um contador andou em cada intervalo do gráfico. `rate` e `increase`
    dão zero para a primeira ocorrência, justo a que mais importa em site pequeno."""
    return f"clamp_min({delta(serie, '$__interval')}, 0)"


def pedidos(env, por, extra=""):
    return f"sum by ({por}) ({novos(f'http_server_request_duration_seconds_count{{{http(env, extra)}}}')})"


def volume(env, por):
    return f"{pedidos(env, por)} / ($__interval_ms / 1000)"


def com_rota(expr):
    """Pedido sem rota (arquivo estático) ganha nome na legenda."""
    return f'label_replace({expr}, "http_route", "sem rota", "http_route", "")'


def taxa_erro(env, por):
    total = pedidos(env, por)
    erros = pedidos(env, por, CINCO_XX)
    # zero só quando houve pedido; sem pedido, "sem dados"
    return f"({erros} or {total} * 0) / ({total} > 0)"


CINCO_XX = 'http_response_status_code=~"5.."'


def histograma(q, serie, por):
    return f"histogram_quantile({q}, sum by (le, {por}) ({novos(serie)}))"


def quantil(env, q, por="service_name"):
    return histograma(q, f"http_server_request_duration_seconds_bucket{{{http(env)}}}", por)


def slo(env, janela, nome):
    sel = f'deployment_environment_name="{env}"'
    return f"sum by (service_name) (sum_over_time({nome}{{{sel}}}[{janela}]))"


def disponibilidade(env, janela="30d"):
    total, erros = slo(env, janela, "slo:requisicoes:inc1m"), slo(env, janela, "slo:erros:inc1m")
    return f"1 - ({erros} or {total} * 0) / ({total} > 0)"


def rapidas(env, janela="30d"):
    total, boas = slo(env, janela, "slo:paginas:inc1m"), slo(env, janela, "slo:paginas_rapidas:inc1m")
    return f"({boas} or {total} * 0) / ({total} > 0)"


def orcamento(sli, meta):
    return f"1 - (1 - ({sli})) / {round(1 - meta, 4)}"


# ------------------------------------------------------------------ painéis

def alvo(expr, legenda="", fonte=PROM, **extra):
    base = {"datasource": fonte, "refId": "A", "expr": expr, "legendFormat": legenda or "__auto"}
    base.update(extra)
    return base


def painel(tipo, titulo, alvos, w=12, h=8, unidade=None, fonte=PROM, descricao="", **extra):
    for i, item in enumerate(alvos):
        item["refId"] = chr(ord("A") + i)
    padrao = {"noValue": "sem dados"}
    if unidade:
        padrao["unit"] = unidade
    p = {
        "type": tipo,
        "title": titulo,
        "description": descricao,
        "datasource": fonte,
        "targets": alvos,
        "gridPos": {"w": w, "h": h},
        "fieldConfig": {"defaults": padrao, "overrides": []},
        "options": {},
    }
    p.update(extra)
    return p


def linha(titulo, expr, unidade=None, legenda="", **kw):
    return painel("timeseries", titulo, [alvo(expr, legenda)], unidade=unidade, **kw)


def por_intervalo(p, barras=False):
    """Um ponto a cada 5 min ou mais, sempre visível: o tráfego é esparso."""
    p["interval"] = "5m"
    custom = {"showPoints": "always"}
    if barras:
        custom.update({"drawStyle": "bars", "fillOpacity": 60, "axisSoftMax": 1})
        p["fieldConfig"]["defaults"]["decimals"] = 0
    p["fieldConfig"]["defaults"].update({"custom": custom, "min": 0})
    return p


def cores(base, *degraus):
    """Cor por faixa: `base` vale abaixo do primeiro degrau; cada degrau é (valor, cor)."""
    passos = [{"color": base, "value": None}] + [{"color": cor, "value": valor} for valor, cor in degraus]
    return {"color": {"mode": "thresholds"}, "thresholds": {"mode": "absolute", "steps": passos}}


# sem faixa definida, o número não pode sair verde por padrão
SEM_JULGAMENTO = {"color": {"mode": "fixed", "fixedColor": "text"}}
NO_AR = {**cores("red", (1, "green")), "mappings": [{"type": "value", "options": {
    "0": {"text": "FORA", "color": "red"}, "1": {"text": "no ar", "color": "green"}}}]}
ORCAMENTO = {**cores("red", (0, "orange"), (0.25, "green")), "mappings": [{"type": "range", "options": {
    "from": -1e12, "to": -0.000001, "result": {"text": "meta perdida", "color": "red"}}}]}
DISPONIVEL = cores("red", (0.995, "green"))
RAPIDAS = cores("red", (0.95, "green"))
SINAL = cores("green", (600, "red"))


def vazio(texto, p):
    """O que mostrar quando a consulta não devolve nada."""
    p["fieldConfig"]["defaults"]["noValue"] = texto
    return p


def numero(titulo, expr, unidade=None, legenda="{{service_name}}", w=6, h=6, estilo=SEM_JULGAMENTO, **kw):
    p = painel("stat", titulo, [alvo(expr, legenda, instant=True, range=False)], w=w, h=h, unidade=unidade, **kw)
    p["fieldConfig"]["defaults"].update(estilo)
    p["options"] = {"reduceOptions": {"calcs": ["lastNotNull"]}, "textMode": "value_and_name"}
    return p


def tabela(titulo, expr, w=12, h=8, unidade=None, **kw):
    p = painel("table", titulo, [alvo(expr, instant=True, range=False, format="table")], w=w, h=h, unidade=unidade, **kw)
    p["transformations"] = [{"id": "organize", "options": {"excludeByName": {"Time": True}}}]
    return p


def variavel(nome, rotulo, env):
    consulta = f'label_values(http_server_request_duration_seconds_count{{deployment_environment_name="{env}"}}, {rotulo})'
    return {
        "name": nome, "type": "query", "datasource": PROM, "query": {"query": consulta, "refId": nome},
        "definition": consulta, "refresh": 2, "includeAll": True, "multi": True, "allValue": ".*",
        "current": {"text": "All", "value": "$__all"},
    }


def anotacao_deploy(env):
    serie = f'http_server_request_duration_seconds_count{{deployment_environment_name="{env}"}}'
    por = "group by (service_name, service_version)"
    return {
        "name": "deploys", "datasource": PROM, "enable": True, "iconColor": "blue",
        "expr": f"{por} ({serie}) unless {por} ({serie} offset 10m)",
        "titleFormat": "deploy", "textFormat": "{{service_name}} {{service_version}}", "step": "60s",
    }


def dashboard(env, chave, titulo, paineis, filtros=True):
    x = y = altura = 0
    for i, p in enumerate(paineis, 1):
        w, h = p["gridPos"]["w"], p["gridPos"]["h"]
        if x + w > 24:
            x, y, altura = 0, y + altura, 0
        p["id"] = i
        p["gridPos"] = {"x": x, "y": y, "w": w, "h": h}
        x, altura = x + w, max(altura, h)
    variaveis = []
    if filtros:
        variaveis = [
            variavel("cliente", "customer_id", env),
            variavel("projeto", "service_namespace", env),
            variavel("servico", "service_name", env),
        ]
    return {
        "uid": f"obs-{chave}-{env}",
        "title": f"{titulo}_{env}",
        "tags": ["observabilidade", env],
        "timezone": "browser",
        "schemaVersion": 41,
        "editable": False,
        "refresh": "1m",
        "time": {"from": "now-24h", "to": "now"},
        "templating": {"list": variaveis},
        "annotations": {"list": [anotacao_deploy(env)]},
        "links": [{"type": "dashboards", "tags": ["observabilidade", env], "asDropdown": True, "title": f"Painéis {env}"}],
        "panels": paineis,
    }


def empresa(env):
    ns = NAMESPACES[env]
    alertas = painel("alertlist", "Alertas ativos", [], w=12, h=10)
    alertas["options"] = {
        "alertInstanceLabelFilter": f'{{deployment_environment_name="{env}"}}',
        "stateFilter": {"firing": True, "pending": True},
        "viewMode": "list",
    }
    replicas = tabela(
        "Réplicas indisponíveis por app (0 é o normal)",
        f'sort_desc(max by (deployment) (kube_deployment_status_replicas_unavailable{{namespace="{ns}"}}))', h=10)
    replicas["fieldConfig"]["overrides"] = [{
        "matcher": {"id": "byName", "options": "Value"},
        "properties": [
            {"id": "displayName", "value": "indisponíveis"},
            {"id": "custom.cellOptions", "value": {"type": "color-background"}},
            {"id": "color", "value": {"mode": "thresholds"}},
            {"id": "thresholds", "value": cores("green", (1, "red"))["thresholds"]},
        ],
    }]
    return dashboard(env, "empresa", "1 Empresa", [
        alertas,
        replicas,
        numero("Sonda: no ar", f'probe_success{{deployment_environment_name="{env}"}}', w=8, legenda="{{instance}}", estilo=NO_AR),
        numero("Orçamento de erro: disponibilidade (30 d)", orcamento(disponibilidade(env), 0.995), "percentunit", w=8, estilo=ORCAMENTO,
               descricao="Quanto resta do orçamento. Abaixo de zero, a meta de 99,5% foi perdida."),
        numero("Orçamento de erro: latência (30 d)", orcamento(rapidas(env), 0.95), "percentunit", w=8, estilo=ORCAMENTO,
               descricao="Quanto resta do orçamento de 5% de páginas acima de 1 s."),
    ], filtros=False)


def cliente(env):
    por = "customer_id, service_namespace, service_name"
    return dashboard(env, "cliente", "2 Cliente e projeto", [
        numero("Disponibilidade (30 d)", disponibilidade(env), "percentunit", w=12, estilo=DISPONIVEL),
        numero("Páginas em até 1 s (30 d)", rapidas(env), "percentunit", w=12, estilo=RAPIDAS),
        por_intervalo(linha("Volume (pedidos/s)", volume(env, por), "reqps", "{{customer_id}}/{{service_name}}")),
        ate_cem(por_intervalo(linha("Erros 5xx", taxa_erro(env, por), "percentunit", "{{customer_id}}/{{service_name}}"))),
        por_intervalo(linha("Latência p95", quantil(env, 0.95), "s", "{{service_name}}", w=24)),
    ])


def servico(env):
    ns = NAMESPACES[env]
    logs = f'{{namespace="{ns}", service_name=~"$servico"}} |= "ratelimit bloqueado" | json'
    quantis = painel("timeseries", "Latência", [
        alvo(quantil(env, q), f"{{{{service_name}}}} p{int(q * 100)}") for q in (0.5, 0.95, 0.99)
    ], unidade="s")
    # o envio em segundo plano não é um pedido de visitante: só entra se falhar
    traces = painel("table", "Pedidos mais lentos (> 1 s) ou com erro", [{
        "datasource": TEMPO, "queryType": "traceql", "tableType": "traces", "limit": 20,
        "query": f'{{resource.deployment.environment.name="{env}" && resource.service.name=~"$servico" && (status=error || (kind=server && duration>1s))}}',
    }], w=24, h=9, fonte=TEMPO, descricao="Do mais demorado para o mais rápido. Clique no identificador para ver os passos.")
    traces["transformations"] = [{"id": "sortBy", "options": {"sort": [{"field": "Duration", "desc": True}]}}]
    por_rota = por_intervalo(linha("Latência p95 por rota", com_rota(quantil(env, 0.95, "http_route")), "s", "{{http_route}}"))
    entrega = f"app_contact_delivery_duration_seconds_bucket{{{filtro(env)}}}"
    visitantes = painel("stat", "Visitantes diferentes bloqueados no período", [
        alvo(f'count(sum by (visitor) (count_over_time({logs} [$__range])))', "visitantes", fonte=LOKI, queryType="instant")
    ], w=8, h=8, fonte=LOKI, descricao="Para distinguir uma pessoa insistente de muitas.")
    visitantes["fieldConfig"]["defaults"].update(SEM_JULGAMENTO)
    vazio("nenhum bloqueio", visitantes)
    por_visitante = painel("table", "Bloqueios registrados por visitante e rota", [
        alvo(f'sum by (visitor, route) (count_over_time({logs} [$__range]))', fonte=LOKI, queryType="instant")
    ], w=16, h=8, fonte=LOKI, descricao="Uma linha de log por janela bloqueada; o identificador é o começo de um hash.")
    vazio("nenhum bloqueio", por_visitante)
    return dashboard(env, "servico", "3 Serviço", [
        por_intervalo(quantis),
        por_rota,
        traces,
        por_intervalo(linha("Pedidos/s por rota", com_rota(volume(env, "http_route")), "reqps", "{{http_route}}")),
        ate_cem(por_intervalo(linha("Erros 5xx", taxa_erro(env, "service_name"), "percentunit", "{{service_name}}"))),
        vazio("nenhum contato no período", por_intervalo(linha(
            "Contatos por resultado",
            f"sum by (result) ({novos(f'app_contact_submissions_total{{{filtro(env)}}}')}) > 0",
            legenda="{{result}}", descricao="sent: e-mail entregue; retry: falhou e será reenviado; failed: desistiu; discarded: robô."),
            barras=True)),
        vazio("nenhum e-mail enviado no período", por_intervalo(linha(
            "Tempo até o e-mail sair (p95)", histograma(0.95, entrega, "service_name"), "s", "{{service_name}}",
            descricao="Do recebimento do contato à entrega ao servidor de e-mail."))),
        vazio("a fila ainda não reportou", por_intervalo(linha("Contatos esperando envio",
                            f"max by (service_name) (app_contact_pending{{{filtro(env)}}})",
                            legenda="{{service_name}}", descricao="Zero é o normal."))),
        vazio("a fila ainda não reportou", por_intervalo(linha("Espera do contato mais antigo na fila",
                            f"max by (service_name) (app_contact_pending_age_seconds{{{filtro(env)}}})",
                            "s", "{{service_name}}", descricao="Acima de 10 min há alerta."))),
        vazio("nenhuma recusa", por_intervalo(linha(
            "Recusas pelo limite, por rota",
            f"sum by (route) ({novos(f'app_ratelimit_blocked_total{{{filtro(env)}}}')}) > 0",
            legenda="{{route}}"), barras=True)),
        linha("Event loop p99", f"max by (service_name) (nodejs_eventloop_delay_p99_seconds{{{filtro(env)}}})", "s", "{{service_name}}"),
        visitantes,
        por_visitante,
    ])


def infraestrutura(env):
    ns = NAMESPACES[env]
    pods = f'namespace="{ns}", container!="", pod=~"{PODS_APP}"' if env == "prod" else f'namespace="{ns}", container!=""'
    uso = f"max by (pod, container) (container_memory_working_set_bytes{{{pods}}})"
    limite = f'max by (pod, container) (kube_pod_container_resource_limits{{namespace="{ns}", resource="memory"}})'
    no = "Do servidor, que é um só: igual nos dois ambientes."
    return dashboard(env, "infra", "4 Infraestrutura", [
        linha("CPU do servidor (uso)", '1 - avg(rate(node_cpu_seconds_total{mode="idle"}[$__rate_interval]))', "percentunit", "cpu", w=8, descricao=no),
        linha("Memória do servidor (uso)", "1 - node_memory_MemAvailable_bytes / node_memory_MemTotal_bytes", "percentunit", "memória", w=8, descricao=no),
        linha("Disco do servidor (uso)", '1 - node_filesystem_avail_bytes{mountpoint="/"} / node_filesystem_size_bytes{mountpoint="/"}', "percentunit", "disco", w=8, descricao=no),
        linha("Saturação: load por CPU", 'node_load5 / on (instance) count by (instance) (node_cpu_seconds_total{mode="idle"})', None, "load5/cpu", w=8, descricao=no),
        linha("Rede do servidor (recebido)", 'sum(rate(node_network_receive_bytes_total{device!~"lo|veth.*|cni.*|flannel.*"}[$__rate_interval]))', "Bps", "entrada", w=8, descricao=no),
        linha("Rede do servidor (enviado)", 'sum(rate(node_network_transmit_bytes_total{device!~"lo|veth.*|cni.*|flannel.*"}[$__rate_interval]))', "Bps", "saída", w=8, descricao=no),
        linha("CPU dos pods", f"sum by (pod) (rate(container_cpu_usage_seconds_total{{{pods}}}[$__rate_interval]))", "short", "{{pod}}"),
        linha("CPU contida pelo limite",
              f"sum by (pod) (rate(container_cpu_cfs_throttled_periods_total{{{pods}}}[$__rate_interval])) / sum by (pod) (rate(container_cpu_cfs_periods_total{{{pods}}}[$__rate_interval]))",
              "percentunit", "{{pod}}"),
        linha("Memória em relação ao limite", f"{uso} / on (pod, container) {limite}", "percentunit", "{{pod}}"),
        vazio("nenhum reinício", linha(
            "Reinícios na última hora",
            f'sum by (pod) (increase(kube_pod_container_status_restarts_total{{namespace="{ns}"}}[1h])) > 0',
            legenda="{{pod}}", descricao="Vazio quando nada reiniciou.")),
    ], filtros=False)


def dependencias(env):
    sel = filtro(env)

    def p95(extra):
        return histograma(0.95, f"dependencias_duration_seconds_bucket{{{sel}, {extra}}}", "span_name")

    def falhas(extra):
        # zero quando houve chamada e nenhuma falhou; "sem chamadas" quando nada foi chamado
        chamadas = f"dependencias_calls_total{{{sel}, {extra}}}"
        com_erro = f'dependencias_calls_total{{{sel}, {extra}, status_code="STATUS_CODE_ERROR"}}'
        todas = f"sum by (span_name) ({novos(chamadas)})"
        erros = f"sum by (span_name) ({novos(com_erro)})"
        return f"{erros} or {todas} * 0"

    blocos = []
    for nome, extra in (("Banco", 'db_system_name="postgresql"'), ("Redis", 'db_system_name="redis"'), ("SMTP", 'span_name="smtp.send"')):
        blocos.append(por_intervalo(linha(f"{nome}: duração p95", p95(extra), "s", "{{span_name}}")))
        blocos.append(vazio("sem chamadas no período", por_intervalo(linha(
            f"{nome}: falhas", falhas(extra), legenda="{{span_name}}", descricao="Zero é o normal."), barras=True)))
    blocos.append(linha("Conexões do pool do banco",
                        f"sum by (service_name, db_client_connection_state) (db_client_connection_count{{{sel}}})",
                        legenda="{{service_name}} {{db_client_connection_state}}"))
    blocos.append(linha("Pedidos esperando conexão",
                        f"sum by (service_name) (db_client_connection_pending_requests{{{sel}}})", legenda="{{service_name}}"))
    return dashboard(env, "dependencias", "5 Dependências", blocos)


def ate_cem(p):
    p["fieldConfig"]["defaults"].update({"max": 1})
    return p


def painel_slo(env):
    erro = f"1 - ({disponibilidade(env, '1h')})"
    return dashboard(env, "slo", "6 SLO e orçamento de erro", [
        numero("Disponibilidade (30 d, meta 99,5%)", disponibilidade(env), "percentunit", w=12, estilo=DISPONIVEL),
        numero("Páginas em até 1 s (30 d, meta 95%)", rapidas(env), "percentunit", w=12, estilo=RAPIDAS),
        numero("Orçamento restante: disponibilidade", orcamento(disponibilidade(env), 0.995), "percentunit", w=12, estilo=ORCAMENTO),
        numero("Orçamento restante: latência", orcamento(rapidas(env), 0.95), "percentunit", w=12, estilo=ORCAMENTO),
        ate_cem(linha("Disponibilidade por hora", disponibilidade(env, "1h"), "percentunit", "{{service_name}}")),
        ate_cem(linha("Páginas rápidas por hora", rapidas(env, "1h"), "percentunit", "{{service_name}}")),
        linha("Velocidade de consumo do orçamento (1 h)", f"({erro}) / 0.005", None, "{{service_name}}", w=24,
              descricao="1 consome o orçamento exatamente em 30 dias. Metas provisórias; revisar com 30 dias de histórico."),
    ], filtros=False)


def telemetria(env):
    sel = f'deployment_environment_name="{env}"'
    idade = f"time() - max by (service_name) (max_over_time(timestamp(v8js_memory_heap_used_bytes{{{sel}}})[7d:1m]))"
    return dashboard(env, "telemetria", "7 A própria telemetria", [
        numero("Tempo desde o último sinal, por serviço", idade, "s", w=24, estilo=SINAL),
        linha("Spans aceitos e recusados (/s)", "sum(rate(otelcol_receiver_accepted_spans[$__rate_interval]))", legenda="aceitos"),
        linha("Pontos de métrica aceitos (/s)", "sum(rate(otelcol_receiver_accepted_metric_points[$__rate_interval]))", legenda="aceitos"),
        linha("Recusados na entrada",
              "sum(increase(otelcol_receiver_refused_spans[$__rate_interval])) + sum(increase(otelcol_receiver_refused_metric_points[$__rate_interval]))",
              legenda="recusados"),
        linha("Fila de envio do Collector", "sum by (exporter) (otelcol_exporter_queue_size)", legenda="{{exporter}}"),
        linha("Logs descartados pelo Loki", "sum by (reason) (increase(loki_discarded_samples_total[$__rate_interval]))", legenda="{{reason}}"),
        linha("Spans recebidos pelo Tempo (/s)", "sum(rate(tempo_distributor_spans_received_total[$__rate_interval]))", legenda="spans"),
        linha("Séries ativas no Prometheus", "prometheus_tsdb_head_series", legenda="séries"),
        linha("Memória da telemetria em relação ao limite",
              'max by (pod) (container_memory_working_set_bytes{namespace="telemetry", container!=""}) / on (pod) max by (pod) (kube_pod_container_resource_limits{namespace="telemetry", resource="memory"})',
              "percentunit", "{{pod}}"),
    ], filtros=False)


PAINEIS = (empresa, cliente, servico, infraestrutura, dependencias, painel_slo, telemetria)


# ------------------------------------------------------------------ alertas

def com_versao(expr):
    """Acrescenta a última versão conhecida do serviço, sem perder o alerta se não houver."""
    por = "(service_name, deployment_environment_name)"
    return f"(({expr}) * on {por} group_left(service_version) app:versao:info) or on {por} ({expr})"


def regra(env, chave, titulo, expr, op, limite, *, por="5m", severidade="aviso", painel_ref, impacto, passo,
          limite_texto, formato="{{ printf \"%.3g\" $values.A.Value }}", fonte="prometheus", janela=600):
    uid_painel, id_painel = painel_ref
    if env != "prod":
        severidade = "aviso"
    modelo = {"refId": "A", "expr": expr, "instant": True}
    if fonte != "prometheus":
        fonte, modelo["queryType"] = LOKI["uid"], "instant"
    anotacoes = {
        "summary": f"{titulo} ({{{{ $labels.service_name }}}}, {env})",
        "impacto": impacto,
        "valor": f"{formato} (limite: {limite_texto})",
        "primeiro_passo": passo,
        "versao": "{{ $labels.service_version }}",
        "grafico": f"{GRAFANA}/d/{uid_painel}-{env}?viewPanel={id_painel}",
        "__dashboardUid__": f"{uid_painel}-{env}",
        "__panelId__": str(id_painel),
    }
    return {
        "uid": f"{chave}-{env}"[:40],
        "title": f"{titulo} ({env})",
        "condition": "C",
        "for": por,
        "noDataState": "OK",
        "execErrState": "Error",
        "labels": {"severity": severidade, "deployment_environment_name": env},
        # o Grafana não expande variável de ambiente aqui: "$" vai como está
        "annotations": anotacoes,
        "data": [
            {"refId": "A", "datasourceUid": fonte, "relativeTimeRange": {"from": janela, "to": 0}, "model": modelo},
            {"refId": "C", "datasourceUid": "__expr__", "relativeTimeRange": {"from": janela, "to": 0},
             "model": {"refId": "C", "type": "threshold", "expression": "A",
                       "conditions": [{"evaluator": {"type": op, "params": [limite]}}]}},
        ],
    }


def regras(env, ids):
    sel = f'deployment_environment_name="{env}"'
    chaves = "(service_name, deployment_environment_name)"
    total = f"sum by {chaves} (sum_over_time(slo:requisicoes:inc1m{{{sel}}}[10m]))"
    erros = f"sum by {chaves} (sum_over_time(slo:erros:inc1m{{{sel}}}[10m]))"
    paginas = f"sum by {chaves} (sum_over_time(slo:paginas:inc1m{{{sel}}}[15m]))"
    boas = f"sum by {chaves} (sum_over_time(slo:paginas_rapidas:inc1m{{{sel}}}[15m]))"

    def consumo(janela):
        t = f"sum by {chaves} (sum_over_time(slo:requisicoes:inc1m{{{sel}}}[{janela}]))"
        e = f"sum by {chaves} (sum_over_time(slo:erros:inc1m{{{sel}}}[{janela}]))"
        return f"((({e}) or ({t}) * 0) / ({t} > 0)) / 0.005"

    contato = f'app_contact_submissions_total{{{sel}, result=~"failed|retry"}}'
    formulario = f'{sel}, http_route="/api/contact", http_request_method="POST"'
    envios = f"http_server_request_duration_seconds_count{{{formulario}}}"
    envios_rapidos = f'http_server_request_duration_seconds_bucket{{{formulario}, le="5"}}'
    bloqueios = f"app_ratelimit_blocked_total{{{sel}}}"
    sinal = f"v8js_memory_heap_used_bytes{{{sel}}}"
    ns = NAMESPACES[env]

    return [
        regra(env, "servico-fora", "Serviço fora do ar", com_versao(f"max by {chaves} (probe_success{{{sel}}})"),
              "lt", 1, por="3m", severidade="pagina", painel_ref=("obs-empresa", ids["sonda"]),
              impacto="Visitantes não conseguem abrir o site.", limite_texto="sonda respondendo",
              passo="Abrir o endereço; ver os pods e o último deploy; se começou num deploy, reverter."),
        regra(env, "taxa-erro", "Muitos erros 5xx",
              com_versao(f"((({erros}) or ({total}) * 0) / ({total})) and ({total} >= 20)"),
              "gt", 0.05, por="5m", severidade="pagina", painel_ref=("obs-servico", ids["erros"]),
              impacto="Parte dos pedidos está falhando.", limite_texto="0.05 em 10 min, com ao menos 20 pedidos",
              passo="Abrir os traces com erro no painel de serviço e ver o passo que falhou."),
        regra(env, "latencia", "Páginas lentas",
              com_versao(f"((({boas}) or ({paginas}) * 0) / ({paginas})) and ({paginas} >= 20)"),
              "lt", 0.95, por="10m", severidade="pagina", painel_ref=("obs-servico", ids["latencia"]),
              impacto="Visitantes estão esperando mais de 1 s.", limite_texto="0.95 das páginas em até 1 s",
              passo="Abrir os traces lentos e ver CPU contida e dependências."),
        regra(env, "contato-falhando", "Formulário de contato falhando",
              com_versao(f"sum by {chaves} {delta(contato, '15m')}"),
              "gt", 0, por="0s", severidade="pagina", painel_ref=("obs-servico", ids["contatos"]),
              impacto="Mensagens de visitantes não estão sendo entregues.", limite_texto="nenhuma falha em 15 min",
              passo="Ver o trace do envio com erro (contact.deliver); a mensagem fica gravada e é reenviada."),
        regra(env, "contato-parado", "Contato esperando envio há muito tempo",
              com_versao(f"max by {chaves} (app_contact_pending_age_seconds{{{sel}}})"),
              "gt", 600, por="5m", severidade="pagina", painel_ref=("obs-servico", ids["fila"]),
              impacto="Há mensagem de visitante guardada que ainda não chegou por e-mail.", limite_texto="10 minutos",
              formato="{{ humanizeDuration $values.A.Value }}",
              passo="Ver os logs de envio do app e o servidor de e-mail."),
        regra(env, "contato-lento", "Formulário de contato lento",
              com_versao(f"sum by {chaves} {delta(envios, '15m')} - sum by {chaves} {delta(envios_rapidos, '15m')}"),
              "gt", 0, por="0s", painel_ref=("obs-servico", ids["latencia_rota"]),
              impacto="Um visitante esperou mais de 5 s para enviar o formulário.", limite_texto="nenhum envio acima de 5 s em 15 min",
              passo="Abrir os pedidos mais lentos no painel de serviço e ver onde o tempo foi gasto."),
        regra(env, "consumo-orcamento", "Orçamento de erro sendo consumido rápido",
              com_versao(f"({consumo('1h')} > 14.4) and ({consumo('6h')} > 6) and (sum by {chaves} (sum_over_time(slo:requisicoes:inc1m{{{sel}}}[1h])) >= 50)"),
              "gt", 0, por="5m", painel_ref=("obs-slo", ids["consumo"]),
              impacto="No ritmo atual a meta de 99,5% de 30 dias é perdida.", limite_texto="14,4 em 1 h e 6 em 6 h",
              passo="Tratar como erro alto: ver traces com erro e o último deploy."),
        regra(env, "bloqueios-volume", "Muitas recusas pelo limite de requisições",
              com_versao(f"sum by {chaves} {delta(bloqueios, '15m')}"),
              "gt", 30, por="0s", painel_ref=("obs-servico", ids["bloqueios"]),
              impacto="Pode ser abuso ou limite apertado demais para visitantes reais.", limite_texto="30 em 15 min",
              passo="Ver no painel quantos visitantes diferentes e quais rotas."),
        regra(env, "bloqueios-visitantes", "Muitos visitantes diferentes bloqueados",
              f'label_replace(count(sum by (visitor) (count_over_time({{namespace="{ns}", service_name=~"{PODS_APP}"}} |= "ratelimit bloqueado" | json [15m]))), "service_name", "{SERVICO}", "", "")',
              "gt", 5, por="0s", fonte="loki", painel_ref=("obs-servico", ids["visitantes"]), janela=900,
              impacto="O limite pode estar atingindo visitantes reais.", limite_texto="5 em 15 min",
              passo="Conferir as rotas bloqueadas e rever o limite."),
        regra(env, "telemetria-ausente", "Serviço parou de enviar telemetria",
              f"group by {chaves} (present_over_time({sinal}[7d])) unless group by {chaves} (present_over_time({sinal}[10m]))",
              "gt", 0, por="5m", painel_ref=("obs-telemetria", ids["ultimo_sinal"]),
              impacto="Painéis e alertas deste serviço estão cegos.", limite_texto="sinal nos últimos 10 min",
              passo="Ver se o app está no ar e os logs do Collector."),
        regra(env, "memoria-limite", "Memória do app perto do limite",
              f'label_replace(max by (pod) (container_memory_working_set_bytes{{namespace="{ns}", pod=~"{PODS_APP}", container!=""}}) / on (pod) max by (pod) (kube_pod_container_resource_limits{{namespace="{ns}", resource="memory"}}), "service_name", "$1", "pod", "(.*)")',
              "gt", 0.9, por="15m", painel_ref=("obs-infra", ids["memoria"]),
              impacto="O pod pode ser encerrado por falta de memória.", limite_texto="0.9 do limite",
              passo="Ver o crescimento no painel e o último deploy."),
    ]


def regras_servidor(ids):
    """O servidor é um só: estas valem uma vez, não por ambiente."""
    return [
        regra("prod", "disco", "Disco do servidor enchendo",
              'label_replace(1 - node_filesystem_avail_bytes{mountpoint="/"} / node_filesystem_size_bytes{mountpoint="/"}, "service_name", "servidor", "", "")',
              "gt", 0.85, por="15m", painel_ref=("obs-infra", ids["disco"]),
              impacto="Sem disco, bancos e telemetria param.", limite_texto="0.85 de uso",
              passo="Ver o que cresceu (imagens, volumes, telemetria)."),
        regra("prod", "memoria-telemetria", "Memória da telemetria perto do limite",
              'label_replace(max by (pod) (container_memory_working_set_bytes{namespace="telemetry", container!=""}) / on (pod) max by (pod) (kube_pod_container_resource_limits{namespace="telemetry", resource="memory"}), "service_name", "$1", "pod", "(.*)")',
              "gt", 0.9, por="15m", painel_ref=("obs-telemetria", ids["memoria_telemetria"]),
              impacto="Painéis ou alertas podem parar.", limite_texto="0.9 do limite",
              passo="Ver qual componente cresceu e rever o limite."),
        regra("prod", "certificado", "Certificado perto de expirar",
              'min by (service_name, instance) (probe_ssl_earliest_cert_expiry) - time()',
              "lt", 1209600, por="1h", painel_ref=("obs-empresa", ids["sonda"]),
              impacto="Em até 14 dias o site passa a dar erro de segurança.", limite_texto="14 dias",
              formato='{{ humanizeDuration $values.A.Value }}',
              passo="Ver a renovação do certificado na borda e no Traefik."),
    ]


# ------------------------------------------------------------------- saída

def id_de(dash, titulo):
    return next(p["id"] for p in dash["panels"] if p["title"] == titulo)


def main():
    for env in AMBIENTES:
        destino = AQUI / "dashboards" / env
        destino.mkdir(parents=True, exist_ok=True)
        feitos = {}
        for fabrica in PAINEIS:
            dash = fabrica(env)
            chave = dash["uid"].split("-")[1]
            feitos[chave] = dash
            (destino / f"{chave}_{env}.json").write_text(
                json.dumps(dash, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

        ids = {
            "sonda": id_de(feitos["empresa"], "Sonda: no ar"),
            "erros": id_de(feitos["servico"], "Erros 5xx"),
            "latencia": id_de(feitos["servico"], "Latência"),
            "contatos": id_de(feitos["servico"], "Contatos por resultado"),
            "fila": id_de(feitos["servico"], "Espera do contato mais antigo na fila"),
            "latencia_rota": id_de(feitos["servico"], "Latência p95 por rota"),
            "bloqueios": id_de(feitos["servico"], "Recusas pelo limite, por rota"),
            "visitantes": id_de(feitos["servico"], "Visitantes diferentes bloqueados no período"),
            "consumo": id_de(feitos["slo"], "Velocidade de consumo do orçamento (1 h)"),
            "ultimo_sinal": id_de(feitos["telemetria"], "Tempo desde o último sinal, por serviço"),
            "memoria": id_de(feitos["infra"], "Memória em relação ao limite"),
            "disco": id_de(feitos["infra"], "Disco do servidor (uso)"),
            "memoria_telemetria": id_de(feitos["telemetria"], "Memória da telemetria em relação ao limite"),
        }
        grupos = [{"orgId": 1, "name": f"sintomas-{env}", "folder": f"Alertas_{env}", "interval": "1m",
                   "rules": regras(env, ids)}]
        if env == "prod":
            grupos.append({"orgId": 1, "name": "servidor", "folder": "Alertas_prod", "interval": "1m",
                           "rules": regras_servidor(ids)})
        cabecalho = "# Gerado por gerar.py. Não edite à mão.\n"
        # JSON é YAML válido e evita um gerador de YAML
        (AQUI / "alerting" / f"regras-{env}.yaml").write_text(
            cabecalho + json.dumps({"apiVersion": 1, "groups": grupos}, ensure_ascii=False, indent=1) + "\n",
            encoding="utf-8")


if __name__ == "__main__":
    main()
