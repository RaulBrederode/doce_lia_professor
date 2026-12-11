Versão 2.0 · Estilo padaria

# Design system da Dona Lia

feito à mão, assado no dia

Uma segunda direção visual, inspirada em vitrines de padaria: verde sálvia, pêssego e creme, bordas de papel ondulado e confeitos em forma de florzinha. A versão lilás (1.1) continua valendo como a outra opção.

Dona Lia

## Linguagem visual

Três ideias que se repetem em toda tela.

**Ondas, não linhas** Seções se separam por bordas onduladas de papel, nunca por uma linha reta.

**Pastéis quentes** Sálvia e pêssego ocupam as faixas grandes. O terracota fica só nos botões e preços.

**Toque de mão** Uma frase curta em letra manuscrita por tela, como um recado na vitrine. Mais que isso cansa.

**Confeitos** Florzinhas pequenas e espalhadas nas faixas de topo. Nunca sobre texto.

Ondas

Onda suave entre seções comuns. Borda rasgada, mais irregular, só no topo da página (hero) e na faixa de chamada final.

Florzinhas

Tamanhos de 20 a 40 px, até cinco por faixa, cores sempre da paleta.

## Cores

Padaria de manhã: sálvia, pêssego e creme, com terracota de forno.

Sálvia Faixa de topo e fundos grandes.

Folha Menu, rodapé, faixas escuras e links de apoio.

Folha Escura Texto sobre a sálvia e hover verde.

Creme Massa Fundo das páginas.

Pêssego Faixas de destaque e topo dos cartões.

Terracota Botão principal, preços e links.

Coral Só decoração: cereja, florzinhas, ícones grandes.

Manteiga Selos, confeitos e destaques pequenos.

Café Texto principal.

Contraste dos pares de uso (calculado)

| Par | Amostra | Razão | Uso permitido |
| --- | --- | --- | --- |
| Café sobre Creme Massa | Aa | 10,8:1 | Texto de qualquer tamanho |
| Café sobre Sálvia | Aa | 5,9:1 | Texto de qualquer tamanho |
| Folha Escura sobre Sálvia | Aa | 4,9:1 | Texto de qualquer tamanho |
| Café sobre Pêssego | Aa | 7,5:1 | Texto de qualquer tamanho |
| Terracota sobre Creme Massa | Aa | 4,7:1 | Texto de qualquer tamanho |
| Branco sobre Terracota | Aa | 5,2:1 | Texto de qualquer tamanho |
| Creme Massa sobre Folha | Aa | 6,8:1 | Texto de qualquer tamanho |
| Terracota sobre Pêssego | Aa | 3,3:1 | Só texto grande e ícones |
| Branco sobre Coral | Aa | 2,7:1 | Só decoração, nunca texto |
| Coral sobre Creme Massa | Aa | 2,5:1 | Só decoração, nunca texto |

Texto pequeno precisa de 4,5:1 e texto grande (24 px, ou 19 px em negrito) de 3:1. O terracota é o único tom quente que passa em texto pequeno sobre o creme e com texto branco por cima. O coral, o pêssego e a manteiga nunca recebem texto branco.

## Tipografia

Um recado à mão, títulos redondos e texto fácil de ler.

Aa**Pacifico** Só o toque à mão: uma frase por tela, nunca parágrafos.

Aa **Fraunces Bold** Títulos, nomes de produto e números de destaque.

Aa **Nunito 400 · 600 · 700** Texto, botões, campos e preços.

Toque à mão · 44 doces do dia

Display · 52/1,05 Fresquinho do forno

H1 · 34/1,15 Queridinhos da casa

H2 · 26/1,2 Salgados para festa

H3 · 20 · Nunito 700 Bolo de pote de ninho com morango

Corpo · 16/1,55 Monte seu pedido e a gente confirma tudo pelo WhatsApp. Encomendas para festas, lanches e presentes.

Pequeno · 14 Cento de mini pastéis para festas.

Rótulo · 12 · caixa alta Doces & Salgados

Preços sempre como R$ 12,00, com a unidade depois da barra: R$ 85,00 / cento.

## Forma

Tudo é arredondado, como massa crescida.

**Pílula** · botões, chips, menu

**24 a 28 px** · cartões e painéis

**14 px** · campos de texto

**Blob** · selo da marca e faixas de chamada

Espaçamento em múltiplos de 4 px (4, 8, 12, 16, 24, 32, 48). Sombra de cartão leve: 0 2 6 a 10%. Toque mínimo de 44 px em tudo que clica.

## Componentes

Os mesmos elementos do site, no estilo padaria.

Menu

Dona Lia

- [Início](#componentes)
- [Cardápio](#componentes)
- [Encomenda](#componentes)
- [Sobre](#componentes)

Botões

Categorias e selos

Feito no dia Sem lactose

Campos

Seu nome Qtd.

Avisos

Coxinha de frango adicionada ao carrinho.

Informe seu nome para finalizar o pedido.

Cartão de produto

espaço para a foto

#### Coxinha de frango

Massa leve com recheio cremoso.

R$ 4,50 / unidade

Faixa de chamada

#### Festa chegando?

Encomende bolos e salgados com antecedência e a gente combina tudo pelo WhatsApp.

Tela modelo

doces de família

#### Do forno da Dona Lia para a sua mesa

bolo de pote

#### Bolo de pote

R$ 9,00 / unidade

brigadeiro

#### Brigadeiro gourmet

R$ 2,50 / unidade

**Encomendas com 3 dias de antecedência**

## Tokens

Para colar no projeto Django.

Variáveis CSS (`static/css/tokens.css`)

```
:root {
  --lia-salvia: #A9BDA3;
  --lia-folha: #3F5B4A;
  --lia-folha-escura: #2F4A3A;
  --lia-creme: #FBF4E4;
  --lia-pessego: #F4C3AC;
  --lia-terracota: #B84A33;
  --lia-coral: #E8806A;
  --lia-manteiga: #F3D58A;
  --lia-cafe: #46332B;

  --cor-principal: var(--lia-terracota);
  --cor-principal-escura: #9C3B27;
  --cor-fundo: var(--lia-creme);
  --cor-texto: var(--lia-cafe);
  --cor-faixa-topo: var(--lia-salvia);
  --cor-faixa-destaque: var(--lia-pessego);
  --cor-faixa-escura: var(--lia-folha);

  --fonte-recado: "Pacifico", cursive;
  --fonte-titulo: "Fraunces", Georgia, serif;
  --fonte-texto: "Nunito", system-ui, sans-serif;

  --raio-pilula: 999px;
  --raio-cartao: 26px;
  --raio-campo: 14px;
  --sombra: 0 2px 6px rgba(70, 51, 43, 0.1);
}
```

Tailwind (se usar o CDN)

```
tailwind.config = { theme: { extend: {
  fontFamily: { recado: ['Pacifico', 'cursive'], display: ['Fraunces', 'serif'], sans: ['Nunito', 'sans-serif'] },
  colors: {
    salvia: '#A9BDA3', folha: '#3F5B4A', folhaescura: '#2F4A3A',
    creme: '#FBF4E4', pessego: '#F4C3AC', terracota: '#B84A33',
    coral: '#E8806A', manteiga: '#F3D58A', cafe: '#46332B'
  }
} } }
```

Dona Lia · Doces & Salgados · Design system 2.0, estilo padaria. Inspirado na paleta e nas formas de uma vitrine de padaria; a marca, as fotos e os textos do exemplo original não foram reproduzidos.