# Padrão de qualidade

O mesmo nível para todo projeto; as ferramentas mudam por stack.

- **Um comando:** `quality` roda checagem de formato, lint, tipos, testes e build. O CI roda exatamente esse comando.
- **Testes observam o comportamento de fora.** Nada de testar detalhe de implementação.
- **Tipos estritos** e nenhum código sem uso.
- **Limites que barram, no projeto todo:** complexidade ciclomática 10, aninhamento 4, 300 linhas por arquivo, 50 por função, 4 parâmetros e até 2% de duplicação. Vale para o código, não para os testes. Exceção só pontual, com o motivo escrito ao lado.
- **Ao criar um limite, corrija o que já passa dele**; não vale cobrar só o código novo.
- **Antes de refatorar, escreva o teste do comportamento atual.**
- **Formatado desde o `init`:** o projeto nasce formatado, para a primeira checagem passar.
- **Dependências:** lockfile versionado e instalação com lockfile congelado no CI.
- **Apps acrescentam:** testes ponta a ponta, acessibilidade e um smoke depois de cada deploy.
- **Teste de carga é padrão:** todo app roda k6 contra a homologação, depois de cada deploy dela (`homolog-verify`), e o status barra a promoção para produção (erros < 1 %, P95 dentro da meta). O ponto de quebra se mede com o perfil `stress` em homologação, nunca se supõe. Base em `.template/addons/loadtest-k6/`.
- **Bibliotecas acrescentam:** declarações de tipo no pacote, mapa `exports` e publicação por tag, com proveniência.
