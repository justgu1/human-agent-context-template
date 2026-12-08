# Fluxo de trabalho

Um caminho único para toda mudança, para pessoas e agentes.

1. **Spec primeiro.** O comportamento mora em `docs/specs/`, versionado no repositório e sem cópia em issue (as issues apontam para o arquivo). Decisões de arquitetura vão para `docs/adr/`; os termos do domínio, para `GLOSSARY.md`. Mudança trivial não pede spec. Mude a spec antes do código; o dono aprova a spec antes das issues e da implementação.
2. **Ticket primeiro.** Todo trabalho tem uma issue antes de começar, no quadro do projeto. Status: `Todo` ao criar, `In Progress` ao começar, `In Review` ao abrir o PR, `Done` ao fechar.
3. **Branch isolada.** Uma worktree/branch por ticket. Mudanças triviais podem dividir um PR; trabalho maior é um épico, com um commit por sub-issue.
4. **Teste local.** `npm run quality` precisa passar (formato, lint, tipos, testes e build). Peça ao dono para aprovar o que ele consegue ver antes de abrir o PR; se mudar depois da aprovação, peça de novo.
5. **PR.** Cite o ticket (`Closes #n`). O CI precisa estar verde.
6. **Homologação e produção.** Em apps publicados, o merge em homologação é automático depois do CI e da aprovação local; só o merge para produção é do dono. Veja [ambientes](environments.md) e [observabilidade](observability.md).
7. **Documente.** Atualize specs, docs e `CHANGELOG.md` no mesmo PR.
8. **Encerre.** Quando a mudança chegar à `main` (e, em apps, a promoção passar): remova a worktree e a branch local, feche o ticket e marque `Done`. A branch remota fica, pelo histórico. Só remova sem alteração pendente.

## Proteções

- `main` e `homolog` protegidas contra exclusão e force push.
- Se uma mudança de CI ou de deploy quebrar a homologação no primeiro push: reverta primeiro, corrija depois.
- Antes de fazer merge, confira o estado real do PR e do CI, não o que foi dito sobre ele.

Agentes: nunca se coloquem como coautores em commits ou textos de PR. Segredos não entram no repositório, nos tickets nem nos logs. Rode os comandos no ambiente onde a pasta vive (por exemplo, dentro do WSL), não por caminho de rede.
