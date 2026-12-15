# Ajuda: guia do professor E21
# As regras do kit (Encontro 06), sem assert e sem print.
# As opções (forma, zona, categoria) vêm dos choices.py; aqui não tem banco.
from decimal import Decimal

from cardapio.choices import Categoria

from .choices import Forma, NivelFidelidade, StatusEncomenda, Zona


def epoca_sao_joao(data):
    """RN03: maio e junho são a época de São João."""
    return data.month in (5, 6)


def dias_minimos(categoria, data_entrega):
    """RN01 e RN07: festa pede 3 dias (5 em maio e junho); o resto, 1 (nunca hoje)."""
    if categoria == Categoria.FESTA:
        if epoca_sao_joao(data_entrega):
            return 5
        return 3
    return 1


def data_valida(categoria, data_entrega, hoje):
    """True se a data respeita as regras do kit. O hoje é parâmetro: quem chama decide."""
    if categoria == Categoria.SAO_JOAO and not epoca_sao_joao(data_entrega):
        return False
    return (data_entrega - hoje).days >= dias_minimos(categoria, data_entrega)


def taxa_entrega(forma, zona):
    """RN06: retirada não paga; entrega paga pela zona (1, 2 ou 3, como número)."""
    if forma == Forma.RETIRADA or zona not in Zona.values:
        return Decimal("0.00")
    return Zona(zona).taxa


def preco_item(preco, quantidade, kg=None):
    if kg is None:
        return preco * quantidade
    return preco * kg * quantidade


# RN10: soma dos itens mais a taxa
# No E17 o item era dicionário (item["preco"]); no E18 é o ItemEncomenda do banco
def total_encomenda(itens, forma, zona):
    total = taxa_entrega(forma, zona)
    for item in itens:
        total = total + preco_item(item.preco_unitario, item.quantidade, item.kg)
    return total


GASTO_PRATA = Decimal("300.00")
GASTO_OURO = Decimal("600.00")


def nivel_fidelidade(gasto_em_doces):
    if gasto_em_doces >= GASTO_OURO:
        return NivelFidelidade.OURO
    if gasto_em_doces >= GASTO_PRATA:
        return NivelFidelidade.PRATA
    return NivelFidelidade.BRONZE


def desconto_fidelidade(nivel):
    if nivel == NivelFidelidade.PRATA:
        return Decimal("0.05")
    if nivel == NivelFidelidade.OURO:
        return Decimal("0.10")
    return Decimal("0")


LIMITE_FESTA_POR_DIA = 6


# RN02: no máximo 6 bolos de festa por data de entrega
def cabe_no_dia(ja_no_dia, quantidade):
    return ja_no_dia + quantidade <= LIMITE_FESTA_POR_DIA


# RN09: recebida → confirmada → pronta → entregue; cancelada pode acontecer antes de entregue.
# Cada status aponta para o seguinte. Entregue e cancelada não estão aqui: são o fim do caminho.
PROXIMO_STATUS = {
    StatusEncomenda.RECEBIDA: StatusEncomenda.CONFIRMADA,
    StatusEncomenda.CONFIRMADA: StatusEncomenda.PRONTA,
    StatusEncomenda.PRONTA: StatusEncomenda.ENTREGUE,
}


def status_permitidos(atual):
    """RN09: para onde a encomenda pode ir a partir do status atual. Fim do caminho: lista vazia."""
    if atual in PROXIMO_STATUS:
        return [PROXIMO_STATUS[atual], StatusEncomenda.CANCELADA]
    return []


# RN12: o cliente só cancela sozinho enquanto a Dona Lia ainda não confirmou
def cliente_pode_cancelar(status):
    return status == StatusEncomenda.RECEBIDA


# RF10: total em reais das encomendas de um dia, sem as canceladas
def total_do_dia(encomendas):
    total = Decimal("0.00")
    for encomenda in encomendas:
        if encomenda.status != StatusEncomenda.CANCELADA:
            total = total + encomenda.total()
    return total


# RF11: o que a cozinha precisa fazer no dia, sem as canceladas
def resumo_de_producao(encomendas):
    """Junta os itens iguais: mesmo produto, tamanho, sabor e versão (com ou sem lactose)."""
    linhas = {}
    for encomenda in encomendas:
        if encomenda.status == StatusEncomenda.CANCELADA:
            continue
        for item in encomenda.itens.all():
            sabor = " ".join(item.sabor.split())
            chave = (item.produto.nome, item.kg or 0, sabor.casefold(), encomenda.sem_lactose)
            linha = linhas.setdefault(chave, {"produto": item.produto.nome, "kg": item.kg, "sabor": sabor,
                                              "sem_lactose": encomenda.sem_lactose, "quantidade": 0})
            linha["quantidade"] += item.quantidade
    return [linhas[chave] for chave in sorted(linhas)]
