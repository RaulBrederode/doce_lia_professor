Versão 1.1 · Loja online

# Design system da Dona Lia

Regras de logo, cor, tipografia e componentes extraídas do site de doces e salgados e da logo do cupcake. Serve de referência para qualquer tela, embalagem ou post novo.

## Logo

O cupcake é o símbolo. O selo completo é a versão principal.

**Selo principal.** Fundos claros, embalagens e perfil.

**Símbolo.** Ícone de aba, botões e carimbo pequeno.

**Invertida em lilás.** Faixas, sacolas e banners.

**Invertida em cacau.** Fundos escuros e papel kraft.

**Área livre** Deixe ao redor da logo o espaço da altura da cereja.

**Tamanho mínimo** Selo: 96 px (ou 25 mm). Símbolo: 32 px.

**Não faça** Esticar, girar, trocar as cores da cobertura ou pôr sobre foto sem fundo sólido.

## Cores

Suave e doce, com o cacau para dar peso ao texto.

Lilás Lia Cor principal. Botões, preços grandes, destaques.

Lilás Escuro Hover, links e texto lilás pequeno.

Lavanda Cobertura Ilustração e fundos suaves. Nunca para texto.

Creme Fundo das páginas.

Cacau Texto principal e contornos.

Ouro Confeito Só detalhe: confeitos e estrelinhas.

Verde Pedido Só o botão de enviar pelo WhatsApp.

Branco Cartões e campos de texto.

Contraste dos pares de uso (calculado)

| Par | Amostra | Razão | Uso permitido |
| --- | --- | --- | --- |
| Cacau sobre Creme | Aa | 11,7:1 | Texto de qualquer tamanho |
| Lilás Escuro sobre Creme | Aa | 8,4:1 | Texto de qualquer tamanho |
| Lilás Lia sobre Creme | Aa | 5,5:1 | Texto de qualquer tamanho |
| Branco sobre Lilás Lia | Aa | 5,9:1 | Texto de qualquer tamanho |
| Branco sobre Lilás Escuro | Aa | 8,9:1 | Texto de qualquer tamanho |
| Branco sobre Verde Pedido | Aa | 5,5:1 | Texto de qualquer tamanho |
| Cacau sobre Lavanda Cobertura | Aa | 6,9:1 | Texto de qualquer tamanho |
| Creme sobre Cacau | Aa | 11,7:1 | Texto de qualquer tamanho |

Texto pequeno precisa de 4,5:1. Texto grande (a partir de 24 px, ou 19 px em negrito) precisa de 3:1. Nesta paleta o Lilás Lia passa em texto pequeno sobre o creme e também com texto branco por cima, então serve para botões, links e preços. A Lavanda Cobertura é só para fundo e ilustração, nunca para texto. O Verde Pedido (#047857) continua sendo o único verde e substitui o #059669 que o site usava, que ficava em 3,8:1 com texto branco.

## Tipografia

Uma serifa com personalidade para chamar, uma sem serifa redonda para ler.

Aa **Fraunces Bold** Nome da loja, títulos de seção e nomes de produto grandes.

Aa **Nunito 400 · 600 · 700** Textos, botões, campos, preços e legendas.

Aa **JetBrains Mono** Só em documentação técnica, como esta página. Fora do site.

Display · 56/1,05 Doces com carinho

H1 · 36/1,15 Queridinhos da casa

H2 · 28/1,2 Salgados para festa

H3 · 20/1,3 · Nunito 700 Bolo de pote de ninho com morango

Corpo · 16/1,55 Monte seu pedido e a gente confirma tudo pelo WhatsApp. Encomendas para festas, lanches e presentes.

Pequeno · 14/1,5 Cento de mini pastéis para festas.

Rótulo · 12 · caixa alta Doces & Salgados

Preços aparecem sempre como R$ 12,00, com vírgula e duas casas, e a unidade depois da barra: R$ 85,00 / cento. Use números tabulares em listas de preço.

## Espaço e forma

Base de 4 px. Cantos arredondados, sombra quase invisível.

Escala de espaçamento

`space-1` 4 px

`space-2` 8 px

`space-3` 12 px

`space-4` 16 px

`space-6` 24 px

`space-8` 32 px

`space-12` 48 px

Raios e sombra

**8 px** · campos de texto

**12 px** · botões

**16 px** · cartões · sombra 0 1 2 a 8%

**pílula** · chips e carrinho

Bordas de cartão usam o lilás com 10% de opacidade sobre branco. Conteúdo de página fica em até 1024 px de largura, com 16 px de margem lateral no celular.

## Componentes

Os mesmos elementos que o site já usa, com tamanho mínimo de toque de 44 px.

Botões

Carrinho e categorias

Carrinho 3

Campos

Seu nome Qtd.

Avisos

Coxinha de frango adicionada ao carrinho.

Informe seu nome para finalizar o pedido.

Cartão de produto

Salgados

#### Coxinha de frango

Massa leve com recheio cremoso.

R$ 4,50 / unidade

## Voz

Como a Dona Lia fala com quem pede.

**Faça** Fale como no balcão: "Monte seu pedido e a gente confirma pelo WhatsApp."

**Faça** Botões com verbo claro: Adicionar, Atualizar, Enviar pedido.

**Evite** Termos de sistema, como "item inserido na sessão". Diga "adicionado ao carrinho".

**Evite** Prometer prazo ou preço que a Dona Lia não confirmou. O pedido sempre passa por ela.

## Tokens

Para colar no projeto Django.

Tailwind (em `loja/templates/loja/base.html`)

```
tailwind.config = { theme: { extend: {
  fontFamily: { display: ['Fraunces', 'serif'], sans: ['Nunito', 'sans-serif'] },
  colors: {
    lilas: '#7B4DB5',
    lilasescuro: '#5B3590',
    lavanda: '#CDB8EC',
    creme: '#FFF7EE',
    cacau: '#4A2C2A',
    ouro: '#F2C14E',
    pedido: '#047857'
  }
} } }
```

Variáveis CSS

```
:root {
  --lia-lilas: #7B4DB5;
  --lia-lilas-escuro: #5B3590;
  --lia-lavanda: #CDB8EC;
  --lia-creme: #FFF7EE;
  --lia-cacau: #4A2C2A;
  --lia-ouro: #F2C14E;
  --lia-pedido: #047857;

  --lia-fonte-titulo: "Fraunces", Georgia, serif;
  --lia-fonte-texto: "Nunito", system-ui, sans-serif;

  --lia-espaco-1: 4px;  --lia-espaco-2: 8px;  --lia-espaco-3: 12px;
  --lia-espaco-4: 16px; --lia-espaco-6: 24px; --lia-espaco-8: 32px;

  --lia-raio-campo: 8px;
  --lia-raio-botao: 12px;
  --lia-raio-cartao: 16px;
  --lia-sombra-cartao: 0 1px 2px rgba(74, 44, 42, 0.08);
}
```

Dona Lia · Doces & Salgados · Design system 1.1. O símbolo e as cores seguem a opção 1 do painel de logos; se você escolher outra, os tokens de cor continuam valendo.