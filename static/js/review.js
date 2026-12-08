/* Repaso de Vozly: una tarjeta a la vez, sin recargar la página.
   1) Responder escribiendo o diciendo la respuesta (🎤). Pistas graduales (cuentan como ayuda).
   2) La pregunta se queda en pantalla y debajo aparece la explicación (review/teach.py).
   3) Si fallaste: escribir una vez la forma correcta. 4) Decir la frase en voz alta y comparar.
   5) Siguiente → … → resumen final. */
(function () {
  "use strict";
  var root = document.querySelector("[data-rv]");
  if (!root) return;
  var cards = Array.prototype.slice.call(root.querySelectorAll("[data-rv-card]"));
  if (!cards.length) return;
  var summary = root.querySelector("[data-rv-summary]");
  var pos = document.querySelector("[data-rv-pos]"), bar = document.querySelector("[data-rv-bar]");
  var okEl = document.querySelector("[data-rv-ok]"), badEl = document.querySelector("[data-rv-bad]");
  var idx = 0, nOk = 0, nBad = 0, nHelped = 0;
  var SR = window.SpeechRecognition || window.webkitSpeechRecognition;

  function csrf(form) {
    var i = form.querySelector('input[name="csrfmiddlewaretoken"]');
    return i ? i.value : "";
  }
  function norm(s) {
    return (s || "").toLowerCase().replace(/[’`]/g, "'").replace(/[^a-z0-9'\s]/g, " ").replace(/\s+/g, " ").trim();
  }

  // ------------------------------------------------------------ navegación
  function progress() {
    pos.textContent = String(Math.min(idx + 1, cards.length));
    bar.style.width = Math.round(100 * (nOk + nBad) / cards.length) + "%";
    okEl.textContent = nOk; badEl.textContent = nBad;
  }
  function show(i) {
    cards.forEach(function (c, k) { c.hidden = k !== i; });
    idx = i; progress();
    var card = cards[i];
    card.scrollIntoView({ behavior: "smooth", block: "start" });
    var first = card.querySelector("input[type=text]:not([disabled]), textarea:not([disabled]), input[type=radio]:not([disabled])");
    if (first) setTimeout(function () { try { first.focus({ preventScroll: true }); } catch (e) { first.focus(); } }, 350);
  }
  function finish() {
    cards.forEach(function (c) { c.hidden = true; });
    if (summary) {
      summary.hidden = false;
      var total = nOk + nBad;
      summary.querySelector("[data-rv-sum-line]").textContent =
        "Respondiste " + total + " tarjeta" + (total === 1 ? "" : "s") + ": " + nOk + " correcta" + (nOk === 1 ? "" : "s") +
        (nHelped ? " (" + nHelped + " con pista)" : "") + " y " + nBad + " por reforzar.";
      summary.scrollIntoView({ behavior: "smooth", block: "start" });
    }
    bar.style.width = "100%";
  }

  // ------------------------------------------------------------ voz
  function listen(text) {
    if (!text) return;
    if (window.AppVoice && window.AppVoice.supported) window.AppVoice.speak([{ text: text, lang: "en-US" }], { owner: "repaso" });
    else if (window.speechSynthesis) { var u = new SpeechSynthesisUtterance(text); u.lang = "en-US"; window.speechSynthesis.speak(u); }
  }
  function recognize(onText, onState) {
    if (!SR) { onState("no-sr"); return; }
    if (window.AppVoice) window.AppVoice.cancel();
    var r = new SR();
    r.lang = "en-US"; r.interimResults = false; r.maxAlternatives = 3; r.continuous = false;
    var got = false;
    r.onresult = function (e) {
      got = true;
      var alts = [];
      for (var i = 0; i < e.results[0].length; i++) alts.push(e.results[0][i].transcript);
      onText(alts);
    };
    r.onerror = function (e) { onState(e.error === "not-allowed" || e.error === "service-not-allowed" ? "denied" : "error"); };
    r.onend = function () { onState(got ? "done" : "nothing"); };
    try { r.start(); onState("listening"); } catch (err) { onState("error"); }
  }
  var MSG = {
    "no-sr": "Tu navegador no reconoce voz. Usa Chrome o Edge en el computador, o Safari/Chrome en el celular.",
    "denied": "Permite el uso del micrófono para este sitio y vuelve a intentarlo.",
    "error": "No se pudo usar el micrófono. Revisa que no lo esté usando otra aplicación.",
    "nothing": "No se escuchó nada. Pulsa de nuevo y habla cerca del micrófono."
  };

  // Compara lo dicho con la frase: palabras acertadas en verde, faltantes en rojo (subsecuencia común más larga).
  function compare(target, said) {
    var T = norm(target).split(" "), S = norm(said).split(" ");
    var n = T.length, m = S.length, dp = [];
    for (var i = 0; i <= n; i++) { dp.push(new Array(m + 1).fill(0)); }
    for (i = n - 1; i >= 0; i--) for (var j = m - 1; j >= 0; j--)
      dp[i][j] = T[i] === S[j] ? dp[i + 1][j + 1] + 1 : Math.max(dp[i + 1][j], dp[i][j + 1]);
    var hit = new Array(n).fill(false); i = 0; j = 0;
    while (i < n && j < m) {
      if (T[i] === S[j]) { hit[i] = true; i++; j++; }
      else if (dp[i + 1][j] >= dp[i][j + 1]) i++; else j++;
    }
    var words = target.split(/\s+/), html = [], k = 0, good = 0;
    words.forEach(function (w) {
      var key = norm(w);
      if (!key) { html.push(w); return; }
      var ok = hit[k]; k++;
      if (ok) good++;
      var span = document.createElement("span");
      span.className = ok ? "w-ok" : "w-miss";
      span.textContent = w;
      html.push(span.outerHTML);
    });
    return { pct: k ? Math.round(100 * good / k) : 0, html: html.join(" ") };
  }

  // ------------------------------------------------------------ cada tarjeta
  cards.forEach(function (card, cardIndex) {
    var fbBox = card.querySelector("[data-rv-feedback]");
    var after = card.querySelector("[data-rv-after]");
    var form = card.querySelector("form[data-rv-form]") || card.querySelector("form.activity-form");
    if (!form) return;
    var answered = false;

    // Pistas graduales (solo expresiones)
    var hintBtn = card.querySelector("[data-rv-hint]"), hintOut = card.querySelector("[data-rv-hint-out]"), level = 0;
    if (hintBtn) {
      hintBtn.addEventListener("click", function () {
        var f = hintBtn.dataset.form || "", h = form.querySelector("[data-helped]");
        if (h) h.value = "1";
        level++;
        var words = f.split(/\s+/);
        if (level === 1) {
          hintOut.textContent = "Pista 1: " + (words.length > 1 ? words.length + " palabras, " : "") + f.replace(/\s/g, "").length +
            " letras; empieza por «" + f.charAt(0) + "».";
        } else {
          hintOut.textContent = "Pista 2: " + words.map(function (w) {
            return w.charAt(0) + w.slice(1).replace(/[A-Za-z]/g, "_");
          }).join("  ");
          hintBtn.disabled = true;
        }
      });
    }

    // Decir la respuesta con la voz (solo expresiones)
    var dictate = card.querySelector("[data-rv-dictate]"), input = card.querySelector("[data-rv-input]");
    if (dictate && input) {
      dictate.addEventListener("click", function () {
        recognize(function (alts) {
          var f = norm(hintBtn ? hintBtn.dataset.form : "");
          var best = alts.filter(function (a) { return norm(a).indexOf(f) !== -1 && f; })[0] || alts[0];
          // si dijo la oración completa, quedarse con la parte de la expresión
          if (f && norm(best).indexOf(f) !== -1 && norm(best) !== f) best = hintBtn.dataset.form;
          input.value = best;
          hintOut.textContent = "Escuché: «" + alts[0] + "».";
          form.requestSubmit ? form.requestSubmit() : form.dispatchEvent(new Event("submit", { cancelable: true }));
        }, function (state) {
          dictate.classList.toggle("on", state === "listening");
          if (state === "listening") hintOut.textContent = "Te escucho… di la expresión en inglés.";
          else if (MSG[state]) hintOut.textContent = MSG[state];
        });
      });
    }

    form.addEventListener("submit", function (ev) {
      ev.preventDefault();
      if (answered) return;
      setTimeout(send, 0);   // deja que app.js complete tiempo y ayudas antes de leer el formulario
    });

    function send() {
      var btns = form.querySelectorAll("button[type=submit]");
      btns.forEach(function (b) { b.disabled = true; });
      fetch(card.dataset.url, {
        method: "POST", body: new FormData(form), credentials: "same-origin",
        headers: { "X-CSRFToken": csrf(form), "X-Requested-With": "fetch" }
      }).then(function (r) { return r.json(); }).then(function (data) {
        if (!data.ok) {
          btns.forEach(function (b) { b.disabled = false; });
          fbBox.innerHTML = "";
          var p = document.createElement("p"); p.className = "notice"; p.textContent = data.message;
          fbBox.appendChild(p);
          return;
        }
        answered = true;
        if (data.correct) { nOk++; if (data.helped) nHelped++; } else nBad++;
        progress();
        form.querySelectorAll("input, textarea, select, button").forEach(function (el) { el.disabled = true; });
        form.classList.add("rv-done");
        card.classList.add(data.correct ? "rv-ok" : "rv-bad");
        fbBox.innerHTML = data.html;
        setupAfter(data);
      }).catch(function () {
        btns.forEach(function (b) { b.disabled = false; });
        fbBox.innerHTML = '<p class="notice">No se pudo enviar (¿sin conexión?). Inténtalo de nuevo.</p>';
      });
    }

    function setupAfter(data) {
      after.hidden = false;
      var next = after.querySelector("[data-rv-next]");
      // Copiar una vez la forma correcta
      var copyBox = after.querySelector("[data-rv-copy]");
      if (data.copy) {
        copyBox.hidden = false;
        next.disabled = true;
        var ci = copyBox.querySelector("[data-rv-copy-input]"), cok = copyBox.querySelector("[data-rv-copy-ok]");
        var cmsg = copyBox.querySelector("[data-rv-copy-msg]"), target = norm(data.copy);
        copyBox.querySelector("[data-rv-copy-target]").textContent = data.copy;
        ci.placeholder = "Escribe: " + data.copy;
        ci.addEventListener("input", function () {
          var v = norm(ci.value);
          // vale la expresión sola o una oración que la contenga completa
          var good = v === target || (" " + v + " ").indexOf(" " + target + " ") !== -1;
          cok.hidden = !good; ci.classList.toggle("ok", good); cmsg.classList.toggle("ok", good);
          if (good) {
            cmsg.textContent = "¡Bien! Ya puedes seguir.";
            next.disabled = false; ci.disabled = true; next.focus();
          } else if (v.length >= target.length) {
            var tw = target.split(" "), vw = v.split(" ");
            var missing = tw.filter(function (w) { return vw.indexOf(w) === -1; });
            cmsg.textContent = missing.length ? "Aún no coincide: falta «" + missing.join(" ") + "». Copia exactamente lo que está arriba."
                                              : "Aún no coincide: revisa el orden y la ortografía.";
          } else {
            cmsg.textContent = "";
          }
        });
        copyBox.querySelector("[data-rv-copy-skip]").addEventListener("click", function () {
          next.disabled = false; ci.disabled = true; cmsg.textContent = "Paso omitido."; next.focus();
        });
        setTimeout(function () { ci.focus(); }, 200);
      }
      // Decir la frase en voz alta
      var sayBox = after.querySelector("[data-rv-say]");
      if (data.say) {
        sayBox.hidden = false;
        var txt = sayBox.querySelector("[data-rv-say-text]"), res = sayBox.querySelector("[data-rv-say-result]");
        txt.textContent = data.say;
        sayBox.querySelector("[data-rv-listen]").addEventListener("click", function () { listen(data.say); });
        var speakBtn = sayBox.querySelector("[data-rv-speak]");
        if (!SR) { speakBtn.disabled = true; res.textContent = MSG["no-sr"]; }
        speakBtn.addEventListener("click", function () {
          recognize(function (alts) {
            var best = alts.map(function (a) { return compare(data.say, a); }).sort(function (a, b) { return b.pct - a.pct; })[0];
            txt.innerHTML = best.html;
            res.className = "rv-say-result " + (best.pct >= 85 ? "ok" : best.pct >= 60 ? "mid" : "low");
            res.textContent = (best.pct >= 85 ? "¡Muy bien! " : best.pct >= 60 ? "Bien, casi. " : "Inténtalo otra vez. ") +
              "Se entendió el " + best.pct + " % de las palabras." +
              (best.pct < 85 ? " Escucha la frase y repite las palabras en rojo." : "") +
              " (Escuché: «" + alts[0] + "»)";
          }, function (state) {
            speakBtn.classList.toggle("on", state === "listening");
            if (state === "listening") { txt.textContent = data.say; res.className = "rv-say-result"; res.textContent = "Te escucho… di la frase completa."; }
            else if (MSG[state]) res.textContent = MSG[state];
          });
        });
      }
      next.addEventListener("click", function () {
        if (window.AppVoice) window.AppVoice.cancel();
        if (cardIndex + 1 < cards.length) show(cardIndex + 1); else finish();
      });
      if (!data.copy) setTimeout(function () { next.focus({ preventScroll: true }); }, 150);
    }
  });

  progress();
})();
