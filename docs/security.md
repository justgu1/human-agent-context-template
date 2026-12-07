# Proteção de apps e APIs

Vale para tudo o que fica exposto. A implementação é própria de cada stack; a regra é a mesma.

## Limite de requisições

- Toda rota pública e todo download têm limite declarado na própria rota. O CI falha se uma rota nova não tiver.
- É responsabilidade do app, não só do proxy ou da borda.
- A contagem fica no armazenamento compartilhado, porque pode haver várias cópias. Se ele cair, conta em memória e registra no log.
- Acima do limite: `429` com `Retry-After`, e uma linha de log por janela, sem dado pessoal.
- O endereço do visitante vem do cabeçalho que a borda define; confirme qual é em cada ambiente.

## Entradas

- Trate o texto no servidor antes de gravar ou enviar: normalizar (Unicode e espaços), tirar caracteres invisíveis e quebras de linha onde não cabem, escapar na saída.
- O que vai para um e-mail enviado a um endereço informado por terceiros não pode levar link clicável.
- Campo de e-mail aceita um endereço só.
- Formulário público: campo armadilha invisível (fora do teclado e do leitor de tela), que descarta o envio sem avisar o robô e registra no log.

## Cache

- Em camadas: navegador, borda, servidor. A borda guarda a cópia; o navegador revalida o que pode mudar.
- Se o arquivo mudar, a promoção limpa o cache da borda.
- Confira o cabeçalho de fora, depois da borda: ela pode sobrescrever o que o app mandou.

## Medição e terceiros

- Um caminho só: eventos no código, um gerenciador de tags, um destino. Marketing e tráfego não se misturam com a observabilidade do sistema.
- Só produção carrega medição.
- Liste tudo o que o contêiner de tags carrega, não só o esperado. Tag de terceiro entra com consentimento e política de privacidade correspondentes.
- A prova de que a medição funciona é o pedido saindo para o destino, num navegador, não o gatilho no depurador.

## Segredos e acessos

- Segredo nunca em repositório, ticket, log ou conversa. Se vazar, apague e crie outro.
- Cada ambiente tem o próprio usuário de banco, cache e arquivos, preso ao próprio prefixo.
- Token com a menor permissão que faz o serviço.
