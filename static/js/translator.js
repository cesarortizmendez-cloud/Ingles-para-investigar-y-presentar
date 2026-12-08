/* Traductor de Vozly: ventana flotante que acompaña al estudiante en todas las páginas.

- Inglés ⇄ español, con detección automática del idioma.
- Motor 1: el traductor integrado de Chrome (en el equipo, privado), si ya está listo.
- Motor 2: MyMemory (servicio gratuito en línea). Textos largos se envían por partes de ≤ 450 caracteres.
- Botones para escuchar el texto original y la traducción (voz de la app, AppVoice), copiar y abrir en Google.
- Selecciona un texto de la página y aparece «Traducir» junto a la selección.
- Se recuerda abierto/minimizado, posición, texto, traducción e historial (localStorage) al cambiar de página.
- Atajo: Alt+T abre o cierra el traductor.
*/
(function () {
  "use strict";

  var KEY = "vozly-traductor";
  var MAX = 3000;
  var root = document.querySelector("[data-trx]");
  var openBtn = document.querySelector("[data-trx-open]");
  if (!root || !openBtn) return;

  // ------------------------------------------------------------------ estado
  var st = { open: false, min: false, x: null, y: null, dir: "auto", src: "", out: "", outLang: "es", rate: 0.9, hist: [] };
  try { Object.assign(st, JSON.parse(localStorage.getItem(KEY) || "{}")); } catch (e) { /* sin almacenamiento */ }
  function save() {
    try { localStorage.setItem(KEY, JSON.stringify(st)); } catch (e) { /* sin almacenamiento */ }
  }

  var $ = function (sel) { return root.querySelector(sel); };
  var head = $("[data-trx-head]"), dirSel = $("[data-trx-dir]"), src = $("[data-trx-src]"), out = $("[data-trx-out]");
  var count = $("[data-trx-count]"), status = $("[data-trx-status]"), engineNote = $("[data-trx-engine]");
  var speed = $("[data-trx-rate]"), hist = $("[data-trx-hist]"), gLink = $("[data-trx-google]");
  var email = root.dataset.email || "";

  // ------------------------------------------------------------------ idioma
  var ES_HINT = /[ñáéíóú¿¡]/i;
  var ES_WORDS = /\b(que|de|el|la|los|las|y|es|por|para|con|una|un|del|en|se|no|lo|como|pero|más|muy|yo|tú|está|estoy|tengo|hola|gracias)\b/gi;
  var EN_WORDS = /\b(the|and|is|are|you|to|of|it|i|that|with|this|was|have|has|for|on|be|not|what|how|hello|thanks|my|your|do|does)\b/gi;
  function detect(text) {
    if (ES_HINT.test(text)) return "es";
    var es = (text.match(ES_WORDS) || []).length, en = (text.match(EN_WORDS) || []).length;
    return es > en ? "es" : "en";
  }
  function pair(text) {
    if (st.dir === "en-es") return ["en", "es"];
    if (st.dir === "es-en") return ["es", "en"];
    var s = detect(text);
    return [s, s === "en" ? "es" : "en"];
  }
  var NAME = { en: "inglés", es: "español" };
  var VOICE = { en: "en-US", es: "es-CL" };

  // ------------------------------------------------------------------ motores
  function timeout(p, ms) {
    return Promise.race([p, new Promise(function (_, rej) { setTimeout(function () { rej(new Error("timeout")); }, ms); })]);
  }

  var chromeCache = {};
  function viaChrome(text, s, t) {
    if (typeof self.Translator === "undefined") return Promise.resolve(null);
    var k = s + ">" + t;
    var ready = chromeCache[k];
    if (!ready) {
      ready = timeout(self.Translator.availability({ sourceLanguage: s, targetLanguage: t }), 2500).then(function (a) {
        if (a !== "available") return null;                 // no descargamos modelos sin preguntar
        return timeout(self.Translator.create({ sourceLanguage: s, targetLanguage: t }), 6000);
      }).catch(function () { return null; });
      chromeCache[k] = ready;
    }
    return ready.then(function (tr) {
      if (!tr) return null;
      return timeout(tr.translate(text), 20000).catch(function () { return null; });
    });
  }

  function decode(html) {
    var ta = document.createElement("textarea");
    ta.innerHTML = html;
    return ta.value;
  }

  function chunks(text) {
    // Corta por oraciones sin pasar de 450 caracteres (límite de MyMemory: 500 bytes).
    var parts = text.match(/[^.!?…]+[.!?…]*["')\]]*\s*/g) || [text], outp = [], cur = "";
    parts.forEach(function (p) {
      while (p.length > 450) { outp.push(p.slice(0, 450)); p = p.slice(450); }
      if ((cur + p).length > 450) { if (cur.trim()) outp.push(cur); cur = p; } else { cur += p; }
    });
    if (cur.trim()) outp.push(cur);
    return outp;
  }

  function mmOne(q, s, t) {
    var url = "https://api.mymemory.translated.net/get?q=" + encodeURIComponent(q.trim()) + "&langpair=" + s + "|" + t +
      (email ? "&de=" + encodeURIComponent(email) : "");
    return timeout(fetch(url), 15000).then(function (r) { return r.json(); }).then(function (j) {
      if (j && j.quotaFinished) throw new Error("cuota");
      if (!j || String(j.responseStatus) !== "200" || !j.responseData) throw new Error("servicio");
      return decode(j.responseData.translatedText || "");
    });
  }

  function viaMyMemory(text, s, t) {
    var lines = text.split(/\n/);
    var jobs = [];
    lines.forEach(function (line, i) {
      if (!line.trim()) { jobs.push(Promise.resolve("")); return; }
      jobs.push(chunks(line).reduce(function (acc, c) {
        return acc.then(function (done) { return mmOne(c, s, t).then(function (r) { return done.concat(r); }); });
      }, Promise.resolve([])).then(function (rs) { return rs.join(" ").replace(/\s+/g, " ").trim(); }));
    });
    return Promise.all(jobs).then(function (rs) { return rs.join("\n"); });
  }

  // ------------------------------------------------------------------ traducir
  var busy = 0;
  function setStatus(msg, kind) {
    status.textContent = msg || "";
    status.className = "trx-status" + (kind ? " " + kind : "");
  }

  function googleUrl(text, s, t) {
    return "https://translate.google.com/?sl=" + s + "&tl=" + t + "&op=translate&text=" + encodeURIComponent(text.slice(0, 4000));
  }

  function translate() {
    var text = src.value.trim();
    if (!text) { setStatus("Escribe o pega un texto para traducir."); src.focus(); return; }
    var p = pair(text), s = p[0], t = p[1];
    var my = ++busy;
    setStatus((st.dir === "auto" ? "Detectado: " + NAME[s] + ". " : "") + "Traduciendo…", "wait");
    root.classList.add("busy");
    gLink.href = googleUrl(text, s, t);
    viaChrome(text, s, t).then(function (r) {
      if (r) return { text: r, engine: "Traductor de Chrome (en tu equipo)" };
      return viaMyMemory(text, s, t).then(function (r2) { return { text: r2, engine: "MyMemory (servicio gratuito en línea)" }; });
    }).then(function (res) {
      if (my !== busy) return;
      showResult(res.text, t);
      engineNote.textContent = "Traducción automática: " + res.engine + ". Puede tener errores.";
      setStatus(NAME[s].charAt(0).toUpperCase() + NAME[s].slice(1) + " → " + NAME[t], "ok");
      st.src = src.value; st.out = res.text; st.outLang = t;
      st.hist = [{ s: text.slice(0, 400), t: res.text.slice(0, 400), l: s + ">" + t }]
        .concat(st.hist.filter(function (h) { return h.s !== text.slice(0, 400); })).slice(0, 12);
      save(); drawHist();
    }).catch(function (e) {
      if (my !== busy) return;
      var why = String(e && e.message) === "cuota"
        ? "Se alcanzó el límite diario del servicio gratuito."
        : "No se pudo traducir (revisa tu conexión).";
      setStatus(why + " Usa «Abrir en Google Traductor».", "err");
    }).then(function () { if (my === busy) root.classList.remove("busy"); });
  }

  function showResult(text, lang) {
    out.textContent = text;
    out.lang = lang;
    out.classList.toggle("empty", !text);
  }

  // ------------------------------------------------------------------ voz
  function speak(text, lang) {
    if (!text) return;
    var rate = parseFloat(speed.value) || 0.9;
    if (window.AppVoice && window.AppVoice.supported) {
      window.AppVoice.speak([{ text: text, lang: VOICE[lang] }], { owner: "traductor", rate: rate, enRate: 1 });
    } else if (window.speechSynthesis) {
      window.speechSynthesis.cancel();
      var u = new SpeechSynthesisUtterance(text);
      u.lang = VOICE[lang]; u.rate = rate;
      window.speechSynthesis.speak(u);
    } else {
      setStatus("Tu navegador no puede leer en voz alta.", "err");
    }
  }
  function stopVoice() {
    if (window.AppVoice) window.AppVoice.cancel();
    else if (window.speechSynthesis) window.speechSynthesis.cancel();
  }

  // ------------------------------------------------------------------ historial
  function drawHist() {
    hist.replaceChildren();
    if (!st.hist.length) {
      var li0 = document.createElement("li");
      li0.className = "muted";
      li0.textContent = "Aún no hay traducciones.";
      hist.appendChild(li0);
      return;
    }
    st.hist.forEach(function (h) {
      var li = document.createElement("li");
      var b = document.createElement("button");
      b.type = "button";
      b.className = "trx-hist-item";
      var a = document.createElement("span"); a.className = "trx-h-src"; a.textContent = h.s;
      var c = document.createElement("span"); c.className = "trx-h-out"; c.textContent = h.t;
      b.append(a, c);
      b.addEventListener("click", function () {
        src.value = h.s; showResult(h.t, h.l.split(">")[1]);
        st.src = h.s; st.out = h.t; st.outLang = h.l.split(">")[1]; save(); updateCount();
      });
      li.appendChild(b);
      hist.appendChild(li);
    });
  }

  // ------------------------------------------------------------------ ventana
  function place() {
    if (window.innerWidth < 700 || st.x == null) { root.style.left = ""; root.style.top = ""; return; }
    var w = root.offsetWidth || 400, h = root.offsetHeight || 300;
    var x = Math.min(Math.max(8, st.x), window.innerWidth - w - 8);
    var y = Math.min(Math.max(70, st.y), Math.max(70, window.innerHeight - Math.min(h, 120)));
    root.style.left = x + "px"; root.style.top = y + "px"; root.style.right = "auto"; root.style.bottom = "auto";
  }
  function show(open) {
    st.open = open; save();
    root.hidden = !open;
    openBtn.setAttribute("aria-expanded", open ? "true" : "false");
    if (open) { root.classList.toggle("min", !!st.min); place(); if (!st.min) src.focus({ preventScroll: true }); }
    else stopVoice();
  }
  function minimize(m) { st.min = m; save(); root.classList.toggle("min", m); $("[data-trx-min]").setAttribute("aria-expanded", m ? "false" : "true"); }

  // Arrastrar por la barra de título (computador)
  (function () {
    var sx, sy, ox, oy, drag = false;
    head.addEventListener("pointerdown", function (e) {
      if (window.innerWidth < 700 || e.target.closest("button")) return;
      drag = true; head.setPointerCapture(e.pointerId);
      var r = root.getBoundingClientRect();
      sx = e.clientX; sy = e.clientY; ox = r.left; oy = r.top;
      root.classList.add("dragging");
    });
    head.addEventListener("pointermove", function (e) {
      if (!drag) return;
      st.x = ox + e.clientX - sx; st.y = oy + e.clientY - sy; place();
    });
    function end() { if (!drag) return; drag = false; root.classList.remove("dragging"); save(); }
    head.addEventListener("pointerup", end);
    head.addEventListener("pointercancel", end);
    window.addEventListener("resize", place);
  })();

  function updateCount() { count.textContent = src.value.length + " / " + MAX; }

  // ------------------------------------------------------------------ eventos
  openBtn.addEventListener("click", function () { if (root.hidden) { st.min = false; show(true); minimize(false); } else show(false); });
  $("[data-trx-close]").addEventListener("click", function () { show(false); openBtn.focus(); });
  $("[data-trx-min]").addEventListener("click", function () { minimize(!st.min); });
  $("[data-trx-go]").addEventListener("click", translate);
  $("[data-trx-swap]").addEventListener("click", function () {
    var cur = pair(src.value || "a");
    st.dir = cur[0] === "en" ? "es-en" : "en-es";
    dirSel.value = st.dir;
    if (out.textContent) { var o = out.textContent; src.value = o; showResult("", ""); st.src = o; st.out = ""; updateCount(); }
    save();
  });
  dirSel.addEventListener("change", function () { st.dir = dirSel.value; save(); });
  $("[data-trx-clear]").addEventListener("click", function () {
    src.value = ""; showResult("", ""); st.src = ""; st.out = ""; save(); updateCount(); setStatus(""); src.focus();
  });
  $("[data-trx-say-src]").addEventListener("click", function () { var t = src.value.trim(); speak(t, pair(t)[0]); });
  $("[data-trx-say-out]").addEventListener("click", function () { speak(out.textContent, out.lang || st.outLang || "es"); });
  $("[data-trx-stop]").addEventListener("click", stopVoice);
  speed.addEventListener("change", function () { st.rate = parseFloat(speed.value) || 0.9; save(); });
  $("[data-trx-copy]").addEventListener("click", function () {
    var t = out.textContent;
    if (!t) return;
    (navigator.clipboard ? navigator.clipboard.writeText(t) : Promise.reject()).then(function () {
      setStatus("Traducción copiada.", "ok");
    }).catch(function () { setStatus("No se pudo copiar: selecciona el texto y copia con Ctrl+C.", "err"); });
  });
  var saveTimer;
  src.addEventListener("input", function () {
    updateCount();
    clearTimeout(saveTimer);
    saveTimer = setTimeout(function () { st.src = src.value; save(); }, 400);
  });
  src.addEventListener("keydown", function (e) {
    if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) { e.preventDefault(); translate(); }
  });
  root.addEventListener("keydown", function (e) { if (e.key === "Escape") { show(false); openBtn.focus(); } });
  document.addEventListener("keydown", function (e) {
    if (e.altKey && !e.ctrlKey && (e.key === "t" || e.key === "T")) { e.preventDefault(); openBtn.click(); }
  });

  // Traducir lo que se selecciona en la página
  var chip = document.createElement("button");
  chip.type = "button";
  chip.className = "trx-chip";
  chip.hidden = true;
  chip.textContent = "🌐 Traducir";
  document.body.appendChild(chip);
  var picked = "";
  function hideChip() { chip.hidden = true; }
  function onSelect(e) {
    if (e && e.target && (root.contains(e.target) || e.target === chip)) return;
    setTimeout(function () {
      var sel = window.getSelection();
      var text = sel ? String(sel).trim() : "";
      if (!text || text.length > MAX || !sel.rangeCount) { hideChip(); return; }
      var r = sel.getRangeAt(0).getBoundingClientRect();
      if (!r || (!r.width && !r.height)) { hideChip(); return; }
      picked = text;
      chip.hidden = false;
      var x = Math.min(window.innerWidth - chip.offsetWidth - 8, Math.max(8, r.left + r.width / 2 - chip.offsetWidth / 2));
      var y = r.bottom + 8 + chip.offsetHeight > window.innerHeight ? r.top - chip.offsetHeight - 8 : r.bottom + 8;
      chip.style.left = x + "px"; chip.style.top = y + "px";
    }, 10);
  }
  document.addEventListener("mouseup", onSelect);
  document.addEventListener("touchend", onSelect);
  document.addEventListener("scroll", hideChip, { passive: true });
  chip.addEventListener("mousedown", function (e) { e.preventDefault(); });
  chip.addEventListener("click", function () {
    hideChip();
    st.min = false; show(true); minimize(false);
    src.value = picked; st.src = picked; updateCount(); save();
    translate();
  });

  // ------------------------------------------------------------------ inicio
  dirSel.value = st.dir;
  speed.value = String(st.rate || 0.9);
  src.value = st.src || "";
  showResult(st.out || "", st.outLang || "es");
  updateCount();
  drawHist();
  if (st.open) show(true);
})();
