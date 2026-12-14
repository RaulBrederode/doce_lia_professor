from django.db import migrations, models


def copiar_preco_atual(apps, schema_editor):
    """O preço da época não foi guardado: as encomendas antigas ficam com o preço atual do produto."""
    ItemEncomenda = apps.get_model("loja", "ItemEncomenda")
    for item in ItemEncomenda.objects.select_related("produto"):
        item.preco_unitario = item.produto.preco
        item.save(update_fields=["preco_unitario"])


class Migration(migrations.Migration):

    dependencies = [("loja", "0002_encomenda_usuario")]

    operations = [
        migrations.AddField(
            model_name="itemencomenda",
            name="preco_unitario",
            field=models.DecimalField(blank=True, decimal_places=2, max_digits=7, null=True, verbose_name="preço na compra"),
        ),
        migrations.RunPython(copiar_preco_atual, migrations.RunPython.noop),
        migrations.AlterField(
            model_name="itemencomenda",
            name="preco_unitario",
            field=models.DecimalField(blank=True, decimal_places=2, max_digits=7, verbose_name="preço na compra"),
        ),
    ]
