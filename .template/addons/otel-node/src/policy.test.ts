// @vitest-environment node
import { afterEach, describe, expect, it, vi } from "vitest";
import { scrubSpan } from "../telemetry/policy.mjs";
import { errorFields, log } from "./log";

const BAIT = "isca@pessoal.example";

function span(system: string) {
  return {
    attributes: {
      "http.route": "/api/exemplo",
      "client.address": BAIT,
      "user_agent.original": BAIT,
      "url.path": `/${BAIT}`,
      "url.query": BAIT,
      "db.system.name": system,
      "db.query.text": "SET chave $1",
    } as Record<string, string>,
    status: { code: 2, message: BAIT },
    events: [
      {
        name: "exception",
        attributes: { "exception.type": "Error", "exception.message": BAIT },
      },
    ],
  };
}

describe("o que sai em um span", () => {
  it("só os atributos permitidos, sem mensagem de erro", () => {
    const sql = span("postgresql");
    scrubSpan(sql);
    expect(JSON.stringify(sql)).not.toContain(BAIT);
    expect(sql.attributes).toEqual({
      "http.route": "/api/exemplo",
      "db.system.name": "postgresql",
      "db.query.text": "SET chave $1",
    });
    expect(sql.events[0]!.attributes).toEqual({ "exception.type": "Error" });
  });

  it("tira o comando fora do SQL, que pode levar chaves", () => {
    const redis = span("redis");
    scrubSpan(redis);
    expect(redis.attributes["db.query.text"]).toBeUndefined();
  });
});

describe("o que sai no log", () => {
  afterEach(() => vi.restoreAllMocks());

  it("registra o erro por tipo e código", () => {
    const written = vi.spyOn(console, "error").mockImplementation(() => {});
    const error = Object.assign(new Error(BAIT), { code: "EAUTH" });
    log("error", "mail falhou", errorFields(error));
    const line = String(written.mock.calls[0]![0]);
    expect(line).not.toContain(BAIT);
    expect(JSON.parse(line)).toMatchObject({
      level: "error",
      message: "mail falhou",
      error_type: "Error",
      error_code: "EAUTH",
    });
  });
});
