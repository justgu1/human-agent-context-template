import { trace } from "@opentelemetry/api";

type Level = "info" | "warn" | "error";
type Fields = Record<string, string | number | boolean | undefined>;

/** Uma linha JSON por registro, ligada ao trace da requisição. */
export function log(level: Level, message: string, fields: Fields = {}): void {
  const span = trace.getActiveSpan()?.spanContext();
  console[level](
    JSON.stringify({
      time: new Date().toISOString(),
      level,
      message,
      ...fields,
      trace_id: span?.traceId,
      span_id: span?.spanId,
    })
  );
}

type Failure = { name?: string; code?: unknown; cause?: { code?: unknown } };

function codeOf(value: unknown): string | undefined {
  return typeof value === "string" || typeof value === "number"
    ? String(value)
    : undefined;
}

/** Só tipo e código: a mensagem de um erro pode trazer dado pessoal. */
export function errorFields(error: unknown): Fields {
  const failure = (error ?? {}) as Failure;
  return {
    error_type: failure.name ?? typeof error,
    error_code: codeOf(failure.code) ?? codeOf(failure.cause?.code),
  };
}
