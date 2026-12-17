(function () {
  const forma = document.getElementById("id_forma");
  if (!forma) return;

  const linhas = ["id_zona", "id_endereco"]
    .map(function (id) {
      const campo = document.getElementById(id);
      return campo && campo.closest("p");
    })
    .filter(Boolean);
  if (!linhas.length) return;

  function atualizarCamposDeEntrega() {
    const entrega = forma.value === "entrega";
    linhas.forEach(function (linha) {
      linha.hidden = !entrega;
    });
  }

  forma.addEventListener("change", atualizarCamposDeEntrega);
  atualizarCamposDeEntrega();
})();
