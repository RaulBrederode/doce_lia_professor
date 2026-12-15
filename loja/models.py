# Ajuda: guia do professor E21
"""Models da loja: a encomenda e os itens dela. O Produto mora no app cardapio."""
from decimal import Decimal, ROUND_HALF_UP
from urllib.parse import urlencode

from django.conf import settings
from django.db import models
from django.db.models import Sum

from cardapio.choices import Categoria
from cardapio.models import Produto

from .choices import Forma, NivelFidelidade, StatusEncomenda, Zona
from .regras import (cliente_pode_cancelar, desconto_fidelidade, nivel_fidelidade, preco_item, status_permitidos,
                     taxa_entrega, total_encomenda)


class Encomenda(models.Model):
    

    nome = models.CharField(max_length=100)
    telefone = models.CharField(max_length=20)
    data_entrega = models.DateField()
    forma = models.CharField(max_length=10, choices=Forma.choices)
    zona = models.PositiveSmallIntegerField(null=True, blank=True, choices=Zona.choices)
    endereco = models.CharField(max_length=200, blank=True)
    sem_lactose = models.BooleanField(default=False)
    status = models.CharField(max_length=12, choices=StatusEncomenda.choices,
                              default=StatusEncomenda.RECEBIDA)
    criada_em = models.DateTimeField(auto_now_add=True)
    # Quem fez a encomenda logado fica ligado a ela; visitante sem conta deixa vazio (E21).
    # SET_NULL: apagar a conta não apaga a encomenda da Dona Lia.
    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
                                related_name="encomendas")
    nivel_fidelidade = models.CharField(max_length=6, choices=NivelFidelidade.choices,
                                        default=NivelFidelidade.BRONZE)

    def taxa(self):
        return taxa_entrega(self.forma, self.zona)

    def total(self):
        return self.subtotal_doces() - self.desconto_doces() + self.taxa()

    def subtotal_doces(self):
        return sum((item.subtotal() for item in self.itens.all()), Decimal("0.00"))

    def desconto_doces(self):
        desconto = self.subtotal_doces() * desconto_fidelidade(self.nivel_fidelidade)
        return desconto.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    def gasto_fidelidade_anterior(self):
        if self.usuario_id is None:
            return Decimal("0.00")
        entregues = Encomenda.objects.filter(
            usuario_id=self.usuario_id,
            status=StatusEncomenda.ENTREGUE,
        ).exclude(pk=self.pk)
        return sum(
            (encomenda.subtotal_doces() for encomenda in entregues.prefetch_related("itens__produto")),
            Decimal("0.00"),
        )

    def aplicar_fidelidade(self):
        if self.usuario_id is not None:
            self.nivel_fidelidade = nivel_fidelidade(self.gasto_fidelidade_anterior())
            self.save(update_fields=["nivel_fidelidade"])

    def texto_whatsapp(self):
        linhas = [
            f"Olá! Quero confirmar a encomenda nº {self.id}.",
            f"Data: {self.data_entrega.strftime('%d/%m/%Y')}",
            f"Forma: {self.get_forma_display()}",
        ]
        for item in self.itens.all():
            descricao = item.produto.nome
            if item.kg:
                kg = format(item.kg, "f").rstrip("0").rstrip(".")
                descricao = f"{descricao} ({kg} kg)"
            if item.sabor:
                descricao = f"{descricao} · {item.sabor}"
            linhas.append(f"- {item.quantidade} x {descricao}")
        linhas.append(f"Total: R$ {self.total():.2f}")
        return "\n".join(linhas)

    def link_whatsapp(self):
        parametros = urlencode({"text": self.texto_whatsapp()})
        return f"https://wa.me/{settings.WHATSAPP_NUMERO}?{parametros}"

    def cancelada(self):
        return self.status == StatusEncomenda.CANCELADA

    def cliente_pode_cancelar(self):
        """RN12. O template chama sem parênteses."""
        return cliente_pode_cancelar(self.status)

    def proximos_status(self):
        """RN09: os status que o painel oferece como botão. O template chama sem parênteses."""
        return status_permitidos(self.status)

    def __str__(self):
        return f"Encomenda {self.id} - {self.nome}"


class ItemEncomenda(models.Model):
    encomenda = models.ForeignKey(Encomenda, on_delete=models.CASCADE, related_name="itens")
    produto = models.ForeignKey(Produto, on_delete=models.PROTECT)
    sabor = models.CharField(max_length=60, blank=True)
    quantidade = models.PositiveIntegerField()
    kg = models.DecimalField(max_digits=3, decimal_places=1, null=True, blank=True)
    # Preço do produto na hora do pedido (por unidade ou por kg): reajuste no cardápio não muda encomenda antiga.
    preco_unitario = models.DecimalField("preço na compra", max_digits=7, decimal_places=2, blank=True)

    def save(self, *args, **kwargs):
        # Item novo, ou produto trocado no admin, copia o preço atual do cardápio.
        anterior = None
        if self.pk:
            anterior = ItemEncomenda.objects.filter(pk=self.pk).values_list("produto_id", flat=True).first()
        if self.preco_unitario is None or anterior not in (None, self.produto_id):
            self.preco_unitario = self.produto.preco
        super().save(*args, **kwargs)

    def subtotal(self):
        return preco_item(self.preco_unitario, self.quantidade, self.kg)

    def __str__(self):
        return f"{self.quantidade} x {self.produto.nome}"


def bolos_de_festa_no_dia(data):
    """RN02: soma os bolos de festa já encomendados para a data (cancelada não conta)."""
    itens = ItemEncomenda.objects.filter(encomenda__data_entrega=data, produto__categoria=Categoria.FESTA)
    itens = itens.exclude(encomenda__status=StatusEncomenda.CANCELADA)
    return itens.aggregate(total=Sum("quantidade"))["total"] or 0
