# Ajuda: ninguém
"""Testes da loja: páginas, encomenda (RN01, RN02, RN06), painel (RN09, RF10), login e logout. Só dados fictícios."""
from datetime import date, timedelta
from decimal import Decimal
from urllib.parse import parse_qs, urlparse

from django.conf import settings
from django import forms
from django.contrib.auth import get_user_model
from django.contrib.messages import get_messages
from django.test import TestCase
from django.urls import reverse

from cardapio.choices import Categoria
from cardapio.models import Produto

from contas.forms import CadastroForm

from .choices import Forma, StatusEncomenda, Zona
from .cookies import PREFERENCIAS
from .forms import AdicionarAoCarrinhoForm, DiaDoPainelForm, EncomendaForm, ItemForm
from .models import Encomenda
from .regras import cliente_pode_cancelar, status_permitidos, total_do_dia

Usuario = get_user_model()


def mensagens(resposta):
    return [(m.tags, str(m)) for m in get_messages(resposta.wsgi_request)]


class PaginasTest(TestCase):
    def test_paginas_publicas_abrem(self):
        for nome in ("inicio", "encomenda", "sobre", "design_system", "login"):
            with self.subTest(pagina=nome):
                self.assertEqual(self.client.get(reverse(nome)).status_code, 200)

    def test_inicio_mostra_produtos_disponiveis_do_banco(self):
        Produto.objects.create(nome="Bolo de pote teste", categoria=Categoria.POTE, preco=Decimal("9.00"))
        Produto.objects.create(nome="Canjica teste", categoria=Categoria.SAO_JOAO, preco=Decimal("12.00"), disponivel=False)
        resposta = self.client.get(reverse("inicio"))
        self.assertEqual([p.nome for p in resposta.context["destaques"]], ["Bolo de pote teste"])
        self.assertContains(resposta, "R$ 9,00")
        self.assertContains(resposta, "img/pote.svg")  # sem foto, mostra o desenho da categoria

    def test_painel_exige_login(self):
        resposta = self.client.get(reverse("painel"))
        self.assertRedirects(resposta, f"{reverse('login')}?next={reverse('painel')}")

    def test_confirmacao_de_encomenda_inexistente_da_404(self):
        self.assertEqual(self.client.get(reverse("encomenda_ok", args=[999])).status_code, 404)


class EncomendaTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.pote = Produto.objects.create(nome="Brigadeiro de pote", categoria=Categoria.POTE, preco=Decimal("12.00"))
        cls.festa = Produto.objects.create(nome="Bolo de festa", categoria=Categoria.FESTA, preco=Decimal("90.00"), unidade="kg")
        cls.data = date.today() + timedelta(days=10)

    def dados(self, **extra):
        base = {"nome": "Cliente Teste", "telefone": "00000000000", "data_entrega": self.data.isoformat(),
                "forma": Forma.RETIRADA, "produto": self.pote.id, "sabor": "Chocolate", "quantidade": 3}
        base.update(extra)
        return base

    def test_encomenda_valida_grava_redireciona_e_avisa(self):
        resposta = self.client.post(reverse("encomenda"), self.dados())
        encomenda = Encomenda.objects.get()
        self.assertRedirects(resposta, reverse("encomenda_ok", args=[encomenda.id]))
        self.assertEqual(encomenda.total(), Decimal("36.00"))
        self.assertIn(("sucesso", f"Encomenda nº {encomenda.id} recebida! Obrigada, Cliente Teste."), mensagens(resposta))

    def test_encomenda_invalida_nao_grava_e_avisa(self):
        resposta = self.client.post(reverse("encomenda"), self.dados(nome=""))
        self.assertEqual(resposta.status_code, 200)
        self.assertFalse(Encomenda.objects.exists())
        self.assertIn(("erro", "A encomenda não foi enviada. Confira os campos marcados."), mensagens(resposta))

    def test_entrega_sem_zona_e_endereco_recusada(self):
        resposta = self.client.post(reverse("encomenda"), self.dados(forma=Forma.ENTREGA))
        self.assertFalse(Encomenda.objects.exists())
        self.assertTrue(resposta.context["form"].errors)

    def test_festa_sem_tamanho_recusada(self):
        self.client.post(reverse("encomenda"), self.dados(produto=self.festa.id, quantidade=1))
        self.assertFalse(Encomenda.objects.exists())

    def test_setimo_bolo_de_festa_no_dia_recusado(self):
        """RN02: no máximo 6 bolos de festa por data de entrega."""
        self.client.post(reverse("encomenda"), self.dados(produto=self.festa.id, quantidade=6, kg="1"))
        resposta = self.client.post(reverse("encomenda"), self.dados(produto=self.festa.id, quantidade=1, kg="1"))
        self.assertEqual(Encomenda.objects.count(), 1)
        self.assertIn("Já temos 6 bolo(s) de festa nesse dia; o limite é 6.", resposta.context["form"].errors["data_entrega"])

    def test_festa_de_2kg_na_zona_3_soma_a_taxa(self):
        """RN06: 2 kg x R$ 90,00 + taxa da zona 3 (R$ 10,00)."""
        self.client.post(reverse("encomenda"), self.dados(
            produto=self.festa.id, quantidade=1, kg="2", forma=Forma.ENTREGA, zona=Zona.ZONA_3, endereco="Rua Exemplo, 100"))
        self.assertEqual(Encomenda.objects.get().total(), Decimal("190.00"))

    def test_confirmacao_gera_link_whatsapp_com_itens_data_e_total(self):
        resposta = self.client.post(reverse("encomenda"), self.dados())
        encomenda = Encomenda.objects.get()
        pagina = self.client.get(reverse("encomenda_ok", args=[encomenda.id]))

        self.assertContains(pagina, "Enviar pelo WhatsApp")
        url = urlparse(encomenda.link_whatsapp())
        texto = parse_qs(url.query)["text"][0]
        self.assertEqual(url.netloc, "wa.me")
        self.assertEqual(url.path, f"/{settings.WHATSAPP_NUMERO}")
        self.assertIn(f"encomenda nº {encomenda.id}", texto)
        self.assertIn("Brigadeiro de pote", texto)
        self.assertIn(self.data.strftime("%d/%m/%Y"), texto)
        self.assertIn("R$ 36.00", texto)


class LoginTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        Usuario.objects.create_user("teste", password="senha-teste-123")

    def test_login_errado_avisa(self):
        resposta = self.client.post(reverse("login"), {"username": "teste", "password": "errada"})
        self.assertIn(("erro", "Usuário ou senha errados. Maiúscula e minúscula fazem diferença."), mensagens(resposta))

    def test_login_certo_volta_para_o_next_e_avisa(self):
        resposta = self.client.post(reverse("login"), {"username": "teste", "password": "senha-teste-123", "next": reverse("carrinho")})
        self.assertRedirects(resposta, reverse("carrinho"))
        self.assertIn(("sucesso", "Olá, teste! Você entrou."), mensagens(resposta))

    def test_cliente_sem_next_vai_para_o_inicio(self):
        resposta = self.client.post(reverse("login"), {"username": "teste", "password": "senha-teste-123"})
        self.assertRedirects(resposta, reverse("inicio"))

    def test_equipe_sem_next_vai_para_o_painel(self):
        Usuario.objects.create_user("dona", password="senha-teste-123", is_staff=True)
        resposta = self.client.post(reverse("login"), {"username": "dona", "password": "senha-teste-123"})
        self.assertRedirects(resposta, reverse("painel"))

    def test_logout_avisa(self):
        self.client.login(username="teste", password="senha-teste-123")
        resposta = self.client.post(reverse("logout"))
        self.assertIn(("info", "Você saiu da sua conta."), mensagens(resposta))


class FormulariosPadraoTest(TestCase):
    """Regra do projeto: todo campo de digitação tem placeholder; toda lista começa com "Escolha..."."""

    FORMULARIOS = (EncomendaForm, ItemForm, AdicionarAoCarrinhoForm, DiaDoPainelForm, CadastroForm)

    def test_todo_campo_de_digitacao_tem_placeholder(self):
        for formulario in self.FORMULARIOS:
            for nome, campo in formulario().fields.items():
                widget = campo.widget
                if isinstance(widget, (forms.Select, forms.CheckboxInput, forms.HiddenInput)):
                    continue
                with self.subTest(formulario=formulario.__name__, campo=nome):
                    self.assertTrue(widget.attrs.get("placeholder"))

    def test_toda_lista_comeca_com_escolha(self):
        for formulario in self.FORMULARIOS:
            for nome, campo in formulario().fields.items():
                if not isinstance(campo.widget, forms.Select):
                    continue
                valor, rotulo = list(campo.widget.choices)[0]
                with self.subTest(formulario=formulario.__name__, campo=nome):
                    self.assertEqual(str(valor), "")
                    self.assertTrue(str(rotulo).startswith("Escolha"))

    def test_telefone_tem_mascara_e_volta_formatado(self):
        form = EncomendaForm()
        self.assertEqual(form.fields["telefone"].widget.attrs["data-mascara"], "telefone")
        dados = {"nome": "Cliente Teste", "telefone": "11912345678", "data_entrega": "2030-03-10", "forma": Forma.RETIRADA}
        form = EncomendaForm(dados)
        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(form.cleaned_data["telefone"], "(11) 91234-5678")

    def test_telefone_sem_ddd_recusado(self):
        form = EncomendaForm({"nome": "Cliente Teste", "telefone": "91234-5678", "data_entrega": "2030-03-10", "forma": Forma.RETIRADA})
        self.assertIn("Informe o telefone com DDD, por exemplo (11) 91234-5678.", form.errors["telefone"])


