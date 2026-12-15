# Ajuda: guia do professor E21
from django.urls import path

from . import views

urlpatterns = [
    path("", views.InicioView.as_view(), name="inicio"),
    path("encomenda/", views.EncomendaView.as_view(), name="encomenda"),
    path("encomenda/<int:id>/ok/", views.EncomendaOkView.as_view(), name="encomenda_ok"),
    path("carrinho/", views.CarrinhoView.as_view(), name="carrinho"),
    path("carrinho/adicionar/<int:id>/", views.CarrinhoAdicionarView.as_view(), name="carrinho_adicionar"),
    path("carrinho/item/<int:id>/", views.CarrinhoItemView.as_view(), name="carrinho_item"),
    path("carrinho/esvaziar/", views.CarrinhoEsvaziarView.as_view(), name="carrinho_esvaziar"),
    path("minhas-encomendas/", views.MinhasEncomendasView.as_view(), name="minhas_encomendas"),
    path("minhas-encomendas/<int:id>/cancelar/", views.CancelarEncomendaView.as_view(), name="cancelar_encomenda"),
    path("minhas-encomendas/<int:id>/pedir-de-novo/", views.PedirDeNovoView.as_view(), name="pedir_de_novo"),
    path("sobre/", views.SobreView.as_view(), name="sobre"),
    path("painel/", views.PainelView.as_view(), name="painel"),
    path("painel/<int:id>/status/", views.PainelStatusView.as_view(), name="painel_status"),
    path("cookies/", views.ResponderCookiesView.as_view(), name="responder_cookies"),
    path("design-system/", views.DesignSystemView.as_view(), name="design_system"),
]
