/* Águas para Viver — comportamentos compartilhados do front */
(function () {
  "use strict";

  // Mostrar/ocultar senha
  document.querySelectorAll("[data-alternar-senha]").forEach(function (botao) {
    var campo = document.getElementById(botao.getAttribute("data-alternar-senha"));
    if (!campo) return;
    var iconeVer = botao.querySelector("[data-icone='ver']");
    var iconeOcultar = botao.querySelector("[data-icone='ocultar']");
    botao.addEventListener("click", function () {
      var mostrar = campo.type === "password";
      campo.type = mostrar ? "text" : "password";
      botao.setAttribute("aria-label", mostrar ? "Ocultar senha" : "Mostrar senha");
      botao.setAttribute("aria-pressed", mostrar ? "true" : "false");
      if (iconeVer) iconeVer.hidden = !mostrar;
      if (iconeOcultar) iconeOcultar.hidden = mostrar;
    });
  });

  // Confirmação de senha (cadastro)
  var confirmar = document.getElementById("confirmarSenha");
  var senha = document.getElementById("senha");
  if (confirmar && senha) {
    var validar = function () {
      confirmar.setCustomValidity(
        confirmar.value && confirmar.value !== senha.value ? "As senhas não coincidem." : ""
      );
    };
    senha.addEventListener("input", validar);
    confirmar.addEventListener("input", validar);
  }

  // Campos que começam somente leitura e são liberados pelo botão de lápis
  document.querySelectorAll("[data-somente-leitura]").forEach(function (campo) {
    campo.setAttribute("readonly", "");
    // Enquanto bloqueado, o campo se ajusta ao texto para não cortar a descrição
    campo.style.height = "auto";
    campo.style.height = (campo.scrollHeight + 4) + "px";
  });
  document.querySelectorAll("[data-liberar]").forEach(function (botao) {
    botao.addEventListener("click", function () {
      var campo = document.getElementById(botao.getAttribute("data-liberar"));
      if (!campo) return;
      campo.removeAttribute("readonly");
      campo.style.height = "";
      campo.focus();
    });
  });

  // Prévia da nova imagem escolhida
  document.querySelectorAll("[data-previa]").forEach(function (input) {
    var img = document.getElementById(input.getAttribute("data-previa"));
    if (!img) return;
    input.addEventListener("change", function () {
      var arquivo = input.files && input.files[0];
      var maximo = parseInt(input.getAttribute("data-tamanho-maximo"), 10) || 0;
      if (arquivo && (!maximo || arquivo.size <= maximo)) img.src = URL.createObjectURL(arquivo);
    });
  });

  // Aviso mostrado pelo próprio JavaScript (mesmo visual dos avisos do servidor)
  function mostrarAviso(texto) {
    var principal = document.querySelector("main.principal");
    if (!principal) return;
    var antigo = principal.querySelector("[data-aviso-js]");
    if (antigo) antigo.remove();
    var caixa = document.createElement("div");
    caixa.className = "avisos";
    caixa.setAttribute("role", "alert");
    caixa.setAttribute("data-aviso-js", "");
    var p = document.createElement("p");
    p.className = "aviso aviso-erro";
    p.textContent = texto;
    caixa.appendChild(p);
    principal.insertBefore(caixa, principal.firstChild);
    window.scrollTo({ top: 0, behavior: "smooth" });
  }

  // Arquivo acima do limite: avisa na hora e descarta a escolha (o servidor também confere)
  document.querySelectorAll("input[type='file'][data-tamanho-maximo]").forEach(function (campo) {
    var maximo = parseInt(campo.getAttribute("data-tamanho-maximo"), 10);
    if (!maximo) return;
    campo.addEventListener("change", function () {
      var arquivo = campo.files && campo.files[0];
      if (arquivo && arquivo.size > maximo) {
        campo.value = "";
        mostrarAviso("O arquivo é grande demais. O limite é de " + Math.round(maximo / 1048576) + " MB.");
      }
    });
  });

  // Evita envio duplo: formulários marcados com data-enviar-uma-vez desabilitam os botões ao enviar
  document.querySelectorAll("form[data-enviar-uma-vez]").forEach(function (form) {
    var enviando = false;
    var botoes = form.querySelectorAll("button[type='submit']");

    function liberar() {
      enviando = false;
      botoes.forEach(function (botao) {
        botao.disabled = false;
        if (botao.hasAttribute("data-texto-original")) {
          botao.textContent = botao.getAttribute("data-texto-original");
          botao.removeAttribute("data-texto-original");
        }
      });
    }

    form.addEventListener("submit", function (event) {
      if (enviando) {
        event.preventDefault();
        return;
      }
      enviando = true;
      var clicado = event.submitter;
      // adiado para depois do envio começar: botão desabilitado antes disso não entraria no formulário
      setTimeout(function () {
        botoes.forEach(function (botao) { botao.disabled = true; });
        if (clicado && clicado.type === "submit") {
          clicado.setAttribute("data-texto-original", clicado.textContent);
          clicado.textContent = "Enviando…";
        }
      }, 0);
      // se a rede falhar e a página continuar aberta, libera de novo depois de 1 minuto
      setTimeout(liberar, 60000);
    });

    // voltar pelo botão do navegador pode trazer a página "congelada" com os botões desabilitados
    window.addEventListener("pageshow", function (evento) {
      if (evento.persisted) liberar();
    });
  });

    // Carrossel automático de imagens
// Carrossel automático de imagens
document.querySelectorAll(".carrossel").forEach(function (carrossel) {
  var imagens = carrossel.querySelectorAll("img");

  if (imagens.length <= 1) return;

  var atual = 0;

  setInterval(function () {
    atual++;

    // Se chegou ao final, volta instantaneamente ao início
    if (atual >= imagens.length) {
      atual = 0;

      carrossel.scrollTo({
        left: 0,
        behavior: "instant"
      });

    } else {
      // Continua avançando suavemente
      carrossel.scrollTo({
        left: imagens[atual].offsetLeft - imagens[0].offsetLeft,
        behavior: "smooth"
      });
    }

    }, 1000);
  });

  // Confirmação personalizada de exclusão de nascente (botão "Excluir" -> modal -> formulário de exclusão)
  var botaoExcluir = document.getElementById("botaoExcluir");
  var modalExclusao = document.getElementById("confirmarExclusao");
  var cancelarExclusao = document.getElementById("cancelarExclusao");
  var confirmarExclusao = document.getElementById("confirmarExclusaoBtn");
  var formExcluir = document.getElementById("formExcluir");

  if (botaoExcluir && modalExclusao && formExcluir) {

    botaoExcluir.addEventListener("click", function (event) {
      event.preventDefault();
      modalExclusao.showModal();
    });

    cancelarExclusao.addEventListener("click", function () {
      modalExclusao.close();
    });

    confirmarExclusao.addEventListener("click", function () {
      modalExclusao.close();
      confirmarExclusao.disabled = true;   // evita duplo clique
      formExcluir.requestSubmit();
    });
  }

  // Confirmação genérica: <form data-confirmar="Texto" data-confirmar-titulo="Título">.
  // Ao enviar, abre o modal do site; só envia de verdade depois do "Sim".
  var formsConfirmar = document.querySelectorAll("form[data-confirmar]");
  if (formsConfirmar.length) {
    var dialogo = document.createElement("dialog");
    dialogo.className = "modal-confirmacao";
    var tituloDialogo = document.createElement("h2");
    var textoDialogo = document.createElement("p");
    var acoesDialogo = document.createElement("div");
    acoesDialogo.className = "acoes-modal";
    var botaoCancelar = document.createElement("button");
    botaoCancelar.type = "button";
    botaoCancelar.className = "btn-modal-cancelar";
    botaoCancelar.textContent = "Cancelar";
    var botaoConfirmar = document.createElement("button");
    botaoConfirmar.type = "button";
    botaoConfirmar.className = "btn-modal-confirmar";
    botaoConfirmar.textContent = "Sim, excluir";
    acoesDialogo.appendChild(botaoCancelar);
    acoesDialogo.appendChild(botaoConfirmar);
    dialogo.appendChild(tituloDialogo);
    dialogo.appendChild(textoDialogo);
    dialogo.appendChild(acoesDialogo);
    document.body.appendChild(dialogo);

    var formPendente = null;

    formsConfirmar.forEach(function (form) {
      form.addEventListener("submit", function (event) {
        if (form.hasAttribute("data-confirmado")) return;   // já confirmado: deixa enviar
        event.preventDefault();
        formPendente = form;
        tituloDialogo.textContent = form.getAttribute("data-confirmar-titulo") || "Tem certeza?";
        textoDialogo.textContent = form.getAttribute("data-confirmar");
        dialogo.showModal();
      });
    });

    botaoCancelar.addEventListener("click", function () {
      formPendente = null;
      dialogo.close();
    });

    botaoConfirmar.addEventListener("click", function () {
      var form = formPendente;
      formPendente = null;
      dialogo.close();
      if (!form) return;
      form.setAttribute("data-confirmado", "");   // evita pedir a confirmação de novo
      form.requestSubmit();
    });
  }
})();