class CookiesTest(TestCase):
    """Encontro 19: aviso de cookies e preferências da encomenda. Só opções, nunca dado pessoal, e só com o aceite."""

    @classmethod
    def setUpTestData(cls):
        cls.pote = Produto.objects.create(nome="Brigadeiro de pote", categoria=Categoria.POTE, preco=Decimal("12.00"))
        cls.festa = Produto.objects.create(nome="Bolo de festa", categoria=Categoria.FESTA, preco=Decimal("90.00"), unidade="kg")
        cls.data = date.today() + timedelta(days=10)

    def entrega(self, **extra):
        base = {"nome": "Cliente Teste", "telefone": "00000000000", "data_entrega": self.data.isoformat(),
                "forma": Forma.ENTREGA, "zona": Zona.ZONA_2, "endereco": "Rua Exemplo, 100",
                "produto": self.pote.id, "sabor": "Chocolate", "quantidade": 1}
        base.update(extra)
        return base

    def test_aviso_aparece_ate_responder(self):
        self.assertContains(self.client.get(reverse("inicio")), "aviso-cookies")
        self.client.cookies["aviso_cookies"] = "nao"
        self.assertNotContains(self.client.get(reverse("inicio")), "aviso-cookies")

    def test_aceitar_grava_sim_e_volta_para_a_pagina(self):
        resposta = self.client.post(reverse("responder_cookies"), {"resposta": "sim", "proximo": "/sobre/"})
        self.assertRedirects(resposta, "/sobre/")
        self.assertEqual(resposta.cookies["aviso_cookies"].value, "sim")

    def test_resposta_estranha_vale_como_recusa_e_apaga_as_preferencias(self):
        self.client.cookies["zona_preferida"] = "2"
        resposta = self.client.post(reverse("responder_cookies"), {"resposta": "talvez", "proximo": "/"})
        self.assertEqual(resposta.cookies["aviso_cookies"].value, "nao")
        for nome in PREFERENCIAS:
            with self.subTest(cookie=nome):
                self.assertEqual(resposta.cookies[nome].value, "")  # delete_cookie manda o cookie vazio e vencido

    def test_proximo_de_fora_do_site_volta_para_o_inicio(self):
        resposta = self.client.post(reverse("responder_cookies"), {"resposta": "sim", "proximo": "https://golpe.example/"})
        self.assertRedirects(resposta, "/", fetch_redirect_response=False)

    def test_get_nao_chega_a_view(self):
        self.assertEqual(self.client.get(reverse("responder_cookies")).status_code, 405)

    def test_entrega_com_aceite_grava_so_as_opcoes(self):
        self.client.cookies["aviso_cookies"] = "sim"
        resposta = self.client.post(reverse("encomenda"), self.entrega(produto=self.festa.id, kg="1.5"))
        # messages e sessionid são do Django (o sessionid é só um número; a sessão guarda o nº da encomenda no servidor)
        gravados = {nome: resposta.cookies[nome].value for nome in resposta.cookies if nome not in ("messages", "sessionid")}
        # nada de nome, telefone, endereço, sabor ou sem lactose
        self.assertEqual(gravados, {"forma_preferida": "entrega", "zona_preferida": "2",
                                    "produto_preferido": str(self.festa.id), "tamanho_preferido": "1.5"})
        pagina = self.client.get(reverse("encomenda"))
        self.assertEqual(pagina.context["form"].initial, {"forma": "entrega", "zona": "2"})
        self.assertEqual(pagina.context["item"].initial, {"produto": str(self.festa.id), "kg": "1.5"})
        self.assertContains(pagina, '<option value="1.5" selected>')

    def test_sem_aceite_nao_grava_preferencia(self):
        for aviso in (None, "nao"):
            with self.subTest(aviso=aviso):
                if aviso:
                    self.client.cookies["aviso_cookies"] = aviso
                resposta = self.client.post(reverse("encomenda"), self.entrega())
                self.assertFalse(set(PREFERENCIAS) & set(resposta.cookies))

    def test_retirada_de_pote_grava_so_forma_e_produto(self):
        self.client.cookies["aviso_cookies"] = "sim"
        retirada = self.entrega(forma=Forma.RETIRADA, zona="", endereco="")
        resposta = self.client.post(reverse("encomenda"), retirada)
        self.assertEqual(set(PREFERENCIAS) & set(resposta.cookies), {"forma_preferida", "produto_preferido"})

    def test_valor_inventado_no_navegador_e_ignorado(self):
        indisponivel = Produto.objects.create(nome="Canjica", categoria=Categoria.SAO_JOAO, preco=Decimal("12.00"), disponivel=False)
        casos = {"zona_preferida": ("9", "Maria"), "forma_preferida": ("voando",), "tamanho_preferido": ("5", "1,5"),
                 "produto_preferido": ("999", "abc", str(indisponivel.id))}
        for nome, valores in casos.items():
            for valor in valores:
                with self.subTest(cookie=nome, valor=valor):
                    self.client.cookies[nome] = valor
                    pagina = self.client.get(reverse("encomenda"))
                    iniciais = {**pagina.context["form"].initial, **pagina.context["item"].initial}
                    self.assertTrue(all(v is None for v in iniciais.values()))
                    del self.client.cookies[nome]


