# Ajuda: guia do professor E21
"""Views da loja, todas baseadas em classe (CBV): cada página escolhe a classe genérica do Django que já faz o trabalho."""
from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.http import Http404, JsonResponse
from django.shortcuts import get_object_or_404, redirect
from django.template.loader import render_to_string
from django.urls import reverse
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views import View
from django.views.generic import DetailView, ListView, TemplateView

from cardapio.models import Produto
from contas.mixins import SoEquipeMixin

from .acesso import guardar_na_sessao, pode_ver_encomenda
from .carrinho import Carrinho, cabe_no_carrinho, quantidade_dos_itens, soma_dos_itens
from .conferir import data_aceita, data_aceita_para_itens
from .cookies import (COOKIE_AVISO, VALIDADE_AVISO, apagar_preferencias, encomenda_lembrada, item_lembrado,
                      lembrar_encomenda, lembrar_item)
from .choices import NivelFidelidade, StatusEncomenda
from .forms import AdicionarAoCarrinhoForm, DiaDoPainelForm, EncomendaForm, ItemForm
from .models import Encomenda, ItemEncomenda
from .regras import desconto_fidelidade, nivel_fidelidade, resumo_de_producao, total_do_dia


def dados_iniciais(request):
    """A encomenda abre com as escolhas lembradas pelos cookies e, para quem entrou, com os dados da conta."""
    iniciais = encomenda_lembrada(request)
    if request.user.is_authenticated:
        iniciais.update({campo: valor for campo, valor in request.user.dados_da_encomenda().items() if valor})
    return iniciais


def ligar_ao_cliente(request, form):
    """Quem está logado fica ligado à encomenda; visitante sem conta deixa o campo usuario vazio."""
    if request.user.is_authenticated:
        form.instance.usuario = request.user


class InicioView(TemplateView):
    template_name = "loja/inicio.html"

    def get_context_data(self, **kwargs):
        contexto = super().get_context_data(**kwargs)
        contexto["destaques"] = Produto.objects.filter(disponivel=True)[:3]
        return contexto


class EncomendaView(TemplateView):
    """Dois formulários na mesma página: a encomenda (ModelForm) e o item (Form). Só grava se os dois e a data passarem."""

    template_name = "loja/encomenda.html"

    def get(self, request, *args, **kwargs):
        # Com o aceite, a encomenda abre com as escolhas da última vez (forma, zona, produto e tamanho).
        form = EncomendaForm(initial=dados_iniciais(request))
        item = ItemForm(initial=item_lembrado(request))
        return self.render_to_response({"form": form, "item": item})

    def post(self, request, *args, **kwargs):
        form = EncomendaForm(request.POST)
        item = ItemForm(request.POST)
        form_ok = form.is_valid()  # os dois rodam sempre, para mostrar todos os erros de uma vez
        item_ok = item.is_valid()
        if form_ok and item_ok and data_aceita(form, item):
            ligar_ao_cliente(request, form)
            nova = form.save()
            ItemEncomenda.objects.create(encomenda=nova, **item.cleaned_data)
            nova.aplicar_fidelidade()
            guardar_na_sessao(request, nova)
            messages.success(request, f"Encomenda nº {nova.id} recebida! Obrigada, {nova.nome}.")
            resposta = redirect("encomenda_ok", id=nova.id)
            # os cookies vão neste mesmo objeto: um redirect novo perderia o Set-Cookie
            lembrar_encomenda(request, resposta, nova)
            lembrar_item(request, resposta, item.cleaned_data)
            return resposta
        messages.error(request, "A encomenda não foi enviada. Confira os campos marcados.")
        return self.render_to_response({"form": form, "item": item})


class CarrinhoView(TemplateView):
    """O carrinho da sessão. GET mostra os itens; POST finaliza: confere a data de cada item e grava a encomenda."""

    template_name = "loja/carrinho.html"

    def contexto(self, itens, form):
        linhas = [
            {
                "item": item,
                "form_quantidade": AdicionarAoCarrinhoForm(
                    initial={"quantidade": item.quantidade}, auto_id=False
                ),
            }
            for item in itens
        ]
        contexto = {"itens": itens, "linhas": linhas, "soma": soma_dos_itens(itens), "form": form}
        if self.request.user.is_authenticated:
            gasto = self.request.user.gasto_fidelidade_entregue()
            nivel = nivel_fidelidade(gasto)
            contexto["programa_fidelidade"] = {
                "nivel": dict(NivelFidelidade.choices)[nivel],
                "desconto": int(desconto_fidelidade(nivel) * 100),
            }
        return contexto

    def get(self, request, *args, **kwargs):
        itens = Carrinho(request).itens()
        return self.render_to_response(self.contexto(itens, EncomendaForm(initial=dados_iniciais(request))))

    def post(self, request, *args, **kwargs):
        carrinho = Carrinho(request)
        itens = carrinho.itens()
        if not itens:
            messages.error(request, "O carrinho está vazio. Escolha os doces no cardápio.")
            return redirect("carrinho")
        form = EncomendaForm(request.POST)
        pedidos = [(item.produto, item.quantidade) for item in itens]
        if form.is_valid() and data_aceita_para_itens(form, pedidos):
            ligar_ao_cliente(request, form)
            nova = carrinho.finalizar(form, itens)
            guardar_na_sessao(request, nova)
            messages.success(request, f"Encomenda nº {nova.id} recebida! Obrigada, {nova.nome}.")
            resposta = redirect("encomenda_ok", id=nova.id)
            lembrar_encomenda(request, resposta, nova)
            return resposta
        messages.error(request, "A encomenda não foi enviada. Confira os campos marcados.")
        return self.render_to_response(self.contexto(itens, form))


