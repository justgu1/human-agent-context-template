# Ambientes (apps publicados)

Vale para o perfil de aplicação; bibliotecas não têm ambientes.

- **Uma imagem para todos os ambientes.** O que depende do ambiente (nome do ambiente, endereço público, ids de terceiros) é lido na subida, nunca gravado no build. Uma rota (`/version`) devolve o commit de que a imagem veio.
- **Manifestos:** uma `base` com o que é igual e um overlay por ambiente só com o que muda. O overlay de produção renderiza o mesmo de antes de qualquer reorganização.
- **Homologação** segue a branch `homolog`: o merge publica a imagem, a homologação a roda e os testes ponta a ponta rodam contra ela.
- **Produção roda a imagem fixada por digest no repositório.** A promoção é o merge de `homolog` em `main` (merge commit): um workflow pega o commit testado, exige CI e e2e verdes nele, grava o digest no overlay de produção, confere `/version` e o smoke, e se reverte sozinho se falharem.
- **Homologação é fechada:** proteção de acesso na frente, banco de teste e caixa de e-mail capturada no lugar de e-mail real.
- **Todo sistema aguenta várias cópias** (normalmente uma). Veja abaixo.
- **Telemetria:** cada ambiente define `service.name`, `service.namespace` e `deployment.environment.name`, para os ambientes nascerem separados.

## Várias cópias

- Estado fora do processo e do disco da cópia: banco, cache e arquivos compartilhados.
- A subida é segura: migration sob trava (no PostgreSQL, advisory lock), segura para rodar de novo; se falhar, a cópia não sobe.
- Migrations compatíveis com a versão anterior, porque as duas convivem durante a troca.
- Tarefas agendadas e filas não podem duplicar efeito.
- Prove no local: suba duas cópias ao mesmo tempo, com banco vazio, e confira a migration e o limite de requisições somado entre elas.