class CarrinhoTest(TestCase):
    """Encontro 20: o carrinho na sessão (só id e quantidade) e a finalização com as regras do kit para cada item."""

    @classmethod
    def setUpTestData(cls):
        cls.pote = Produto.objects.create(nome="Bolo de pote", categoria=Categoria.POTE, preco=Decimal("9.00"))
        cls.canjica = Produto.objects.create(nome="Canjica", categoria=Categoria.SAO_JOAO, preco=Decimal("8.00"),
                                             so_sao_joao=True)
        cls.festa = Produto.objects.create(nome="Bolo de festa", categoria=Categoria.FESTA, preco=Decimal("90.00"), unidade="kg")
        ano = date.today().year + 1
        cls.junho = date(ano, 6, 15)   # época de São João, sempre no futuro
        cls.agosto = date(ano, 8, 10)  # fora da época

    def adicionar(self, produto, quantidade):
        return self.client.post(reverse("carrinho_adicionar", args=[produto.id]), {"quantidade": quantidade})

    def sessao(self):
        return self.client.session.get("carrinho", [])

    def finalizar(self, data):
        return self.client.post(reverse("carrinho"), {
            "nome": "Cliente Teste", "telefone": "00000000000", "data_entrega": data.isoformat(), "forma": Forma.RETIRADA})

    def test_mesmo_produto_soma_na_mesma_linha(self):
        self.assertRedirects(self.adicionar(self.pote, 4), reverse("cardapio"))
        self.adicionar(self.pote, 2)
        self.assertEqual(self.sessao(), [{"produto": self.pote.id, "qtd": 6}])  # só id e quantidade, nunca o objeto

    def test_carrinho_mostra_itens_e_soma(self):
        self.adicionar(self.pote, 6)
        self.adicionar(self.canjica, 3)
        pagina = self.client.get(reverse("carrinho"))
        self.assertEqual([(i.produto.nome, i.quantidade) for i in pagina.context["itens"]], [("Bolo de pote", 6), ("Canjica", 3)])
        self.assertEqual(pagina.context["soma"], Decimal("78.00"))  # R$ 54,00 + R$ 24,00
        self.assertContains(pagina, "R$ 78,00")
        self.assertContains(pagina, "Atualizar")
        self.assertContains(pagina, "Remover")

    def test_quantidade_de_um_item_pode_ser_atualizada(self):
        self.adicionar(self.pote, 3)
        resposta = self.client.post(reverse("carrinho_item", args=[self.pote.id]), {
            "acao": "atualizar", "quantidade": "5",
        })
        self.assertRedirects(resposta, reverse("carrinho"))
        self.assertEqual(self.sessao(), [{"produto": self.pote.id, "qtd": 5}])
        self.assertContains(self.client.get(reverse("carrinho")), "R$ 45,00")

    def test_item_pode_ser_removido_sem_esvaziar_o_resto(self):
        self.adicionar(self.pote, 2)
        self.adicionar(self.canjica, 1)
        resposta = self.client.post(reverse("carrinho_item", args=[self.pote.id]), {"acao": "remover"})
        self.assertRedirects(resposta, reverse("carrinho"))
        self.assertEqual(self.sessao(), [{"produto": self.canjica.id, "qtd": 1}])

    def test_remover_ultima_linha_esvazia_a_sessao(self):
        self.adicionar(self.pote, 2)
        self.client.post(reverse("carrinho_item", args=[self.pote.id]), {"acao": "remover"})
        self.assertEqual(self.sessao(), [])

    def test_quantidade_invalida_nao_altera_o_item(self):
        self.adicionar(self.pote, 4)
        resposta = self.client.post(reverse("carrinho_item", args=[self.pote.id]), {
            "acao": "atualizar", "quantidade": "0",
        })
        self.assertRedirects(resposta, reverse("carrinho"))
        self.assertEqual(self.sessao(), [{"produto": self.pote.id, "qtd": 4}])
        self.assertIn(("erro", "Quantidade inválida: use um número entre 1 e 50."), mensagens(resposta))

    def test_atualizar_item_so_aceita_post(self):
        self.assertEqual(self.client.get(reverse("carrinho_item", args=[self.pote.id])).status_code, 405)

    def test_quantidade_acima_de_50_fica_em_50_e_texto_nao_muda_nada(self):
        self.adicionar(self.pote, 80)
        self.assertEqual(self.sessao()[0]["qtd"], 50)
        resposta = self.adicionar(self.pote, "dois")
        self.assertIn(("erro", "Quantidade inválida: use um número a partir de 1."), mensagens(resposta))
        self.assertEqual(self.sessao()[0]["qtd"], 50)

    def test_get_em_adicionar_da_405(self):
        self.assertEqual(self.client.get(reverse("carrinho_adicionar", args=[self.pote.id])).status_code, 405)

    def test_bolo_de_festa_vai_para_a_encomenda(self):
        self.assertRedirects(self.adicionar(self.festa, 1), reverse("encomenda"))
        self.assertEqual(self.sessao(), [])

    def test_carrinho_e_de_cada_visitante(self):
        self.adicionar(self.pote, 4)
        outro = self.client_class()  # outro navegador: outro sessionid
        self.assertEqual(list(outro.get(reverse("carrinho")).context["itens"]), [])

    def test_produto_que_saiu_do_cardapio_fica_de_fora(self):
        self.adicionar(self.pote, 2)
        self.adicionar(self.canjica, 1)
        Produto.objects.filter(id=self.canjica.id).update(disponivel=False)
        self.assertEqual([i.produto for i in self.client.get(reverse("carrinho")).context["itens"]], [self.pote])

    def test_finalizar_grava_um_item_por_linha_e_esvazia(self):
        self.adicionar(self.pote, 6)
        self.adicionar(self.canjica, 3)
        resposta = self.finalizar(self.junho)
        encomenda = Encomenda.objects.get()
        self.assertRedirects(resposta, reverse("encomenda_ok", args=[encomenda.id]))
        self.assertEqual(sorted((i.produto.nome, i.quantidade) for i in encomenda.itens.all()),
                         [("Bolo de pote", 6), ("Canjica", 3)])
        self.assertEqual(encomenda.total(), Decimal("78.00"))
        self.assertEqual(self.sessao(), [])  # sem o pop, o cliente compraria duas vezes

    def test_canjica_em_agosto_e_recusada_e_nada_grava(self):
        self.adicionar(self.canjica, 3)
        resposta = self.finalizar(self.agosto)
        self.assertFalse(Encomenda.objects.exists())
        self.assertContains(resposta, "Canjica só pode ser entregue em maio ou junho.")
        self.assertEqual(self.sessao()[0]["qtd"], 3)  # o carrinho continua para corrigir a data

    def test_finalizar_carrinho_vazio_avisa(self):
        resposta = self.finalizar(self.junho)
        self.assertRedirects(resposta, reverse("carrinho"))
        self.assertFalse(Encomenda.objects.exists())

    def test_esvaziar_so_por_post(self):
        self.adicionar(self.pote, 2)
        self.assertEqual(self.client.get(reverse("carrinho_esvaziar")).status_code, 405)
        self.client.post(reverse("carrinho_esvaziar"))
        self.assertEqual(self.sessao(), [])


class CarrinhoFlutuanteTest(TestCase):
    """Botão flutuante e modal do carrinho em toda página (loja/context_processors.py e partials/_carrinho_flutuante.html)."""

    @classmethod
    def setUpTestData(cls):
        cls.pote = Produto.objects.create(nome="Bolo de pote", categoria=Categoria.POTE, preco=Decimal("9.00"))
        cls.limao = Produto.objects.create(nome="Bolo de pote de limão", categoria=Categoria.POTE, preco=Decimal("2.50"))

    def adicionar(self, produto, quantidade):
        self.client.post(reverse("carrinho_adicionar", args=[produto.id]), {"quantidade": quantidade})

    def test_modal_mostra_itens_soma_e_contador(self):
        self.adicionar(self.pote, 2)
        self.adicionar(self.limao, 4)
        pagina = self.client.get(reverse("cardapio"))
        self.assertEqual(pagina.context["carrinho_quantidade"], 6)  # unidades, não linhas
        self.assertEqual(pagina.context["carrinho_soma"], Decimal("28.00"))  # R$ 18,00 + R$ 10,00
        self.assertContains(pagina, 'popovertarget="carrinho-modal"')
        self.assertContains(pagina, '<span class="contador" aria-hidden="true">6</span>', html=True)
        self.assertContains(pagina, "R$ 28,00")

    def test_finalizar_compra_leva_para_a_pagina_do_carrinho(self):
        self.adicionar(self.pote, 1)
        pagina = self.client.get(reverse("inicio"))
        self.assertContains(pagina, f'<a class="btn" href="{reverse("carrinho")}">Finalizar compra</a>', html=True)

    def test_carrinho_vazio_sem_contador_e_com_link_para_o_cardapio(self):
        pagina = self.client.get(reverse("inicio"))
        self.assertEqual(pagina.context["carrinho_quantidade"], 0)
        self.assertNotContains(pagina, 'class="contador"')
        self.assertNotContains(pagina, "Finalizar compra")
        self.assertContains(pagina, "O carrinho está vazio.")

    def test_adicionar_retorna_modal_atualizado_sem_redirecionar(self):
        resposta = self.client.post(
            reverse("carrinho_adicionar", args=[self.pote.id]),
            {"quantidade": 1},
            HTTP_ACCEPT="application/json",
        )
        self.assertEqual(resposta.status_code, 200)
        dados = resposta.json()
        self.assertEqual(dados["quantidade"], 1)
        self.assertIn("1 × Bolo de pote adicionado ao carrinho.", dados["modal_html"])
        self.assertIn("R$ 9,00", dados["modal_html"])

    def test_adicionar_sem_javascript_volta_ao_cardapio(self):
        resposta = self.client.post(reverse("carrinho_adicionar", args=[self.pote.id]), {"quantidade": 1})
        self.assertRedirects(resposta, reverse("cardapio"))

    def test_adicionar_ajax_invalido_devolve_erro(self):
        resposta = self.client.post(
            reverse("carrinho_adicionar", args=[self.pote.id]),
            {"quantidade": 0},
            HTTP_ACCEPT="application/json",
        )
        self.assertEqual(resposta.status_code, 400)
        self.assertIn("Quantidade inválida", resposta.json()["erro"])


