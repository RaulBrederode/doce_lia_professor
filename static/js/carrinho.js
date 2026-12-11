(function () {
  const botao = document.querySelector("[data-carrinho-botao]");
  const modal = document.getElementById("carrinho-modal");
  const conteudo = modal && modal.querySelector("[data-carrinho-conteudo]");
  if (!botao || !modal || !conteudo || typeof modal.showPopover !== "function") return;

  let enviando = false;

  function mostrarErro(mensagem) {
    if (window.toast && typeof window.toast.erro === "function") {
      window.toast.erro(mensagem);
    } else {
      window.alert(mensagem);
    }
  }

  function atualizarContador(quantidade) {
    let contador = botao.querySelector(".contador");
    if (quantidade > 0) {
      if (!contador) {
        contador = document.createElement("span");
        contador.className = "contador";
        contador.setAttribute("aria-hidden", "true");
        botao.appendChild(contador);
      }
      contador.textContent = String(quantidade);
    } else if (contador) {
      contador.remove();
    }
    botao.setAttribute(
      "aria-label",
      "Abrir o carrinho (" + quantidade + (quantidade === 1 ? " item)" : " itens)")
    );
  }

  document.addEventListener("submit", async function (evento) {
    const formulario = evento.target;
    if (!(formulario instanceof HTMLFormElement) || !formulario.matches("[data-carrinho-adicionar]")) return;
    evento.preventDefault();
    if (enviando) return;

    enviando = true;
    const botoes = Array.from(document.querySelectorAll("[data-carrinho-adicionar] button[type='submit']"));
    const estados = botoes.map(function (item) { return item.disabled; });
    botoes.forEach(function (item) { item.disabled = true; });

    try {
      const resposta = await fetch(formulario.action, {
        method: "POST",
        body: new FormData(formulario),
        headers: { Accept: "application/json" },
        credentials: "same-origin",
      });
      if (!(resposta.headers.get("content-type") || "").includes("application/json")) {
        throw new Error("Não foi possível atualizar o carrinho. Tente novamente.");
      }
      const dados = await resposta.json();
      if (!resposta.ok) {
        throw new Error(dados.erro || "Não foi possível adicionar o produto ao carrinho.");
      }

      conteudo.innerHTML = dados.modal_html;
      atualizarContador(dados.quantidade);
      if (!modal.matches(":popover-open")) modal.showPopover();
    } catch (erro) {
      mostrarErro(erro.message || "Não foi possível adicionar o produto ao carrinho.");
    } finally {
      botoes.forEach(function (item, indice) { item.disabled = estados[indice]; });
      enviando = false;
    }
  });
})();
