# Bugs e melhorias — Doce Lia

Atualizado em 11/12/2026. Bugs corrigidos estão separados das melhorias ainda recomendadas.

## Bugs corrigidos

- **Adicionar ao carrinho levava para outra página:** agora o envio é feito por AJAX; o cliente permanece no cardápio e vê o modal atualizado com o produto adicionado. Sem JavaScript, o formulário retorna ao cardápio. Ver [loja/views.py](./loja/views.py), [static/js/carrinho.js](./static/js/carrinho.js) e [templates/partials/_carrinho_modal_conteudo.html](./templates/partials/_carrinho_modal_conteudo.html).
- **Botão flutuante não aparecia na página do carrinho:** passou a ser exibido também em `/carrinho/`. Ver [templates/partials/_carrinho_flutuante.html](./templates/partials/_carrinho_flutuante.html).
- **Não era possível ajustar um item sem esvaziar o carrinho:** agora cada linha permite atualizar a quantidade ou remover somente aquele produto. Ver [loja/carrinho.py](./loja/carrinho.py), [loja/views.py](./loja/views.py) e [loja/templates/loja/carrinho.html](./loja/templates/loja/carrinho.html).
- **Zona e endereço apareciam na retirada:** agora esses campos são mostrados somente quando a opção é Entrega; no servidor, também são limpos quando a opção é Retirada. Ver [static/js/encomenda.js](./static/js/encomenda.js) e [loja/forms.py](./loja/forms.py).
- **Categoria Doces sem migração e ilustração padrão:** a migração foi criada e a imagem padrão adicionada. Ver [cardapio/migrations/0002_alter_produto_categoria.py](./cardapio/migrations/0002_alter_produto_categoria.py) e [static/img/doces.svg](./static/img/doces.svg).
- **Configurações de ambiente fixas no código:** o projeto agora carrega variáveis de `.env`; o arquivo real é ignorado pelo Git e há um modelo em [.env.example](./.env.example). Ver [config/settings.py](./config/settings.py) e [.gitignore](./.gitignore).

## Melhorias recomendadas

### Antes de publicar

- **Configurar valores reais no ambiente de hospedagem:** usar uma `SECRET_KEY` exclusiva, `DEBUG=False`, os domínios corretos em `ALLOWED_HOSTS` e as origens HTTPS em `CSRF_TRUSTED_ORIGINS`. Não publicar o `.env`.
- **Revisar HSTS para subdomínios e preload:** `check --deploy` pode avisar sobre essas opções; habilitá-las somente se todos os subdomínios usarem HTTPS e houver intenção de solicitar o preload.
- **Trocar os dados de contato fictícios** do rodapé pelos canais reais antes de abrir o site ao público.

### Experiência e testes

- **Adicionar testes de navegador automatizados** para o modal após adicionar ao carrinho e para a exibição condicional dos campos de entrega. Esses comportamentos foram conferidos manualmente no navegador; os testes Django validam principalmente as respostas do servidor.

## Verificações atuais

- `python manage.py test`: 98 testes passaram.
- `python manage.py check`: sem problemas.
- `python manage.py makemigrations --check --dry-run`: nenhuma migração pendente.
- `python manage.py check --deploy`: deve ser executado com as variáveis de produção para validar a publicação; no ambiente local, os avisos de produção são esperados. HSTS para subdomínios e preload exigem decisão específica antes de eliminar os avisos correspondentes.