class StatusRegraTest(TestCase):
    """RN09 e RF10 em regras.py: sem servidor."""

    def test_cada_status_vai_para_o_seguinte_ou_cancelada(self):
        self.assertEqual(status_permitidos(StatusEncomenda.RECEBIDA), [StatusEncomenda.CONFIRMADA, StatusEncomenda.CANCELADA])
        self.assertEqual(status_permitidos("confirmada"), [StatusEncomenda.PRONTA, StatusEncomenda.CANCELADA])
        self.assertEqual(status_permitidos(StatusEncomenda.PRONTA), [StatusEncomenda.ENTREGUE, StatusEncomenda.CANCELADA])

    def test_entregue_e_cancelada_sao_o_fim_do_caminho(self):
        self.assertEqual(status_permitidos(StatusEncomenda.ENTREGUE), [])
        self.assertEqual(status_permitidos(StatusEncomenda.CANCELADA), [])

    def test_total_do_dia_vazio_e_zero(self):
        self.assertEqual(total_do_dia([]), Decimal("0.00"))


class PainelTest(TestCase):
    """Encontro 21: a área da Dona Lia. Só a equipe (is_staff) entra; lista do dia, status (RN09) e total (RF10)."""

    @classmethod
    def setUpTestData(cls):
        cls.pote = Produto.objects.create(nome="Brigadeiro de pote", categoria=Categoria.POTE, preco=Decimal("12.00"))
        cls.dia = date.today() + timedelta(days=10)
        cls.dona = Usuario.objects.create_user("dona", password="senha-teste-123", is_staff=True)
        cls.cliente = Usuario.objects.create_user("cliente", password="senha-teste-123")

    def encomenda(self, nome="Cliente Teste", quantidade=1, dia=None, status=StatusEncomenda.RECEBIDA):
        nova = Encomenda.objects.create(nome=nome, telefone="(00) 00000-0000", data_entrega=dia or self.dia,
                                        forma=Forma.RETIRADA, status=status)
        nova.itens.create(produto=self.pote, quantidade=quantidade)
        return nova

    def painel(self, dia=None):
        return self.client.get(reverse("painel"), {"data": (dia or self.dia).isoformat()})

    def test_lista_so_o_dia_escolhido_na_ordem_de_chegada(self):
        self.encomenda("Primeira Cliente")
        self.encomenda("Segunda Cliente", quantidade=2)
        self.encomenda("Outro Dia", dia=self.dia + timedelta(days=1))
        self.client.force_login(self.dona)
        resposta = self.painel()
        self.assertEqual([e.nome for e in resposta.context["encomendas"]], ["Primeira Cliente", "Segunda Cliente"])
        self.assertContains(resposta, "2 × Brigadeiro de pote")
        self.assertContains(resposta, "Marcar como confirmada")

    def test_sem_data_abre_no_dia_de_hoje(self):
        self.client.force_login(self.dona)
        self.assertEqual(self.client.get(reverse("painel")).context["dia"], date.today())

    def test_total_do_dia_sem_as_canceladas(self):
        self.encomenda(quantidade=1)
        self.encomenda(quantidade=2)
        self.encomenda(quantidade=5, status=StatusEncomenda.CANCELADA)
        self.client.force_login(self.dona)
        resposta = self.painel()
        self.assertEqual(resposta.context["total_do_dia"], Decimal("36.00"))
        self.assertContains(resposta, "R$ 36,00")

    def test_dia_vazio_avisa_e_soma_zero(self):
        self.client.force_login(self.dona)
        resposta = self.painel()
        self.assertContains(resposta, "Nenhuma encomenda para esse dia.")
        self.assertContains(resposta, "R$ 0,00")

    def test_cliente_logado_nao_ve_o_painel(self):
        self.client.force_login(self.cliente)
        resposta = self.painel()
        self.assertRedirects(resposta, reverse("inicio"))
        self.assertIn(("aviso", "Essa página é só da equipe da Doce Lia."), mensagens(resposta))

    def test_painel_nao_faz_consulta_por_linha(self):
        for _ in range(3):
            self.encomenda()
        self.client.force_login(self.dona)
        # sessão, usuário, encomendas, itens e produtos: o número não cresce com a quantidade de encomendas
        with self.assertNumQueries(5):
            self.painel()

    def test_mudar_para_o_proximo_status_grava_e_volta_ao_dia(self):
        encomenda = self.encomenda()
        self.client.force_login(self.dona)
        resposta = self.client.post(reverse("painel_status", args=[encomenda.id]), {"status": StatusEncomenda.CONFIRMADA})
        self.assertRedirects(resposta, f"{reverse('painel')}?data={self.dia.isoformat()}")
        encomenda.refresh_from_db()
        self.assertEqual(encomenda.status, StatusEncomenda.CONFIRMADA)
        self.assertIn(("sucesso", f"Encomenda nº {encomenda.id}: confirmada."), mensagens(resposta))

    def test_pular_status_e_recusado(self):
        encomenda = self.encomenda()
        self.client.force_login(self.dona)
        for invalido in (StatusEncomenda.ENTREGUE, "voando", ""):
            with self.subTest(status=invalido):
                resposta = self.client.post(reverse("painel_status", args=[encomenda.id]), {"status": invalido})
                encomenda.refresh_from_db()
                self.assertEqual(encomenda.status, StatusEncomenda.RECEBIDA)
                self.assertIn(("erro", "Essa mudança de status não é permitida."), mensagens(resposta))

    def test_entregue_fica_sem_botao(self):
        self.encomenda(status=StatusEncomenda.ENTREGUE)
        self.client.force_login(self.dona)
        resposta = self.painel()
        self.assertNotContains(resposta, "Marcar como")
        self.assertContains(resposta, "Fim do caminho")

    def test_status_por_get_da_405(self):
        encomenda = self.encomenda()
        self.client.force_login(self.dona)
        self.assertEqual(self.client.get(reverse("painel_status", args=[encomenda.id])).status_code, 405)

    def test_cliente_nao_muda_status(self):
        encomenda = self.encomenda()
        self.client.force_login(self.cliente)
        self.client.post(reverse("painel_status", args=[encomenda.id]), {"status": StatusEncomenda.CONFIRMADA})
        encomenda.refresh_from_db()
        self.assertEqual(encomenda.status, StatusEncomenda.RECEBIDA)


