# Padrão de qualidade

O mesmo nível para todo projeto; as ferramentas mudam por stack.

- **Um comando:** `quality` roda checagem de formato, lint, tipos, testes e build. O CI roda exatamente esse comando.
- **Testes observam o comportamento de fora.** Nada de testar detalhe de implementação.
- **Tipos estritos** e nenhum código sem uso.
- **Formatado desde o `init`:** o projeto nasce formatado, para a primeira checagem passar.
- **Dependências:** lockfile versionado e instalação com lockfile congelado no CI.
- **Apps acrescentam:** testes ponta a ponta, acessibilidade e um smoke depois de cada deploy.
- **Bibliotecas acrescentam:** declarações de tipo no pacote, mapa `exports` e publicação por tag, com proveniência.
