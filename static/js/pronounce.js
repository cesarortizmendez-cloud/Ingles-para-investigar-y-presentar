/*
 * Pronunciación con nota de 0 a 100.
 *
 * El navegador escucha al alumno (Web Speech API: Chrome, Edge, Safari) y devuelve lo que entendió.
 * La nota compara esa transcripción con el texto modelo, palabra por palabra:
 *   - palabra igual → 1 punto; homófono (their/there, right/write) → 0,95;
 *   - palabra parecida (form/farm) → crédito parcial según su parecido; palabra que falta → 0;
 *   - palabras de más restan un poco; la confianza del reconocedor ajusta la nota final.
 * Es una medida de INTELIGIBILIDAD: si un reconocedor de inglés entiende lo que dijiste,
 * tu pronunciación es clara. No analiza cada sonido por separado.
 *
 * PronounceScore (puro, sin DOM) también se usa en las pruebas con node.
 */
(function (root) {
  "use strict";

  // ------------------------------------------------------------ normalización
  var ONES = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven",
    "twelve", "thirteen", "fourteen", "fifteen", "sixteen", "seventeen", "eighteen", "nineteen"];
  var TENS = ["", "", "twenty", "thirty", "forty", "fifty", "sixty", "seventy", "eighty", "ninety"];
  var CONTRACTIONS = {
    "i'm": "i am", "you're": "you are", "we're": "we are", "they're": "they are", "he's": "he is",
    "she's": "she is", "it's": "it is", "that's": "that is", "what's": "what is", "there's": "there is",
    "isn't": "is not", "aren't": "are not", "wasn't": "was not", "weren't": "were not", "don't": "do not",
    "doesn't": "does not", "didn't": "did not", "can't": "can not", "cannot": "can not", "won't": "will not",
    "i'll": "i will", "you'll": "you will", "we'll": "we will", "they'll": "they will", "i'd": "i would",
    "you'd": "you would", "let's": "let us", "i've": "i have", "we've": "we have", "they've": "they have",
    "haven't": "have not", "hasn't": "has not", "shouldn't": "should not", "wouldn't": "would not",
    "couldn't": "could not"
  };

  function numberWords(n) {
    n = parseInt(n, 10);
    if (isNaN(n) || n < 0) return "";
    if (n < 20) return ONES[n];
    if (n < 100) return TENS[Math.floor(n / 10)] + (n % 10 ? " " + ONES[n % 10] : "");
    if (n < 1000) return ONES[Math.floor(n / 100)] + " hundred" + (n % 100 ? " " + numberWords(n % 100) : "");
    if (n >= 1900 && n < 2100 && n % 100 !== 0) {             // años: 1984 → nineteen eighty four
      return numberWords(Math.floor(n / 100)) + " " + numberWords(n % 100);
    }
    if (n < 10000) return numberWords(Math.floor(n / 1000)) + " thousand" + (n % 1000 ? " " + numberWords(n % 1000) : "");
    return String(n).split("").map(function (d) { return ONES[+d]; }).join(" ");
  }

  /** Números largos (teléfonos, códigos) se leen dígito a dígito; años y números cortos, como se dicen. */
  function numberToWords(d) {
    var n = parseInt(d, 10);
    var year = d.length === 4 && n >= 1900 && n < 2100;
    if (d.length >= 3 && !year && !(d.length === 3 && n % 100 === 0) && (d.charAt(0) === "0" || d.length >= 3)) {
      return d.split("").map(function (c) { return ONES[+c]; }).join(" ");
    }
    return numberWords(n);
  }

  // Formas equivalentes al hablar (el reconocedor puede escribir cualquiera de las dos).
  var SAME = { "oh": "zero", "okay": "ok", "mr": "mister", "mrs": "missus", "ms": "miss", "dr": "doctor", "st": "street" };

  // Homófonos frecuentes: suenan igual, así que el reconocedor no puede distinguirlos.
  var HOMOPHONES = [
    ["there", "their", "theyre"], ["to", "too", "two"], ["right", "write"], ["hear", "here"], ["know", "no"],
    ["for", "four"], ["by", "buy", "bye"], ["see", "sea"], ["meet", "meat"], ["week", "weak"], ["hour", "our"],
    ["son", "sun"], ["one", "won"], ["eight", "ate"], ["new", "knew"], ["whole", "hole"], ["where", "wear"],
    ["weather", "whether"], ["its", "it"], ["your", "youre"], ["mail", "male"], ["pair", "pear"], ["sale", "sail"],
    ["flour", "flower"], ["piece", "peace"], ["plane", "plain"], ["break", "brake"], ["wait", "weight"],
    ["tail", "tale"], ["data", "dayta"], ["cell", "sell"], ["site", "sight", "cite"], ["role", "roll"],
    ["led", "lead"], ["red", "read"], ["passed", "past"], ["allowed", "aloud"], ["principal", "principle"]
  ];
  var HOMO = {};
  HOMOPHONES.forEach(function (g, i) { g.forEach(function (w) { HOMO[w] = i; }); });

  /** Texto → lista de palabras comparables (minúsculas, sin tildes ni signos, contracciones y números expandidos). */
  function words(text) {
    var t = String(text || "").toLowerCase()
      .replace(/[’‘`´]/g, "'")
      .normalize("NFD").replace(/[̀-ͯ]/g, "")       // Tomás → tomas
      .replace(/(\d+)\s*%/g, "$1 percent")
      .replace(/\$\s*(\d+)/g, "$1 dollars")
      .replace(/(\d)[.,](\d)/g, "$1 point $2")
      .replace(/[-–—/]/g, " ");
    var out = [];
    t.split(/\s+/).forEach(function (w) {
      w = w.replace(/^[^a-z0-9']+|[^a-z0-9']+$/g, "");
      if (!w) return;
      if (CONTRACTIONS[w]) { out.push.apply(out, CONTRACTIONS[w].split(" ")); return; }
      if (/^\d+$/.test(w)) { out.push.apply(out, numberToWords(w).split(" ")); return; }
      if (SAME[w]) w = SAME[w];
      w = w.replace(/'s$/, "s").replace(/'/g, "");             // Linda's → lindas
      if (w) out.push(w);
    });
    return out;
  }

  // ------------------------------------------------------------ parecido entre palabras
  function lev(a, b) {
    var m = a.length, n = b.length, prev = [], cur, i, j;
    for (j = 0; j <= n; j++) prev[j] = j;
    for (i = 1; i <= m; i++) {
      cur = [i];
      for (j = 1; j <= n; j++) {
        cur[j] = Math.min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (a[i - 1] === b[j - 1] ? 0 : 1));
      }
      prev = cur;
    }
    return prev[n];
  }

  /** Crédito de 0 a 1 por haber dicho «said» cuando se esperaba «target». */
  function credit(target, said) {
    if (target === said) return 1;
    if (HOMO[target] !== undefined && HOMO[target] === HOMO[said]) return 0.95;
    var sim = 1 - lev(target, said) / Math.max(target.length, said.length);
    if (sim >= 0.8) return 0.75;
    if (sim >= 0.6) return 0.45;
    return 0;
  }

  /** El reconocedor a veces parte una palabra en dos («goodbye» → «good bye»): se juntan si así se parecen más. */
  function joinSplit(H, T) {
    var out = [];
    for (var j = 0; j < H.length; j++) {
      if (j + 1 < H.length) {
        var joined = H[j] + H[j + 1], merge = false;
        for (var k = 0; k < T.length && !merge; k++) {
          var cj = credit(T[k], joined);
          merge = T[k] !== H[j] && T[k] !== H[j + 1] && cj >= 0.45 &&
                  cj > Math.max(credit(T[k], H[j]), credit(T[k], H[j + 1]));
        }
        if (merge) { out.push(joined); j++; continue; }
      }
      out.push(H[j]);
    }
    return out;
  }

  // ------------------------------------------------------------ alineación y nota
  /**
   * score(textoModelo, loQueSeEntendió, confianza 0–1 opcional) →
   *   {score, accuracy, words: [{w, status: "ok"|"near"|"miss", heard}], extra, heard}
   */
  function score(target, heard, confidence) {
    var T = words(target), H = joinSplit(words(heard), words(target));
    if (!T.length) return { score: 0, accuracy: 0, words: [], extra: 0, heard: heard || "" };
    var n = T.length, m = H.length, i, j;
    var INS = 0.15;                                          // costo de cada palabra de más
    // dp[i][j] = mejor puntaje alineando T[0..i) con H[0..j)
    var dp = [], bt = [];
    for (i = 0; i <= n; i++) { dp[i] = []; bt[i] = []; }
    dp[0][0] = 0;
    for (j = 1; j <= m; j++) { dp[0][j] = dp[0][j - 1] - INS; bt[0][j] = "ins"; }
    for (i = 1; i <= n; i++) {
      dp[i][0] = dp[i - 1][0]; bt[i][0] = "del";
      for (j = 1; j <= m; j++) {
        var best = dp[i - 1][j], how = "del";
        var c = credit(T[i - 1], H[j - 1]);
        if (c > 0 && dp[i - 1][j - 1] + c > best) { best = dp[i - 1][j - 1] + c; how = "match"; }
        if (dp[i][j - 1] - INS > best) { best = dp[i][j - 1] - INS; how = "ins"; }
        dp[i][j] = best; bt[i][j] = how;
      }
    }
    var result = [], extra = 0;
    i = n; j = m;
    while (i > 0 || j > 0) {
      var step = bt[i][j];
      if (step === "match") {
        var cr = credit(T[i - 1], H[j - 1]);
        result.unshift({ w: T[i - 1], status: cr >= 0.9 ? "ok" : "near", heard: H[j - 1], credit: cr });
        i--; j--;
      } else if (step === "del" || j === 0) {
        result.unshift({ w: T[i - 1], status: "miss", heard: "", credit: 0 }); i--;
      } else { extra++; j--; }
    }
    var sum = 0;
    result.forEach(function (r) { sum += r.credit; });
    var accuracy = Math.max(0, (sum - INS * extra) / n);
    var conf = typeof confidence === "number" && confidence > 0 ? Math.min(1, confidence) : null;
    // Con confianza del reconocedor: hasta 15 % de la nota depende de qué tan seguro estuvo.
    var final = conf === null ? accuracy : accuracy * (0.85 + 0.15 * conf);
    return { score: Math.round(Math.max(0, Math.min(1, final)) * 100), accuracy: Math.round(accuracy * 100),
             words: result, extra: extra, heard: heard || "" };
  }

  /** Mejor nota entre las alternativas del reconocedor [{transcript, confidence}, …]. */
  function bestOf(target, alternatives) {
    var best = null;
    (alternatives || []).forEach(function (a) {
      var r = score(target, a.transcript, a.confidence);
      if (!best || r.score > best.score) best = r;
    });
    return best || score(target, "", 0);
  }

  function band(s) {
    if (s >= 90) return { key: "excelente", label: "¡Excelente!", tip: "Se entiende perfecto. Prueba a velocidad normal y sin mirar." };
    if (s >= 75) return { key: "muy-bien", label: "Muy bien", tip: "Se entiende casi todo. Repite las palabras marcadas." };
    if (s >= 60) return { key: "bien", label: "Bien, se entiende", tip: "Escucha el modelo a 0,85× y repite imitando el ritmo." };
    if (s >= 40) return { key: "practica", label: "Sigue practicando", tip: "Escucha primero, repite por partes y luego la oración completa." };
    return { key: "otra-vez", label: "Inténtalo otra vez", tip: "Habla un poco más lento y cerca del micrófono, después de escuchar el modelo." };
  }

  root.PronounceScore = { words: words, score: score, bestOf: bestOf, band: band, credit: credit };
  if (typeof module !== "undefined" && module.exports) module.exports = root.PronounceScore;

  // ------------------------------------------------------------ interfaz (solo en el navegador)
  if (typeof document === "undefined") return;

  var Recognition = root.SpeechRecognition || root.webkitSpeechRecognition;
  var active = null;

  // ---- Palabras del vocabulario que cuentan para el avance (nota ≥ mínimo del alumno, en ⚙️ Ajustes)
  var PRON = null;
  try { var st = document.getElementById("pron-state"); if (st) PRON = JSON.parse(st.textContent); } catch (e) { PRON = null; }
  function csrfToken() {
    var m = document.cookie.match(/(?:^|; )csrftoken=([^;]+)/);
    if (m) return decodeURIComponent(m[1]);
    var i = document.querySelector('input[name="csrfmiddlewaretoken"]');
    return i ? i.value : "";
  }
  function pronStatus(box) {
    var el = box.querySelector("[data-pron-status]");
    if (!el || !PRON) return;
    setTimeout(refreshList, 0);
    var best = PRON.best[box.dataset.text];
    el.hidden = false;
    if (!PRON.on) { el.className = "pron-status small"; el.textContent = "Modo sin micrófono: no se exige."; return; }
    if (best != null && best >= PRON.threshold) {
      el.className = "pron-status small ok";
      el.textContent = "✓ Cuenta para tu avance (mejor " + best + ")";
    } else {
      el.className = "pron-status small todo";
      el.textContent = best != null ? "Tu mejor: " + best + " · necesitas " + PRON.threshold + " para que cuente"
                                    : "Pronúnciala con " + PRON.threshold + " o más para que cuente";
    }
  }
  // Tarjetas listas en verde + contador y botón «siguiente pendiente» (menos búsqueda visual)
  function isDone(text) { return !!(PRON && PRON.on && PRON.best[text] != null && PRON.best[text] >= PRON.threshold); }
  function refreshList() {
    if (!PRON || !PRON.on) return;
    document.querySelectorAll(".wordlist.pron-tracked").forEach(function (ol) {
      var cards = Array.prototype.slice.call(ol.querySelectorAll(".word-card"));
      var done = 0;
      cards.forEach(function (c) {
        var b = c.querySelector("[data-speak][data-chapter]");
        var ok = b && isDone(b.dataset.text);
        c.classList.toggle("is-done", !!ok);
        if (ok) done++;
      });
      var wrap = ol.closest(".wordlist-wrap"), head = wrap && wrap.querySelector("[data-wl-progress]");
      if (!head) return;
      head.querySelector("[data-wl-done]").textContent = done;
      head.querySelector("[data-wl-total]").textContent = cards.length;
      head.querySelector("[data-wl-bar]").style.width = (cards.length ? Math.round(100 * done / cards.length) : 0) + "%";
      var all = done === cards.length && cards.length > 0;
      head.classList.toggle("complete", all);
      head.querySelector("[data-wl-next]").hidden = all;
      head.querySelector("[data-wl-all]").hidden = !all;
    });
  }
  document.addEventListener("click", function (e) {
    var btn = e.target.closest && e.target.closest("[data-wl-next]");
    if (!btn) return;
    var wrap = btn.closest(".wordlist-wrap");
    var next = wrap && wrap.querySelector(".wordlist.pron-tracked .word-card:not(.is-done)");
    if (!next) return;
    document.querySelectorAll(".word-card.is-next").forEach(function (c) { c.classList.remove("is-next"); });
    next.classList.add("is-next");
    next.scrollIntoView({ behavior: "smooth", block: "center" });
    var mic = next.querySelector("[data-speak][data-chapter] [data-speak-start]");
    if (mic) setTimeout(function () { mic.focus({ preventScroll: true }); }, 400);
    setTimeout(function () { next.classList.remove("is-next"); }, 2600);
  });

  function sendScore(box, score) {
    if (!PRON || !box.dataset.chapter) return;
    var prev = PRON.best[box.dataset.text];
    if (prev == null || score > prev) PRON.best[box.dataset.text] = score;
    pronStatus(box);
    var body = new FormData();
    body.append("chapter", box.dataset.chapter); body.append("text", box.dataset.text); body.append("score", String(score));
    fetch(PRON.url, { method: "POST", body: body, credentials: "same-origin", headers: { "X-CSRFToken": csrfToken() } })
      .then(function (r) { return r.json(); })
      .then(function (d) {
        if (!d || !d.ok) return;
        PRON.best[box.dataset.text] = d.best; PRON.threshold = d.threshold; pronStatus(box);
        if (d.required && score >= d.threshold && (prev == null || prev < d.threshold)) {
          var el = box.querySelector("[data-pron-status]");
          if (el) el.textContent = "✓ ¡Sumó a tu avance! (" + d.best + ")";
        }
      })
      .catch(function () { /* sin conexión: se intentará la próxima vez */ });
  }

  function bestKey(text) { return "pron-best:" + text; }
  function getBest(text) { try { return parseInt(localStorage.getItem(bestKey(text)), 10) || null; } catch (e) { return null; } }
  function setBest(text, s) { try { localStorage.setItem(bestKey(text), String(s)); } catch (e) { /* sin almacenamiento */ } }

  function esc(s) { return String(s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); }

  function render(box, r) {
    var out = box.querySelector("[data-speak-result]");
    var b = band(r.score);
    var prev = getBest(box.dataset.text);
    var isBest = !prev || r.score > prev;
    if (isBest) setBest(box.dataset.text, r.score);
    var wordsHtml = display(box.dataset.text, r.words).map(function (x) {
      var title = x.status === "ok" ? "bien" : x.status === "near" ? "se entendió «" + x.heard + "»" : "no se entendió";
      return '<span class="pw pw-' + x.status + '" title="' + esc(title) + '">' + esc(x.w) + "</span>";
    }).join(" ");
    var missed = display(box.dataset.text, r.words).filter(function (x) { return x.status !== "ok"; }).slice(0, 3).map(function (x) { return x.w; });
    out.className = "speak-result band-" + b.key;
    out.innerHTML =
      '<div class="speak-score" role="status"><span class="speak-num">' + r.score + '</span><span class="speak-of">/100</span>' +
      '<span class="speak-band">' + esc(b.label) + "</span>" +
      (isBest && prev ? '<span class="speak-best">¡Nuevo récord!</span>' : prev ? '<span class="speak-best">Mejor: ' + Math.max(prev, r.score) + "</span>" : "") +
      "</div>" +
      '<div class="speak-words" lang="en">' + wordsHtml + "</div>" +
      '<p class="small muted">Se entendió: <em lang="en">«' + esc(r.heard || "…") + "»</em></p>" +
      (missed.length ? '<p class="small">Repite: ' + missed.map(function (w) {
        return '<button type="button" class="speak-word" data-say="' + esc(w) + '">🔊 ' + esc(w) + "</button>";
      }).join(" ") + "</p>" : "") +
      '<p class="small">' + esc(b.tip) + "</p>";
    out.hidden = false;
    out.querySelectorAll("[data-say]").forEach(function (btn) {
      btn.addEventListener("click", function () {
        if (root.AppVoice && AppVoice.supported) AppVoice.speak([{ text: btn.dataset.say, lang: "en-US" }], { rate: 0.85, owner: box });
      });
    });
  }

  /** Vuelve a las palabras originales del texto (con tildes y mayúsculas), con el peor estado de sus partes. */
  function display(text, scored) {
    var rank = { ok: 0, near: 1, miss: 2 }, k = 0;
    return String(text || "").split(/\s+/).filter(Boolean).map(function (tok) {
      var parts = words(tok), status = "ok", heard = [];
      for (var i = 0; i < parts.length && k < scored.length; i++, k++) {
        if (rank[scored[k].status] > rank[status]) status = scored[k].status;
        if (scored[k].heard) heard.push(scored[k].heard);
      }
      return { w: tok.replace(/^[^\wÀ-ÿ'$]+|[^\wÀ-ÿ'%]+$/g, "") || tok, status: parts.length ? status : "ok", heard: heard.join(" ") };
    });
  }

  function message(box, html) {
    var out = box.querySelector("[data-speak-result]");
    out.className = "speak-result band-info";
    out.innerHTML = '<p class="small">' + html + "</p>";
    out.hidden = false;
  }

  function stopActive() {
    if (active) { try { active.rec.abort(); } catch (e) { /* ya detenido */ } active.box.classList.remove("listening"); active = null; }
  }

  function listen(box) {
    if (!Recognition) {
      message(box, "Tu navegador no permite evaluar la pronunciación. Abre la app en <strong>Chrome</strong>, " +
        "<strong>Edge</strong> o <strong>Safari</strong> (iPhone/Mac). Mientras tanto, usa ▶ para escuchar y repetir.");
      return;
    }
    if (active && active.box === box) { active.rec.stop(); return; }   // segundo toque: terminar ya
    stopActive();
    if (root.AppVoice && AppVoice.cancel) AppVoice.cancel();

    var text = box.dataset.text || "";
    var rec = new Recognition();
    rec.lang = "en-US";
    rec.interimResults = false;
    rec.continuous = false;
    rec.maxAlternatives = 5;
    var alternatives = [], gotResult = false;
    var btn = box.querySelector("[data-speak-start]");
    var label = btn.querySelector("[data-speak-label]");
    active = { box: box, rec: rec };
    box.classList.add("listening");
    label.textContent = "Escuchando… habla ahora";

    // Límite de tiempo según el largo del texto (por si el navegador no corta solo).
    var limit = setTimeout(function () { try { rec.stop(); } catch (e) { /* nada */ } }, 4000 + words(text).length * 700);

    rec.onresult = function (e) {
      gotResult = true;
      var res = e.results[0];
      for (var k = 0; k < res.length; k++) alternatives.push({ transcript: res[k].transcript, confidence: res[k].confidence });
    };
    rec.onerror = function (e) {
      gotResult = true;
      var msgs = {
        "not-allowed": "No tengo permiso para usar el micrófono. Actívalo en el candado 🔒 junto a la dirección (o en Ajustes → Safari → Micrófono en iPhone) y vuelve a intentar.",
        "service-not-allowed": "El navegador no permite el reconocimiento de voz aquí. Prueba en Chrome, Edge o Safari.",
        "no-speech": "No te escuché. Toca 🎤 y habla cerca del micrófono.",
        "audio-capture": "No encontré un micrófono. Revisa que esté conectado.",
        "network": "El reconocimiento de voz necesita internet. Revisa tu conexión e inténtalo otra vez.",
        "aborted": ""
      };
      var msg = msgs[e.error] !== undefined ? msgs[e.error] : "No se pudo evaluar (" + esc(e.error) + "). Inténtalo otra vez.";
      if (msg) message(box, msg);
    };
    rec.onend = function () {
      clearTimeout(limit);
      box.classList.remove("listening");
      label.textContent = "Pronunciar";
      if (active && active.rec === rec) active = null;
      if (alternatives.length) { var res = bestOf(text, alternatives); render(box, res); sendScore(box, res.score); }
      else if (!gotResult) message(box, "No te escuché. Toca 🎤 y habla cerca del micrófono.");
    };
    try { rec.start(); } catch (err) { stopActive(); message(box, "No se pudo iniciar el micrófono. Inténtalo otra vez."); }
  }

  function init() {
    document.querySelectorAll("[data-speak]").forEach(function (box) {
      var btn = box.querySelector("[data-speak-start]");
      if (!btn || btn.dataset.ready) return;
      btn.dataset.ready = "1";
      if (!Recognition) box.classList.add("speak-unsupported");
      var prev = getBest(box.dataset.text);
      if (prev !== null) {
        var tag = box.querySelector("[data-speak-best]");
        if (tag) { tag.textContent = "Mejor: " + prev; tag.hidden = false; }
      }
      btn.addEventListener("click", function () { listen(box); });
      if (box.dataset.chapter) pronStatus(box);
    });
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})(typeof window !== "undefined" ? window : globalThis);