class ConfirmacaoProtegidaTest(TestCase):
    """/encomenda/<id>/ok/ só abre para a equipe, o dono da conta ou quem fez a encomenda neste navegador."""

    @classmethod
    def setUpTestData(cls):
        cls.pote = Produto.objects.create(nome="Brigadeiro de pote", categoria=Categoria.POTE, preco=Decimal("12.00"))
        cls.dona = Usuario.objects.create_user("dona", password="senha-teste-123", is_staff=True)
        cls.cliente = Usuario.objects.create_user("cliente", password="senha-teste-123")
        cls.outro = Usuario.objects.create_user("outro", password="senha-teste-123")

    def dados(self):
        return {"nome": "Cliente Teste", "telefone": "00000000000", "data_entrega": (date.today() + timedelta(days=10)).isoformat(),
                "forma": Forma.RETIRADA, "produto": self.pote.id, "sabor": "Chocolate", "quantidade": 1}

    def confirmacao(self, encomenda):
        return self.client.get(reverse("encomenda_ok", args=[encomenda.id]))

    def test_visitante_ve_a_que_acabou_de_fazer(self):
        self.client.post(reverse("encomenda"), self.dados())
        self.assertEqual(self.confirmacao(Encomenda.objects.get()).status_code, 200)

    def test_outro_navegador_nao_ve(self):
        self.client.post(reverse("encomenda"), self.dados())
        encomenda = Encomenda.objects.get()
        self.client.logout()  # sessão nova: como outra pessoa trocando o número no endereço
        self.assertEqual(self.confirmacao(encomenda).status_code, 404)

    def test_dono_da_conta_ve_mesmo_depois_de_sair_e_entrar(self):
        self.client.force_login(self.cliente)
        self.client.post(reverse("encomenda"), self.dados())
        encomenda = Encomenda.objects.get()
        self.client.logout()
        self.client.force_login(self.cliente)
        self.assertEqual(self.confirmacao(encomenda).status_code, 200)

    def test_outro_cliente_logado_nao_ve(self):
        self.client.force_login(self.cliente)
        self.client.post(reverse("encomenda"), self.dados())
        encomenda = Encomenda.objects.get()
        self.client.logout()
        self.client.force_login(self.outro)
        self.assertEqual(self.confirmacao(encomenda).status_code, 404)

    def test_equipe_ve_qualquer_uma(self):
        self.client.post(reverse("encomenda"), self.dados())
        encomenda = Encomenda.objects.get()
        self.client.logout()
        self.client.force_login(self.dona)
        self.assertEqual(self.confirmacao(encomenda).status_code, 200)

    def test_finalizar_o_carrinho_tambem_libera_a_confirmacao(self):
        self.client.post(reverse("carrinho_adicionar", args=[self.pote.id]), {"quantidade": 1})
        dados = {k: v for k, v in self.dados().items() if k not in ("produto", "sabor", "quantidade")}
        resposta = self.client.post(reverse("carrinho"), dados)
        self.assertRedirects(resposta, reverse("encomenda_ok", args=[Encomenda.objects.get().id]))


class PrecoDoItemTest(TestCase):
    """O item guarda o preço da hora do pedido: reajustar o produto não muda encomenda já feita."""

    @classmethod
    def setUpTestData(cls):
        cls.pote = Produto.objects.create(nome="Bolo de pote", categoria=Categoria.POTE, preco=Decimal("9.00"))

    def dados(self, **extras):
        return {"nome": "Cliente Teste", "telefone": "(00) 00000-0000",
                "data_entrega": (date.today() + timedelta(days=5)).isoformat(), "forma": Forma.RETIRADA, **extras}

    def reajustar_e_conferir(self):
        self.pote.preco = Decimal("20.00")
        self.pote.save()
        self.assertEqual(Encomenda.objects.get().total(), Decimal("18.00"))

    def test_reajuste_nao_muda_encomenda_pelo_formulario(self):
        self.client.post(reverse("encomenda"), self.dados(produto=self.pote.pk, quantidade=2))
        self.reajustar_e_conferir()

    def test_reajuste_nao_muda_encomenda_pelo_carrinho(self):
        self.client.post(reverse("carrinho_adicionar", args=[self.pote.pk]), {"quantidade": 2})
        self.client.post(reverse("carrinho"), self.dados())
        self.reajustar_e_conferir()

    def test_trocar_o_produto_do_item_copia_o_preco_novo(self):
        self.client.post(reverse("encomenda"), self.dados(produto=self.pote.pk, quantidade=1))
        outro = Produto.objects.create(nome="Canjica", categoria=Categoria.POTE, preco=Decimal("12.00"))
        item = Encomenda.objects.get().itens.get()
        item.produto = outro
        item.save()
        self.assertEqual(item.preco_unitario, Decimal("12.00"))


class MinhasEncomendasTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.pote = Produto.objects.create(nome="Bolo de pote", categoria=Categoria.POTE, preco=Decimal("9.00"))
        cls.cliente = Usuario.objects.create_user("cliente", password="senha-teste-123")
        cls.outro = Usuario.objects.create_user("outro", password="senha-teste-123")

    def encomenda(self, usuario):
        nova = Encomenda.objects.create(nome="Cliente Teste", telefone="(00) 00000-0000", forma=Forma.RETIRADA,
                                        data_entrega=date.today() + timedelta(days=5), usuario=usuario)
        nova.itens.create(produto=self.pote, quantidade=2)
        return nova

    def test_sem_login_vai_para_o_login(self):
        url = reverse("minhas_encomendas")
        self.assertRedirects(self.client.get(url), f"{reverse('login')}?next={url}")

    def test_mostra_so_as_da_conta_da_mais_nova_para_a_mais_antiga(self):
        primeira = self.encomenda(self.cliente)
        self.encomenda(self.outro)
        self.encomenda(None)
        segunda = self.encomenda(self.cliente)
        self.client.force_login(self.cliente)
        resposta = self.client.get(reverse("minhas_encomendas"))
        self.assertEqual(list(resposta.context["encomendas"]), [segunda, primeira])
        self.assertContains(resposta, "R$ 18,00")

    def test_sem_encomendas_avisa(self):
        self.client.force_login(self.cliente)
        self.assertContains(self.client.get(reverse("minhas_encomendas")), "Você ainda não tem encomendas.")

    def test_mostra_botao_whatsapp_em_cada_encomenda(self):
        primeira = self.encomenda(self.cliente)
        segunda = self.encomenda(self.cliente)
        self.client.force_login(self.cliente)
        pagina = self.client.get(reverse("minhas_encomendas"))
        self.assertContains(pagina, "Enviar pelo WhatsApp", count=2)
        self.assertContains(pagina, primeira.link_whatsapp())
        self.assertContains(pagina, segunda.link_whatsapp())


class ResumoDeProducaoTest(TestCase):
    """RF11: itens iguais somados, versões diferentes separadas, canceladas fora."""

    def test_soma_no_painel(self):
        pote = Produto.objects.create(nome="Bolo de pote", categoria=Categoria.POTE, preco=Decimal("9.00"))
        dia = date.today() + timedelta(days=5)
        pedidos = [(2, "Limão", False, StatusEncomenda.RECEBIDA), (3, " limão ", False, StatusEncomenda.PRONTA),
                   (1, "Limão", True, StatusEncomenda.RECEBIDA), (7, "Limão", False, StatusEncomenda.CANCELADA)]
        for quantidade, sabor, sem_lactose, status in pedidos:
            nova = Encomenda.objects.create(nome="Cliente Teste", telefone="(00) 00000-0000", forma=Forma.RETIRADA,
                                            data_entrega=dia, sem_lactose=sem_lactose, status=status)
            nova.itens.create(produto=pote, sabor=sabor, quantidade=quantidade)
        self.client.force_login(Usuario.objects.create_user("dona", password="senha-teste-123", is_staff=True))
        producao = self.client.get(reverse("painel"), {"data": dia.isoformat()}).context["producao"]
        self.assertEqual([(l["quantidade"], l["sem_lactose"]) for l in producao], [(5, False), (1, True)])


class PedirDeNovoTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.pote = Produto.objects.create(nome="Bolo de pote", categoria=Categoria.POTE, preco=Decimal("9.00"))
        cls.festa = Produto.objects.create(nome="Bolo de festa", categoria=Categoria.FESTA, preco=Decimal("90.00"))
        cls.cliente = Usuario.objects.create_user("cliente", password="senha-teste-123")
        cls.outro = Usuario.objects.create_user("outro", password="senha-teste-123")

    def encomenda(self, *produtos):
        nova = Encomenda.objects.create(nome="Cliente Teste", telefone="(00) 00000-0000", forma=Forma.RETIRADA,
                                        data_entrega=date.today() + timedelta(days=5), usuario=self.cliente)
        for produto in produtos:
            nova.itens.create(produto=produto, quantidade=2)
        return nova

    def pedir(self, encomenda, usuario=None):
        self.client.force_login(usuario or self.cliente)
        return self.client.post(reverse("pedir_de_novo", args=[encomenda.id]))

    def test_itens_voltam_para_o_carrinho_e_festa_fica_de_fora(self):
        resposta = self.pedir(self.encomenda(self.pote, self.festa))
        self.assertRedirects(resposta, reverse("carrinho"))
        self.assertEqual(self.client.session["carrinho"], [{"produto": self.pote.pk, "qtd": 2}])
        self.assertIn("aviso", [tipo for tipo, _ in mensagens(resposta)])

    def test_nada_cabe_volta_para_a_lista(self):
        resposta = self.pedir(self.encomenda(self.festa))
        self.assertRedirects(resposta, reverse("minhas_encomendas"))
        self.assertNotIn("carrinho", self.client.session)

    def test_produto_em_falta_fica_de_fora(self):
        encomenda = self.encomenda(self.pote)
        Produto.objects.filter(pk=self.pote.pk).update(disponivel=False)
        self.pedir(encomenda)
        self.assertNotIn("carrinho", self.client.session)

    def test_encomenda_de_outra_conta_da_404(self):
        self.assertEqual(self.pedir(self.encomenda(self.pote), self.outro).status_code, 404)

    def test_get_da_405(self):
        encomenda = self.encomenda(self.pote)
        self.client.force_login(self.cliente)
        self.assertEqual(self.client.get(reverse("pedir_de_novo", args=[encomenda.id])).status_code, 405)


