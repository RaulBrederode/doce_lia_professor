# Ajuda: guia do professor E20
"""Dados que toda página recebe. Registrado em TEMPLATES (config/settings.py)."""
from decimal import Decimal

from django.utils.functional import SimpleLazyObject

from .carrinho import Carrinho, quantidade_dos_itens, soma_dos_itens
from .choices import NivelFidelidade
from .regras import GASTO_OURO, GASTO_PRATA, desconto_fidelidade, nivel_fidelidade


def carrinho(request):
    """O carrinho da sessão em toda página, para o botão flutuante e o modal (templates/partials/_carrinho_flutuante.html).

    Carrinho vazio não consulta o banco: itens() só busca produto quando há linha na sessão.
    """
    itens = Carrinho(request).itens()
    contexto = {
        "carrinho_itens": itens,
        "carrinho_soma": soma_dos_itens(itens),
        "carrinho_quantidade": quantidade_dos_itens(itens),
    }
    # Preguiçoso: só consulta o banco nas páginas cujo template usa `fidelidade`.
    contexto["fidelidade"] = SimpleLazyObject(lambda: situacao_fidelidade(request.user))
    return contexto


def situacao_fidelidade(user):
    """Nível, gasto e o que falta para o próximo, para a faixa de fidelidade (templates/partials/_fidelidade.html)."""
    fidelidade = {
        "limite_prata": GASTO_PRATA,
        "limite_ouro": GASTO_OURO,
        "autenticado": False,
    }
    if user.is_authenticated and not user.is_staff:
        gasto = user.gasto_fidelidade_entregue()
        nivel = nivel_fidelidade(gasto)
        faltam = Decimal("0.00")
        proximo = None
        if nivel == NivelFidelidade.BRONZE:
            faltam = GASTO_PRATA - gasto
            proximo = "Prata"
        elif nivel == NivelFidelidade.PRATA:
            faltam = GASTO_OURO - gasto
            proximo = "Ouro"
        fidelidade.update({
            "autenticado": True,
            "gasto": gasto,
            "nivel_nome": dict(NivelFidelidade.choices)[nivel],
            "faltam": faltam,
            "proximo": proximo,
        })
    else:
        fidelidade["equipe"] = user.is_authenticated and user.is_staff
    return fidelidade
