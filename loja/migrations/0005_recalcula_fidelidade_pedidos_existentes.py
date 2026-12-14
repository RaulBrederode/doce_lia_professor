from decimal import Decimal

from django.db import migrations


def nivel(gasto):
    if gasto >= Decimal("600.00"):
        return "ouro"
    if gasto >= Decimal("300.00"):
        return "prata"
    return "bronze"


def recalcular(apps, schema_editor):
    Encomenda = apps.get_model("loja", "Encomenda")
    usuarios = (
        Encomenda.objects.exclude(usuario_id=None)
        .values_list("usuario_id", flat=True)
        .distinct()
    )

    for usuario_id in usuarios:
        gasto = Decimal("0.00")
        entregues = Encomenda.objects.filter(
            usuario_id=usuario_id,
            status="entregue",
        ).prefetch_related("itens")
        for encomenda in entregues:
            for item in encomenda.itens.all():
                quantidade = item.quantidade
                preco = item.preco_unitario
                gasto = gasto + (preco * item.kg * quantidade if item.kg is not None else preco * quantidade)

        Encomenda.objects.filter(usuario_id=usuario_id).update(nivel_fidelidade=nivel(gasto))


def desfazer(apps, schema_editor):
    Encomenda = apps.get_model("loja", "Encomenda")
    Encomenda.objects.update(nivel_fidelidade="bronze")


class Migration(migrations.Migration):
    dependencies = [
        ("loja", "0004_encomenda_nivel_fidelidade"),
    ]

    operations = [
        migrations.RunPython(recalcular, desfazer),
    ]
