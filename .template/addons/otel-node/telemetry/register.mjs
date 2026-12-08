// Carregado antes do servidor (node --import). Sem destino configurado, a
// telemetria fica desligada e nada é instrumentado.
import { register } from "node:module";

if (process.env.OTEL_EXPORTER_OTLP_ENDPOINT?.trim()) {
  try {
    register("@opentelemetry/instrumentation/hook.mjs", import.meta.url);
    const { startTelemetry } = await import("./sdk.mjs");
    startTelemetry();
  } catch (error) {
    // telemetria com defeito nunca impede o site de subir
    console.log(
      JSON.stringify({
        time: new Date().toISOString(),
        level: "error",
        message: "telemetria desligada",
        error_type: error?.name,
      })
    );
  }
}
