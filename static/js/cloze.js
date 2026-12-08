/* Ejercicios con respuesta cerrada (completar, escribir en inglés, dictado, alternativas, números) y escritura libre:
   se responden sin recargar la página.
   - Cada espacio correcto queda fijo con ✓ verde; los errores conservan lo escrito y llevan ✗ roja en la esquina.
   - Intentos ilimitados: se corrige lo marcado con ✗ y se vuelve a comprobar.
   - Al acertar todo, el ejercicio queda en verde con el puntaje del primer intento (el que cuenta para el avance).
   - Los comentarios listan cada error con lo que escribiste y qué significa la palabra que va. */
(function () {
  "use strict";
  function csrf(form) {
    var i = form.querySelector('input[name="csrfmiddlewaretoken"]');
    return i ? i.value : "";
  }
  document.querySelectorAll("article.activity[data-instant] form.activity-form").forEach(function (form) {
    if (form.closest("[data-rv]")) return;                    // el repaso tiene su propio flujo
    var art = form.closest("article.activity");
    var gapsBox = form.querySelector("[data-cloze-gaps]") || document.createElement("div");
    var type = form.dataset.type;
    if (!art) return;
    // al cambiar la respuesta se quita la marca roja
    form.querySelectorAll(".answer-input, .num input, .opt input").forEach(function (inp) {
      inp.addEventListener("input", function () { art.classList.remove("is-wrong"); });
      inp.addEventListener("change", function () {
        art.classList.remove("is-wrong");
        form.querySelectorAll(".opt").forEach(function (o) { o.classList.remove("opt-bad"); });
      });
    });
    var btn = form.querySelector('button[type="submit"]');

    // Al corregir un espacio con ✗ se quita la marca para indicar que cambió
    gapsBox.querySelectorAll(".gap input").forEach(function (inp) {
      inp.addEventListener("input", function () { inp.closest(".gap").classList.remove("gap-bad"); });
    });

    function resultBox() {
      var box = art.querySelector("section.result");
      if (!box) {
        box = document.createElement("section");
        box.setAttribute("aria-live", "polite");
        art.appendChild(box);
      }
      return box;
    }

    function show(data) {
      Object.keys(data.gaps || {}).forEach(function (k) {
        var lab = gapsBox.querySelector('.gap[data-gap="' + k + '"]');
        if (!lab) return;
        var ok = data.gaps[k] === true, inp = lab.querySelector("input");
        lab.classList.toggle("gap-ok", ok);
        lab.classList.toggle("gap-bad", !ok);
        if (ok) inp.readOnly = true;
      });
      var box = resultBox();
      box.className = "result cloze-result " + (data.correct ? "status-ok" : "status-bad");
      box.replaceChildren();
      var h = document.createElement("h4");
      var wrong = Object.keys(data.gaps || {}).filter(function (k) { return data.gaps[k] !== true; }).length;
      h.textContent = data.correct ? "¡Correcto! (intento n.º " + data.attempt + ")"
        : type === "cloze" ? wrong + (wrong === 1 ? " espacio por corregir" : " espacios por corregir") + " · intento n.º " + data.attempt
        : "✗ Aún no · intento n.º " + data.attempt;
      box.appendChild(h);
      if (type === "open_text") {
        if (data.correct) h.textContent = "¡Cumple todos los requisitos! (intento n.º " + data.attempt + ")";
        var wrap = document.createElement("div");
        wrap.innerHTML = data.review_html || "";              // HTML generado y escapado por el servidor
        box.appendChild(wrap);
      } else if (data.feedback && data.feedback.length) {
        var ul = document.createElement("ul");
        ul.className = "feedback";
        data.feedback.forEach(function (f) { var li = document.createElement("li"); li.textContent = f; ul.appendChild(li); });
        box.appendChild(ul);
        var p = document.createElement("p");
        p.className = "small muted";
        p.textContent = data.correct ? "" : type === "cloze"
          ? "Corrige los espacios con ✗ y vuelve a comprobar: los que tienen ✓ quedan guardados."
          : "Corrige tu respuesta y vuelve a comprobar: puedes intentarlo las veces que quieras.";
        box.appendChild(p);
      }
      art.classList.toggle("is-wrong", !data.correct);
      if (type === "choice") {
        var picked = form.querySelector('.opt input:checked');
        form.querySelectorAll(".opt").forEach(function (o) { o.classList.remove("opt-ok", "opt-bad"); });
        if (picked) picked.closest(".opt").classList.add(data.correct ? "opt-ok" : "opt-bad");
      }
      if (data.correct) {
        art.classList.add("is-complete");
        form.querySelectorAll(".answer-input, .num input").forEach(function (i) { i.readOnly = true; });
        var how = form.querySelector(".wr-howto"); if (how) how.hidden = true;
        form.querySelectorAll(".opt input").forEach(function (i) { i.disabled = true; });
        gapsBox.classList.add("cloze-done");
        gapsBox.querySelectorAll("input").forEach(function (i) { i.readOnly = true; });
        var done = art.querySelector("[data-cloze-done]");
        if (done) {
          done.querySelector("[data-cloze-first]").textContent = data.first_pct;
          done.querySelector("[data-cloze-tries]").textContent = data.tries + " intento" + (data.tries === 1 ? "" : "s");
          done.hidden = false;
        }
        btn.hidden = true;
        box.scrollIntoView({ behavior: "smooth", block: "nearest" });
      } else {
        var firstBad = gapsBox.querySelector(".gap-bad input") || form.querySelector(".answer-input");
        if (type === "open_text") { box.scrollIntoView({ behavior: "smooth", block: "nearest" }); }
        else if (firstBad) { firstBad.focus(); if (firstBad.select) firstBad.select(); }
      }
      var tag = art.querySelector(".activity-head .muted.small");
      if (tag) tag.textContent = data.tries + " intento" + (data.tries === 1 ? "" : "s");
    }

    form.addEventListener("submit", function (ev) {
      ev.preventDefault();
      setTimeout(function () {                                 // app.js completa tiempo y ayudas antes
        btn.disabled = true;
        fetch(form.action, {
          method: "POST", body: new FormData(form), credentials: "same-origin",
          headers: { "X-CSRFToken": csrf(form), "X-Requested-With": "fetch" }
        }).then(function (r) { return r.json(); }).then(function (data) {
          btn.disabled = false;
          if (!data.ok) {
            var box = resultBox(); box.className = "result"; box.replaceChildren();
            var p = document.createElement("p"); p.className = "notice"; p.textContent = data.message; box.appendChild(p);
            return;
          }
          show(data);
        }).catch(function () {
          btn.disabled = false;
          form.submit();                                     // sin JS de red: envío normal
        });
      }, 0);
    });
  });
})();
