# Entrega: homolog → main

Fluxo validado no `justgui.dev` e no `tyershop`. Documento de ambientes: `docs/environments.md`.

## Como funciona

1. **PR para `homolog`** roda o CI do projeto (qualidade, testes). Merge em `homolog` dispara `build-publish.yml`: constrói **uma vez** e publica as imagens com as tags `homolog` e `sha-<commit completo>`, com `GIT_SHA` dentro da imagem.
2. A **homologação** roda a tag `homolog` (ArgoCD na branch `homolog` + argocd-image-updater por digest, no repositório de infra).
3. `homolog-verify.yml` (push em `homolog`) espera `/version` da homologação igual ao commit, roda os testes contra ela (e2e, **k6**) e grava o status `homolog-verify` no commit.
4. **PR `homolog` → `main`** (merge commit) é a revisão do dono. `promote.yml` acha o commit testado (segundo pai), exige build e `homolog-verify` verdes, **grava o digest** das imagens em `k8s/prod/kustomization.yaml`, espera `/version` de produção, faz o smoke e **reverte sozinho** se falhar.
5. `limpeza-actions.yml` apaga diariamente artefatos e caches antigos do Actions (mantém os dois mais recentes de `main` e `homolog`): o armazenamento do Actions custa.

Produção nunca segue tag móvel: só o digest que passou em homologação.

## Contrato do app

- `GET /version` → `{"commit":"<sha completo>"}`, sem cache, em todo serviço publicado (a imagem recebe `ARG GIT_SHA` e `ENV GIT_SHA`).
- Layout k8s: `k8s/base`, `k8s/homolog` (tag `homolog`), `k8s/prod` (digest). SealedSecrets por ambiente.
- Repositório de infra: Application de homologação com `targetRevision: homolog` e um `ImageUpdater` (tag `homolog`, estratégia digest); Application de produção na `main`, sem updater.

## Segredos e variáveis do repositório

- `LOAD_TEST_TOKEN` (mesmo valor do segredo `<app>-loadtest` no cluster, só na homologação): visitante simulado do k6. Atrás da Cloudflare não se envia `cf-connecting-ip` (403, erro 1000) e o Actions sai de um IP só; o k6 manda `x-load-test` e `x-load-test-visitor` e o app, só se o segredo existir, usa o visitante como chave dos limites de requisição (comparação em tempo constante).
- Homologação atrás do Cloudflare Access: `CF_ACCESS_CLIENT_ID` e `CF_ACCESS_CLIENT_SECRET`.
- Fluxo com sandbox de pagamento: dados de teste com e-mail `.invalid` e job de limpeza **só na homologação** (`LOAD_TEST_CLEANUP`).

## Usar

1. Copie `workflows/*` para `.github/workflows/` e ajuste os trechos marcados com `AJUSTE`.
2. Crie a branch `homolog` e proteja `main` (só recebe merge de `homolog`).
3. Abra no repositório de infra o PR da Application de homologação e do `ImageUpdater`.
4. Fixe em `k8s/prod` o digest que roda hoje antes da primeira promoção (nada muda até lá).
