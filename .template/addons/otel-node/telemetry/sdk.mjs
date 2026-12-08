import { hostname } from "node:os";
import { OTLPMetricExporter } from "@opentelemetry/exporter-metrics-otlp-proto";
import { OTLPTraceExporter } from "@opentelemetry/exporter-trace-otlp-proto";
import { HttpInstrumentation } from "@opentelemetry/instrumentation-http";
import { PgInstrumentation } from "@opentelemetry/instrumentation-pg";
import { RedisInstrumentation } from "@opentelemetry/instrumentation-redis";
import { RuntimeNodeInstrumentation } from "@opentelemetry/instrumentation-runtime-node";
import {
  defaultResource,
  envDetector,
  resourceFromAttributes,
} from "@opentelemetry/resources";
import { PeriodicExportingMetricReader } from "@opentelemetry/sdk-metrics";
import { NodeSDK } from "@opentelemetry/sdk-node";
import { BatchSpanProcessor } from "@opentelemetry/sdk-trace";
import { METRIC_VIEWS, scrubProcessor } from "./policy.mjs";

// destino lento ou fora do ar nunca segura o app: a fila enche e descarta
const EXPORT_TIMEOUT_MS = 5000;
const SHUTDOWN_TIMEOUT_MS = 3000;

function createSdk() {
  const exporter = { timeoutMillis: EXPORT_TIMEOUT_MS };
  const interval = Number(process.env.OTEL_METRIC_EXPORT_INTERVAL) || 30_000;
  return new NodeSDK({
    // serviço, namespace, ambiente e cliente vêm de OTEL_RESOURCE_ATTRIBUTES
    resource: defaultResource().merge(
      resourceFromAttributes({
        "service.version": process.env.GIT_SHA || "dev",
        "service.instance.id": hostname(),
      })
    ),
    resourceDetectors: [envDetector],
    spanProcessors: [
      scrubProcessor,
      new BatchSpanProcessor({ exporter: new OTLPTraceExporter(exporter) }),
    ],
    metricReaders: [
      new PeriodicExportingMetricReader({
        exporter: new OTLPMetricExporter(exporter),
        exportIntervalMillis: interval,
        // a biblioteca recusa tempo limite maior que o intervalo
        exportTimeoutMillis: Math.min(EXPORT_TIMEOUT_MS, interval),
      }),
    ],
    logRecordProcessors: [],
    views: METRIC_VIEWS,
    // o site é público: contexto de trace vindo de fora é ignorado
    textMapPropagator: null,
    instrumentations: [
      new HttpInstrumentation(),
      new PgInstrumentation({ requireParentSpan: true }),
      new RedisInstrumentation({ requireParentSpan: true }),
      new RuntimeNodeInstrumentation(),
    ],
  });
}

export function startTelemetry() {
  const sdk = createSdk();
  sdk.start();

  // envia o que está pendente antes de sair, sem prender o desligamento
  const stop = async () => {
    const deadline = new Promise((resolve) =>
      setTimeout(resolve, SHUTDOWN_TIMEOUT_MS)
    );
    await Promise.race([sdk.shutdown().catch(() => undefined), deadline]);
    process.exit(0);
  };
  process.once("SIGTERM", stop);
  process.once("SIGINT", stop);
}
