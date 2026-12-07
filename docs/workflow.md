# Fluxo de trabalho

Um caminho único para toda mudança, para pessoas e agentes.

1. **Spec primeiro.** O comportamento mora em `.specs/`. Mude a spec antes do código.
2. **Ticket primeiro.** Todo trabalho tem uma issue antes de começar, no quadro do projeto. Status: `Todo` ao criar, `In Progress` ao começar, `In Review` ao abrir o PR, `Done` ao fechar.
3. **Branch isolada.** Uma worktree/branch por ticket. Mudanças triviais podem dividir um PR; trabalho maior é um épico, com um commit por sub-issue.
4. **Teste local.** `npm run quality` precisa passar (formato, lint, tipos, testes e build). Peça ao dono para aprovar o que ele consegue ver antes de abrir o PR; se mudar depois da aprovação, peça de novo.
5. **PR.** Cite o ticket (`Closes #n`). O CI precisa estar verde.
6. **Homologação e produção.** Em apps publicados, o merge em homologação é automático depois do CI e da aprovação local; só o merge para produção é do dono. Veja [ambientes](environments.md).
7. **Documente.** Atualize specs, docs e `CHANGELOG.md` no mesmo PR.

Agentes: nunca se coloquem como coautores em commits ou textos de PR. Segredos não entram no repositório, nos tickets nem nos logs. Rode os comandos no ambiente onde a pasta vive (por exemplo, dentro do WSL), não por caminho de rede.
