# Teste de carga (k6)

Padrão em todo projeto: o k6 roda na pipeline contra a homologação (depois de cada deploy dela) e barra a promoção para produção se erros ou latência passarem do limite. Modelos: `seat-reservation` (contrato e concorrência) e `justgui.dev` (páginas e formulário).

## Usar

1. Copie `k6/` para a raiz do projeto e `homolog-verify-job.yml` para o workflow de verificação pós-deploy (`homolog-verify.yml`, disparado pelo push em `homolog`, depois de esperar `/version` igual ao commit).
2. Em `k6/load.js` troque `ROTAS` pelas rotas reais e acrescente as escritas (POST) do app.
3. O k6 bate na **homologação real**, não numa stack efêmera: as instâncias de teste (banco, cache, sandboxes de pagamento e frete) já estão conectadas e o resultado vale para a produção. Fluxo de crítico (ex.: checkout até o pedido confirmado) entra como segundo cenário, com dados de teste que a própria homologação apaga (job de limpeza só lá).
4. Se o app limita requisições por IP, a homologação precisa de limite ampliado (ex.: `RATE_LIMIT_SCALE` só nela); atrás da Cloudflare o k6 não pode enviar `cf-connecting-ip` (403, erro 1000), então todo o tráfego sai de um IP; só envie o cabeçalho em stack local (`SEND_IP=sim`).
5. Fixe a versão do k6 (`grafana/k6:<versão>`).

## Perfis

| Perfil | Uso | Resultado |
| --- | --- | --- |
| `ci` (padrão) | verificação pós-deploy na homologação, ~75 s | reprova por limite (erros < 1 %, P95 < 500 ms) |
| `stress` | achar o ponto de quebra, em homologação | só observa; o resumo mostra onde quebrou |

## Regras

- Nunca rode `stress` em produção nem em ambiente compartilhado com outro projeto.
- Limite de capacidade se mede com `stress`, não se supõe: registre o ponto de quebra no README do projeto.
- Cenário que cria dados usa marcas de teste (e-mail `.invalid`, campo armadilha) e limpa depois.
