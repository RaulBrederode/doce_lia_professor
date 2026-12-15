from decimal import Decimal

from django.db import migrations

FECHADAS = ["entregue", "cancelada"]


def nivel(gasto):
    if gasto >= Decimal("600.00"):
        return "ouro"
    if gasto >= Decimal("300.00"):
        return "prata"
    return "bronze"


def subtotal_doces(encomenda):
    total = Decimal("0.00")
    for item in encomenda.itens.all():
        preco = item.preco_unitario * item.kg if item.kg is not None else item.preco_unitario
        total += preco * item.quantidade
    return total


def corrigir(apps, schema_editor):
    """A 0005 deu a todo pedido da conta o nível de hoje, inclusive aos já entregues, e isso mudava o total deles.

    Pedido entregue ou cancelado volta a Bronze (total fechado, como era antes do programa).
    Pedido em andamento recebe o nível do gasto das entregues que vieram antes dele, como no pedido novo.
    """
    Encomenda = apps.get_model("loja", "Encomenda")
    Encomenda.objects.filter(status__in=FECHADAS).update(nivel_fidelidade="bronze")
    abertas = Encomenda.objects.exclude(status__in=FECHADAS).exclude(usuario_id=None)
    for encomenda in abertas:
        anteriores = Encomenda.objects.filter(
            usuario_id=encomenda.usuario_id, status="entregue", pk__lt=encomenda.pk
        ).prefetch_related("itens")
        gasto = sum((subtotal_doces(e) for e in anteriores), Decimal("0.00"))
        Encomenda.objects.filter(pk=encomenda.pk).update(nivel_fidelidade=nivel(gasto))
    Encomenda.objects.filter(usuario_id=None).update(nivel_fidelidade="bronze")


class Migration(migrations.Migration):
    dependencies = [("loja", "0005_recalcula_fidelidade_pedidos_existentes")]

    operations = [migrations.RunPython(corrigir, migrations.RunPython.noop)]
