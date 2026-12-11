# ADR 0006 — O carrinho usa o popover do HTML e adiciona itens por AJAX

Data: 2026-12-09 · Status: aceito · Commits/Branch: main

## 1. Contexto
O dono pediu o carrinho como botão flutuante no canto superior da tela, abrindo um modal com o botão Finalizar compra que leva para `/carrinho/`. Ao adicionar um produto, o cliente deve permanecer no cardápio e ver o modal atualizado com o produto que acabou de incluir.

## 2. Decisão
- O modal é um `<div popover>` e o botão aponta para ele com `popovertarget` (`templates/partials/_carrinho_flutuante.html`). O navegador abre, fecha com Esc ou clique fora e põe o modal na camada de cima.
- O formulário do cardápio envia por AJAX (`static/js/carrinho.js`). A view retorna os itens atualizados; o modal é atualizado e aberto sem sair da página. Sem JavaScript, o POST volta ao cardápio com uma mensagem.
- O conteúdo do modal fica em `templates/partials/_carrinho_modal_conteudo.html`, compartilhado entre a renderização inicial e a resposta AJAX.
- Visual em `static/css/ds.css` (`.btn-flutuante`, `.contador`, `.modal`), só com tokens; exemplo em `/design-system/`.
- Os dados vêm de `loja/context_processors.py::carrinho`, que reaproveita `Carrinho`, `soma_dos_itens` e `quantidade_dos_itens` de `loja/carrinho.py`. Carrinho vazio não consulta o banco.
- O botão flutuante aparece também em `/carrinho/`, inclusive logo após adicionar um produto. O link Carrinho saiu do menu: o botão flutuante faz esse papel em todas as páginas.

## 3. Alternativas descartadas
- `<dialog>` com `showModal()`: modal de verdade (prende o foco), mas exige JavaScript para abrir.
- Modal implementado integralmente em JavaScript ou por biblioteca: código a manter; o Popover nativo continua responsável por abrir e fechar.
- Buscar os itens por `fetch` ao abrir: mais uma rota JSON e JavaScript, sem ganho para um carrinho pequeno.

## 4. Consequências
- Popover não prende o foco como o `showModal()`; o Tab pode sair do modal. Aceito: Esc e o botão Fechar resolvem.
- Navegador antigo sem `popover` (anterior a 2024) não abre o modal; o formulário continua funcional sem JavaScript e retorna ao cardápio.
- Toda página consulta a sessão; com itens, uma consulta a mais (`in_bulk`) por página.
