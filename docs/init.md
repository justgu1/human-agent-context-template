# init

A partir de um fork do template:

```bash
node init.mjs --name meu-projeto --profile lib-ts --description "O que é" --owner meu-usuario [--scope @meu-usuario] [--pm npm]
```

Sem opções, em terminal interativo, ele pergunta. Em script, passe tudo (ou `--answers arquivo.json`).

O que faz: gera os arquivos do perfil (inclusive `docs/specs/` do projeto no lugar do exemplo), formata, instala as dependências, roda `quality`, inicia o git (branch `main`) e se remove. `--no-install` só gera os arquivos; `--keep` mantém `init.mjs` e `.template/`.

Perfis (`.template/profiles/`):

| Perfil | Para |
|---|---|
| `lib-ts` | Biblioteca TypeScript: Vite em modo biblioteca, Vitest (happy-dom), ESLint, Prettier, CI e publicação por tag no npm |

Antes do `init`, quem for fazer um app copia de `.template/addons/` o que precisar (hoje: [observabilidade](observability.md), teste de carga `loadtest-k6` e entrega `delivery-homolog-main`); o `init` apaga a pasta.

Previsto: perfil de aplicação com manifestos Kubernetes, promoção homologação/produção e testes ponta a ponta.

Depois do `init`: preencha `docs/specs/` com o que o projeto é, crie o repositório e o quadro no GitHub, o segredo `NPM_TOKEN` (para publicar) e abra o primeiro ticket.
