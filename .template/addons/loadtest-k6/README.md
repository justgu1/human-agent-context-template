# Teste de carga (k6)

Padrão em todo projeto: o k6 roda na pipeline contra a imagem testada e barra a publicação se erros ou latência passarem do limite. Modelos: `seat-reservation` (contrato e concorrência) e `justgui.dev` (páginas e formulário).

## Usar

1. Copie `k6/` para a raiz do projeto e `ci-job.yml` para o workflow de CI (como job `carga`, exigido por quem publica).
2. Em `k6/load.js` troque `ROTAS` pelas rotas reais e acrescente as escritas (POST) do app.
3. Se o app limita requisições por IP, o `lib/api.js` já manda um `cf-connecting-ip` por iteração; troque o cabeçalho se o limite usa outro.
4. Fixe a versão do k6 (`grafana/k6:<versão>`), como no job.

## Perfis

| Perfil | Uso | Resultado |
| --- | --- | --- |
| `ci` (padrão) | pipeline, ~75 s | reprova por limite (erros < 1 %, P95 < 500 ms) |
| `stress` | achar o ponto de quebra, em homologação | só observa; o resumo mostra onde quebrou |

## Regras

- Nunca rode `stress` em produção nem em ambiente compartilhado com outro projeto.
- Limite de capacidade se mede com `stress`, não se supõe: registre o ponto de quebra no README do projeto.
- Cenário que cria dados usa marcas de teste (e-mail `.invalid`, campo armadilha) e limpa depois.
