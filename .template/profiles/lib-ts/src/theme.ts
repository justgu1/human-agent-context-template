export type ThemeTokens = Record<string, string>;

export interface ThemeOptions {
  /** nome do tema, aplicado em `data-theme="<name>"` */
  name: string;
  tokens: ThemeTokens;
  /** prefixo das variáveis CSS; padrão `{{name}}` */
  prefix?: string;
}

/** Gera o CSS de um tema: um bloco de variáveis dentro de `@layer theme`. */
export function createTheme({
  name,
  tokens,
  prefix = "{{name}}",
}: ThemeOptions): string {
  const lines = Object.entries(tokens).map(
    ([key, value]) => `    --${prefix}-${key}: ${value};`
  );
  return [
    "@layer theme {",
    `  [data-theme="${name}"] {`,
    ...lines,
    "  }",
    "}",
    "",
  ].join("\n");
}
