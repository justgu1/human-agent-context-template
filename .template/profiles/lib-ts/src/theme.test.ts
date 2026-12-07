import { describe, expect, it } from "vitest";
import { createTheme } from "./theme";

describe("createTheme", () => {
  it("gera variáveis com o prefixo dentro da camada theme", () => {
    const css = createTheme({
      name: "claro",
      tokens: { surface: "oklch(98% 0 0)" },
    });
    expect(css).toContain("@layer theme");
    expect(css).toContain('[data-theme="claro"]');
    expect(css).toContain("--{{name}}-surface: oklch(98% 0 0);");
  });

  it("aceita outro prefixo", () => {
    const css = createTheme({
      name: "x",
      prefix: "ui",
      tokens: { gap: "1rem" },
    });
    expect(css).toContain("--ui-gap: 1rem;");
  });
});
