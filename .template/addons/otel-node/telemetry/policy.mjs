// O que pode sair do app. Lista fechada: atributo novo entra por revisão.
import { createAllowListAttributesProcessor } from "@opentelemetry/sdk-metrics";

export const SPAN_ATTRIBUTES = new Set([
  "http.request.method",
  "http.response.status_code",
  "http.route",
  "url.scheme",
  "network.protocol.version",
  "error.type",
  "db.system.name",
  "db.operation.name",
  "db.namespace",
  "db.collection.name",
  "db.response.status_code",
  "db.query.text",
  "mail.kind",
]);

const METRIC_ATTRIBUTES = [
  "http.request.method",
  "http.response.status_code",
  "http.route",
  "url.scheme",
  "error.type",
  "db.system.name",
  "db.operation.name",
  "db.client.connection.state",
  "route",
  "result",
  "v8js.gc.type",
  "v8js.heap.space.name",
  "nodejs.eventloop.state",
];

export const METRIC_VIEWS = [
  {
    instrumentName: "*",
    attributesProcessors: [
      createAllowListAttributesProcessor(METRIC_ATTRIBUTES),
    ],
  },
];

function keepOnly(attributes, allowed) {
  for (const key of Object.keys(attributes)) {
    if (!allowed.has(key)) delete attributes[key];
  }
}

const EVENT_ATTRIBUTES = new Set(["exception.type"]);

export function scrubSpan(span) {
  keepOnly(span.attributes, SPAN_ATTRIBUTES);
  // o texto da consulta só é seguro no SQL, que vai sem os parâmetros
  if (span.attributes["db.system.name"] !== "postgresql") {
    delete span.attributes["db.query.text"];
  }
  // mensagens de erro podem repetir o que o visitante digitou
  if (span.status) delete span.status.message;
  for (const event of span.events ?? []) {
    if (event.attributes) keepOnly(event.attributes, EVENT_ATTRIBUTES);
  }
}

export const scrubProcessor = {
  onStart() {},
  onEnd: scrubSpan,
  forceFlush: () => Promise.resolve(),
  shutdown: () => Promise.resolve(),
};