class CancelarEncomendaTest(TestCase):
    """RN12: o cliente cancela a própria encomenda enquanto ela está recebida."""

    @classmethod
    def setUpTestData(cls):
        cls.pote = Produto.objects.create(nome="Bolo de pote", categoria=Categoria.POTE, preco=Decimal("9.00"))
        cls.cliente = Usuario.objects.create_user("cliente", password="senha-teste-123")
        cls.outro = Usuario.objects.create_user("outro", password="senha-teste-123")

    def encomenda(self, usuario=None, status=StatusEncomenda.RECEBIDA):
        nova = Encomenda.objects.create(nome="Cliente Teste", telefone="(00) 00000-0000", forma=Forma.RETIRADA,
                                        data_entrega=date.today() + timedelta(days=5), usuario=usuario or self.cliente,
                                        status=status)
        nova.itens.create(produto=self.pote, quantidade=1)
        return nova

    def cancelar(self, encomenda, usuario=None):
        self.client.force_login(usuario or self.cliente)
        return self.client.post(reverse("cancelar_encomenda", args=[encomenda.id]))

    def test_regra_so_recebida(self):
        for status in StatusEncomenda:
            with self.subTest(status=status):
                self.assertEqual(cliente_pode_cancelar(status), status == StatusEncomenda.RECEBIDA)

    def test_cancela_a_recebida(self):
        nova = self.encomenda()
        resposta = self.cancelar(nova)
        self.assertRedirects(resposta, reverse("minhas_encomendas"))
        nova.refresh_from_db()
        self.assertEqual(nova.status, StatusEncomenda.CANCELADA)
        self.assertIn("sucesso", [tags for tags, _ in mensagens(resposta)][0])

    def test_confirmada_nao_cancela(self):
        for status in (StatusEncomenda.CONFIRMADA, StatusEncomenda.PRONTA, StatusEncomenda.ENTREGUE):
            with self.subTest(status=status):
                nova = self.encomenda(status=status)
                resposta = self.cancelar(nova)
                nova.refresh_from_db()
                self.assertEqual(nova.status, status)
                self.assertIn("já foi confirmada", mensagens(resposta)[0][1])

    def test_encomenda_de_outra_conta_da_404(self):
        nova = self.encomenda()
        self.assertEqual(self.cancelar(nova, self.outro).status_code, 404)
        nova.refresh_from_db()
        self.assertEqual(nova.status, StatusEncomenda.RECEBIDA)

    def test_sem_login_vai_para_o_login_e_get_da_405(self):
        nova = self.encomenda()
        url = reverse("cancelar_encomenda", args=[nova.id])
        self.assertRedirects(self.client.post(url), f"{reverse('login')}?next={url}")
        self.client.force_login(self.cliente)
        self.assertEqual(self.client.get(url).status_code, 405)

    def test_botao_so_aparece_na_recebida(self):
        self.encomenda()
        self.encomenda(status=StatusEncomenda.CONFIRMADA)
        self.client.force_login(self.cliente)
        self.assertContains(self.client.get(reverse("minhas_encomendas")), "Sim, cancelar", count=1)


class FaixaDeFidelidadeTest(TestCase):
    def test_so_aparece_onde_o_desconto_vale(self):
        self.client.force_login(Usuario.objects.create_user("cliente", password="senha-teste-123"))
        for nome in ("encomenda", "carrinho", "minhas_encomendas"):
            with self.subTest(pagina=nome):
                self.assertContains(self.client.get(reverse(nome)), "Programa Fidelidade Doce Lia")
        for nome in ("inicio", "sobre"):
            with self.subTest(pagina=nome):
                self.assertNotContains(self.client.get(reverse(nome)), "Programa Fidelidade Doce Lia")


class MigracaoFidelidadeTest(TestCase):
    """A 0006 desfaz o efeito da 0005 sobre pedidos antigos."""

    def test_fechadas_voltam_a_bronze_e_abertas_seguem_o_gasto_anterior(self):
        from importlib import import_module

        from django.apps import apps

        corrigir = import_module("loja.migrations.0006_corrige_fidelidade_pedidos_antigos").corrigir
        pote = Produto.objects.create(nome="Bolo de pote", categoria=Categoria.POTE, preco=Decimal("350.00"))
        cliente = Usuario.objects.create_user("cliente", password="senha-teste-123")
        outro = Usuario.objects.create_user("outro", password="senha-teste-123")

        def criar(usuario, status, nivel):
            nova = Encomenda.objects.create(nome="Cliente Teste", telefone="(00) 00000-0000", forma=Forma.RETIRADA,
                                            data_entrega=date.today(), usuario=usuario, status=status,
                                            nivel_fidelidade=nivel)
            nova.itens.create(produto=pote, quantidade=2, preco_unitario=Decimal("350.00"))
            return nova

        entregue = criar(cliente, StatusEncomenda.ENTREGUE, "ouro")  # R$ 700 entregues
        cancelada = criar(cliente, StatusEncomenda.CANCELADA, "ouro")
        aberta = criar(cliente, StatusEncomenda.RECEBIDA, "bronze")
        sem_historico = criar(outro, StatusEncomenda.RECEBIDA, "prata")
        corrigir(apps, None)
        niveis = {e.pk: e.nivel_fidelidade for e in Encomenda.objects.all()}
        self.assertEqual(niveis[entregue.pk], "bronze")
        self.assertEqual(niveis[cancelada.pk], "bronze")
        self.assertEqual(niveis[aberta.pk], "ouro")
        self.assertEqual(niveis[sem_historico.pk], "bronze")
