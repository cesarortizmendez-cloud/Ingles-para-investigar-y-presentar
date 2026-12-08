/* Ajustes de Vozly: elegir la voz de hombre y de mujer (las 3 más naturales de cada una que tenga este
   equipo, según el catálogo de static/js/voice.js), la voz principal, la velocidad y el acento.
   Las voces robóticas no se ofrecen. Todo se guarda en el navegador (AppVoice.setPref). */
(function () {
  "use strict";
  var box = document.querySelector("[data-setx]");
  var back = document.querySelector("[data-setx-backdrop]");
  var openBtn = document.querySelector("[data-setx-open]");
  if (!box || !openBtn || !window.AppVoice) return;
  var V = window.AppVoice;
  var SAMPLE = {
    m: "Hello! I'm your English teacher. Let's practice together, one step at a time.",
    f: "Hi there! Welcome back. Today we're going to learn some useful new words."
  };
  var QUAL = { 3: "Muy natural", 2: "Natural", 1: "Aceptable" };
  var showAll = { m: false, f: false };

  function prefs() { return V.prefs(); }
  function mark(sel, attr, value) {
    box.querySelectorAll(sel).forEach(function (b) {
      var on = b.getAttribute(attr) === value;
      b.classList.toggle("on", on);
      b.setAttribute("aria-checked", on ? "true" : "false");
    });
  }

  function current(g) {                 // voz que se usará hoy para ese género
    var r = V.pickFor("en-US", g);
    return r && r.voice ? r.voice.voiceURI : "";
  }

  function drawList(g) {
    var wrap = box.querySelector('[data-setx-list="' + g + '"]');
    var rec = V.recommended("en")[g];
    wrap.replaceChildren();
    if (!rec.length) {
      var p = document.createElement("p");
      p.className = "small muted";
      p.textContent = "Este equipo no tiene una voz " + (g === "m" ? "de hombre" : "de mujer") +
        " natural en inglés. Mira las recomendaciones de abajo para conseguir una.";
      wrap.appendChild(p);
      return rec;
    }
    var sel = current(g);
    var items = showAll[g] ? rec : rec.slice(0, 3);
    items.forEach(function (it, i) {
      var row = document.createElement("div");
      row.className = "setx-voice" + (it.voice.voiceURI === sel ? " on" : "");
      var pickB = document.createElement("button");
      pickB.type = "button";
      pickB.className = "setx-pick";
      pickB.setAttribute("role", "radio");
      pickB.setAttribute("aria-checked", it.voice.voiceURI === sel ? "true" : "false");
      var name = document.createElement("strong");
      name.textContent = it.label + (i === 0 && !showAll[g] ? " ★" : "");
      var meta = document.createElement("span");
      meta.className = "setx-meta";
      meta.textContent = [it.src, it.note, (it.voice.lang || "").replace("_", "-")].filter(Boolean).join(" · ");
      var q = document.createElement("span");
      q.className = "setx-q q" + it.q;
      q.textContent = QUAL[it.q];
      pickB.append(name, q, meta);
      pickB.addEventListener("click", function () {
        V.setPref("en_" + g, it.voice.voiceURI);
        draw();
        test(g, it.voice);
      });
      var tryB = document.createElement("button");
      tryB.type = "button";
      tryB.className = "trx-btn setx-try";
      tryB.textContent = "▶ Probar";
      tryB.setAttribute("aria-label", "Probar la voz " + it.label);
      tryB.addEventListener("click", function () { test(g, it.voice); });
      row.append(pickB, tryB);
      wrap.appendChild(row);
    });
    if (rec.length > 3) {
      var more = document.createElement("button");
      more.type = "button";
      more.className = "link setx-more";
      more.textContent = showAll[g] ? "Ver solo las 3 mejores" : "Ver " + (rec.length - 3) + " voces más";
      more.addEventListener("click", function () { showAll[g] = !showAll[g]; draw(); });
      wrap.appendChild(more);
    }
    return rec;
  }

  function test(g, voice) {
    V.cancel();
    var u = new SpeechSynthesisUtterance(SAMPLE[g]);
    u.voice = voice;
    u.lang = voice.lang;
    u.rate = 0.94 * (parseFloat(prefs().rate) || 1);
    window.speechSynthesis.speak(u);
  }

  function tip(rec) {
    var t = box.querySelector("[data-setx-tip]");
    var best = Math.max(rec.m.length ? rec.m[0].q : 0, rec.f.length ? rec.f[0].q : 0);
    var few = rec.m.length < 3 || rec.f.length < 3;
    if (best >= 3 && !few) { t.hidden = true; return; }
    var ua = navigator.userAgent;
    var ios = /iPhone|iPad|iPod/.test(ua) || (navigator.platform === "MacIntel" && navigator.maxTouchPoints > 1);
    var mac = /Macintosh/.test(ua) && !ios;
    var android = /Android/.test(ua);
    var edge = /Edg\//.test(ua);
    var msg;
    if (ios) {
      msg = "En iPhone y iPad las páginas web solo reciben algunas voces del sistema. Para mejorar: Ajustes → Accesibilidad → " +
        "Contenido leído → Voces → Inglés, y descarga «Ava (Premium)», «Zoe (Premium)», «Evan (Mejorada)» o «Nathan (Mejorada)». " +
        "Si después no aparecen aquí, es una limitación de Safari: en un computador con Microsoft Edge tendrás las voces más naturales.";
    } else if (android) {
      msg = "En Android: Ajustes → Sistema → Idiomas → Salida de texto a voz → Servicios de voz de Google → instala los datos de voz " +
        "de «Inglés (Estados Unidos)» y elige una voz. Con conexión a internet las voces de Google suenan más naturales.";
    } else if (!edge) {
      msg = "Las voces más naturales y gratuitas están en el navegador Microsoft Edge (Ava, Andrew, Emma, Brian, Jenny, Guy…, " +
        "con conexión a internet). Abre Vozly en Edge para escucharlas." + (mac ? " En Mac también puedes descargar «Ava (Premium)» " +
        "o «Evan (Mejorada)» en Ajustes del Sistema → Accesibilidad → Contenido leído." : "");
    } else {
      msg = "Si no ves voces «Muy natural», actualiza Microsoft Edge y vuelve a abrir Vozly (las voces naturales necesitan internet).";
    }
    t.textContent = "💡 " + msg;
    t.hidden = false;
  }

  function draw() {
    var p = prefs();
    mark("[data-setx-main]", "data-setx-main", p.main || "m");
    mark("[data-setx-accent]", "data-setx-accent", p.accent || (document.body.dataset.accent === "en-GB" ? "en-GB" : "en-US"));
    var r = parseFloat(p.rate) || 1;
    box.querySelector("[data-setx-rate]").value = String(r);
    box.querySelector("[data-setx-rate-label]").textContent = Math.round(r * 100) + " %";
    var rec = { m: drawList("m"), f: drawList("f") };
    tip(rec);
  }

  function open() {
    box.hidden = false; back.hidden = false;
    openBtn.setAttribute("aria-expanded", "true");
    draw();
    box.querySelector("[data-setx-close]").focus();
  }
  function close() {
    box.hidden = true; back.hidden = true;
    openBtn.setAttribute("aria-expanded", "false");
    V.cancel();
    openBtn.focus();
  }

  openBtn.addEventListener("click", function () { if (box.hidden) open(); else close(); });
  box.querySelector("[data-setx-close]").addEventListener("click", close);
  back.addEventListener("click", close);
  box.addEventListener("keydown", function (e) { if (e.key === "Escape") close(); });
  box.querySelectorAll("[data-setx-main]").forEach(function (b) {
    b.addEventListener("click", function () {
      var g = b.getAttribute("data-setx-main");
      V.setPref("main", g);
      draw();
      var r = V.pickFor("en-US", g);
      if (r && r.voice) test(g, r.voice);
    });
  });
  box.querySelectorAll("[data-setx-accent]").forEach(function (b) {
    b.addEventListener("click", function () { V.setPref("accent", b.getAttribute("data-setx-accent")); draw(); });
  });
  var rate = box.querySelector("[data-setx-rate]");
  rate.addEventListener("input", function () {
    box.querySelector("[data-setx-rate-label]").textContent = Math.round(parseFloat(rate.value) * 100) + " %";
  });
  rate.addEventListener("change", function () {
    V.setPref("rate", parseFloat(rate.value) === 1 ? null : rate.value);
    var g = prefs().main || "m", r = V.pickFor("en-US", g);
    if (r && r.voice) test(g, r.voice);
  });
  // Nota mínima de pronunciación (se guarda en el servidor: decide qué palabras cuentan para el avance)
  var pron = box.querySelector("[data-setx-pron]");
  if (pron) {
    var plabel = box.querySelector("[data-setx-pron-label]"), pmsg = box.querySelector("[data-setx-pron-msg]");
    pron.addEventListener("input", function () { plabel.textContent = pron.value; });
    pron.addEventListener("change", function () {
      var body = new FormData(); body.append("value", pron.value);
      pmsg.textContent = "Guardando…";
      fetch(pron.dataset.url, { method: "POST", body: body, credentials: "same-origin", headers: { "X-CSRFToken": pron.dataset.csrf } })
        .then(function (r) { return r.json(); })
        .then(function (d) {
          if (!d.ok) throw new Error();
          pmsg.textContent = "✓ Guardado: desde ahora cuentan las palabras con " + d.threshold + " o más.";
          document.querySelectorAll("[data-pron-thr]").forEach(function (el) { el.textContent = d.threshold; });
        })
        .catch(function () { pmsg.textContent = "No se pudo guardar. Revisa tu conexión."; });
    });
  }

  box.querySelector("[data-setx-reset]").addEventListener("click", function () {
    ["main", "en_m", "en_f", "rate", "accent", "en"].forEach(function (k) { V.setPref(k, null); });
    showAll = { m: false, f: false };
    draw();
  });
  V.on("voices", function () { if (!box.hidden) draw(); });
})();
