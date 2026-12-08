/* Ejercicios de completar (cloze): se responden sin recargar la página.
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
  document.querySelectorAll('form.activity-form[data-type="cloze"]').forEach(function (form) {
    if (form.closest("[data-rv]")) return;                    // el repaso tiene su propio flujo
    var art = form.closest("article.activity");
    var gapsBox = form.querySelector("[data-cloze-gaps]");
    if (!art || !gapsBox) return;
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
      h.textContent = data.correct ? "¡Todo correcto! (intento n.º " + data.attempt + ")"
        : wrong + (wrong === 1 ? " espacio por corregir" : " espacios por corregir") + " · intento n.º " + data.attempt;
      box.appendChild(h);
      if (data.feedback && data.feedback.length) {
        var ul = document.createElement("ul");
        ul.className = "feedback";
        data.feedback.forEach(function (f) { var li = document.createElement("li"); li.textContent = f; ul.appendChild(li); });
        box.appendChild(ul);
        var p = document.createElement("p");
        p.className = "small muted";
        p.textContent = "Corrige los espacios con ✗ y vuelve a comprobar: los que tienen ✓ quedan guardados.";
        box.appendChild(p);
      }
      if (data.correct) {
        art.classList.add("is-complete");
        gapsBox.classList.add("cloze-done");
        gapsBox.querySelectorAll("input").forEach(function (i) { i.readOnly = true; });
        var done = art.querySelector("[data-cloze-done]");
        if (done) {
          done.querySelector("[data-cloze-first]").textContent = data.first_pct;
          done.querySelector("[data-cloze-tries]").textContent = data.tries;
          done.hidden = false;
        }
        btn.hidden = true;
        box.scrollIntoView({ behavior: "smooth", block: "nearest" });
      } else {
        var firstBad = gapsBox.querySelector(".gap-bad input");
        if (firstBad) firstBad.focus();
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