class CarrinhoAdicionarView(View):
    """Botão Adicionar ao carrinho do cardápio. Só POST (GET dá 405). Bolo de festa vai para a encomenda."""

    http_method_names = ["post"]

    def post(self, request, id, *args, **kwargs):
        quer_json = "application/json" in request.headers.get("Accept", "")
        try:
            produto = get_object_or_404(Produto, id=id, disponivel=True)
        except Http404:
            if quer_json:
                return JsonResponse({"erro": "Esse produto não está disponível."}, status=404)
            raise
        if not cabe_no_carrinho(produto):
            aviso = f"{produto.nome} precisa do tamanho: faça a encomenda por aqui."
            if quer_json:
                return JsonResponse({"erro": aviso}, status=400)
            messages.info(request, aviso)
            return redirect("encomenda")
        form = AdicionarAoCarrinhoForm(request.POST)
        if not form.is_valid():
            erro = "Quantidade inválida: use um número a partir de 1."
            if quer_json:
                return JsonResponse({"erro": erro}, status=400)
            messages.error(request, erro)
            return redirect("cardapio")

        carrinho = Carrinho(request)
        carrinho.somar(produto, form.cleaned_data["quantidade"])
        if quer_json:
            itens = carrinho.itens()
            contexto = {
                "carrinho_itens": itens,
                "carrinho_soma": soma_dos_itens(itens),
                "carrinho_quantidade": quantidade_dos_itens(itens),
                "item_adicionado": {
                    "nome": produto.nome,
                    "quantidade": form.cleaned_data["quantidade"],
                },
            }
            return JsonResponse({
                "quantidade": contexto["carrinho_quantidade"],
                "modal_html": render_to_string(
                    "partials/_carrinho_modal_conteudo.html", contexto, request=request
                ),
            })

        messages.success(request, f"{produto.nome} entrou no carrinho.")
        return redirect("cardapio")


class CarrinhoEsvaziarView(View):
    """Botão Esvaziar: é um form POST com a ficha do CSRF, nunca um link."""

    http_method_names = ["post"]

    def post(self, request, *args, **kwargs):
        Carrinho(request).esvaziar()
        messages.info(request, "O carrinho foi esvaziado.")
        return redirect("carrinho")


class CarrinhoItemView(View):
    """Atualiza a quantidade ou remove uma linha do carrinho. Só POST."""

    http_method_names = ["post"]

    def post(self, request, id, *args, **kwargs):
        carrinho = Carrinho(request)
        item = next((item for item in carrinho.itens() if item.produto_id == id), None)
        if item is None:
            messages.error(request, "Esse produto não está disponível no seu carrinho.")
            return redirect("carrinho")

        acao = request.POST.get("acao")
        if acao == "remover":
            if not carrinho.remover(id):
                messages.error(request, "Esse produto não está disponível no seu carrinho.")
                return redirect("carrinho")
            messages.success(request, f"{item.produto.nome} foi removido do carrinho.")
        elif acao == "atualizar":
            form = AdicionarAoCarrinhoForm(request.POST)
            if not form.is_valid():
                messages.error(request, "Quantidade inválida: use um número entre 1 e 50.")
                return redirect("carrinho")
            if not carrinho.definir_quantidade(id, form.cleaned_data["quantidade"]):
                messages.error(request, "Não foi possível atualizar esse item do carrinho.")
                return redirect("carrinho")
            messages.success(request, f"Quantidade de {item.produto.nome} atualizada.")
        else:
            messages.error(request, "Ação inválida para o item do carrinho.")
        return redirect("carrinho")


class EncomendaOkView(DetailView):
    model = Encomenda
    pk_url_kwarg = "id"
    context_object_name = "encomenda"
    template_name = "loja/encomenda_ok.html"

    def get_object(self, queryset=None):
        encomenda = super().get_object(queryset)
        # 404, e não 403: quem não pode ver nem fica sabendo que o número existe
        if not pode_ver_encomenda(self.request, encomenda):
            raise Http404("Encomenda não encontrada.")
        return encomenda


class MinhasEncomendasView(LoginRequiredMixin, ListView):
    """As encomendas da conta que entrou, da mais nova para a mais antiga. Visitante vai para o login."""

    template_name = "loja/minhas_encomendas.html"
    context_object_name = "encomendas"

    def get_queryset(self):
        encomendas = Encomenda.objects.filter(usuario=self.request.user).order_by("-criada_em")
        return encomendas.prefetch_related("itens__produto")


