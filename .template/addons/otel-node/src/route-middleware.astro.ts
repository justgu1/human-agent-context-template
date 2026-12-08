import { context, trace } from "@opentelemetry/api";
import { getRPCMetadata, RPCType } from "@opentelemetry/core";
import { defineMiddleware } from "astro:middleware";

/** Nomeia a requisição pelo padrão da rota, nunca pelo caminho com valores. */
export const TelemetryMiddleware = defineMiddleware((request, next) => {
  const route = request.routePattern;
  const http = getRPCMetadata(context.active());
  if (http?.type === RPCType.HTTP) http.route = route;
  trace.getActiveSpan()?.updateName(`${request.request.method} ${route}`);
  return next();
});