class CancelarEncomendaView(LoginRequiredMixin, View):
    """Botão Cancelar encomenda de Minhas encomendas. Só POST. RN12: encomenda da própria conta e ainda recebida."""

    http_method_names = ["post"]

    def post(self, request, id, *args, **kwargs):
        encomenda = get_object_or_404(Encomenda, id=id, usuario=request.user)  # de outra conta: 404
        # O filtro por status vai no próprio UPDATE: se a Dona Lia confirmar no mesmo instante, a confirmação vence.
        cancelou = Encomenda.objects.filter(pk=encomenda.pk, status=StatusEncomenda.RECEBIDA).update(
            status=StatusEncomenda.CANCELADA)
        if cancelou:
            messages.success(request, f"Encomenda nº {encomenda.id} cancelada.")
        else:
            messages.warning(request, f"A encomenda nº {encomenda.id} já foi confirmada. "
                                      "Para cancelar, fale com a Dona Lia pelo WhatsApp.")
        return redirect("minhas_encomendas")


class PedirDeNovoView(LoginRequiredMixin, View):
    """Botão Pedir de novo: os itens de uma encomenda da própria conta voltam para o carrinho. Só POST."""

    http_method_names = ["post"]

    def post(self, request, id, *args, **kwargs):
        # usuario=request.user: encomenda de outra conta dá 404, como se não existisse
        encomenda = get_object_or_404(Encomenda, id=id, usuario=request.user)
        itens = encomenda.itens.select_related("produto")
        de_fora = Carrinho(request).repetir(itens)
        if de_fora:
            nomes = ", ".join(dict.fromkeys(de_fora))
            messages.warning(request, f"Ficou de fora: {nomes}. Bolo de festa é pela página de encomenda; "
                                      "os outros estão em falta.")
        if len(de_fora) == len(itens):
            return redirect("minhas_encomendas")
        messages.success(request, "Itens no carrinho, com o preço de hoje. Confira antes de finalizar.")
        return redirect("carrinho")


class SobreView(TemplateView):
    template_name = "loja/sobre.html"


class PainelView(SoEquipeMixin, ListView):
    """Área da Dona Lia: as encomendas de um dia (?data=, ou hoje), na ordem em que chegaram, e o total do dia."""

    template_name = "loja/painel.html"
    context_object_name = "encomendas"

    def get(self, request, *args, **kwargs):
        self.form = DiaDoPainelForm(request.GET)
        self.dia = self.form.cleaned_data["data"] if self.form.is_valid() else timezone.localdate()
        return super().get(request, *args, **kwargs)

    def get_queryset(self):
        # Os itens e os produtos vêm junto: sem isso, cada linha da tabela faria duas consultas a mais.
        encomendas = Encomenda.objects.filter(data_entrega=self.dia).order_by("criada_em")
        return encomendas.prefetch_related("itens__produto")

    def get_context_data(self, **kwargs):
        contexto = super().get_context_data(**kwargs)
        contexto["dia"] = self.dia
        contexto["form"] = DiaDoPainelForm(initial={"data": self.dia})
        contexto["total_do_dia"] = total_do_dia(self.object_list)  # RF10
        contexto["producao"] = resumo_de_producao(self.object_list)  # RF11
        return contexto


class PainelStatusView(SoEquipeMixin, View):
    """Botão Marcar como... do painel. Só POST (GET dá 405). RN09: só aceita o próximo status ou cancelada."""

    http_method_names = ["post"]

    def post(self, request, id, *args, **kwargs):
        encomenda = get_object_or_404(Encomenda, id=id)
        novo = request.POST.get("status")
        if novo in encomenda.proximos_status():
            encomenda.status = novo
            encomenda.save(update_fields=["status"])
            messages.success(request, f"Encomenda nº {encomenda.id}: {encomenda.get_status_display().lower()}.")
        else:
            messages.error(request, "Essa mudança de status não é permitida.")
        return redirect(f"{reverse('painel')}?data={encomenda.data_entrega.isoformat()}")


class DesignSystemView(TemplateView):
    template_name = "loja/design_system.html"


class ResponderCookiesView(View):
    """Resposta ao aviso de cookies: grava aviso_cookies e volta para a página de onde o cliente veio. Só POST (GET dá 405)."""

    http_method_names = ["post"]

    def post(self, request, *args, **kwargs):
        aceitou = request.POST.get("resposta") == "sim"
        destino = request.POST.get("proximo", "/")
        # O destino vem do formulário: só volta para dentro do próprio site, nunca para um endereço de fora.
        if not url_has_allowed_host_and_scheme(destino, allowed_hosts={request.get_host()}):
            destino = "/"
        resposta = redirect(destino)
        resposta.set_cookie(COOKIE_AVISO, "sim" if aceitou else "nao", max_age=VALIDADE_AVISO, samesite="Lax")
        if aceitou:
            messages.success(request, "Combinado: a próxima encomenda já vem com as suas escolhas marcadas.")
        else:
            apagar_preferencias(resposta)
            messages.info(request, "Tudo bem: não guardamos as suas escolhas.")
        return resposta
