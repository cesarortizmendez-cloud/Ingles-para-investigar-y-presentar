/* AppVoice: única salida de voz de la aplicación.
 * Todo audio sintetizado (saludo del tutor, palabras, ejemplos, escucha, dictado) pasa por aquí,
 * y el rostro del tutor escucha sus eventos para moverse cada vez que suena una voz.
 *
 * En los diálogos cada personaje usa su voz: «f» (Linda, Ana, Mei…) una voz femenina y «m» (Tomás,
 * Mark…) una masculina; si el equipo no tiene ambas, se distinguen por el tono.
 *
 * Preferencia por defecto: voz MASCULINA de Estados Unidos (en-US) para inglés y voz masculina
 * en español de EE. UU./Latinoamérica para español. El alumno puede elegir otra (se guarda en
 * el navegador). Las voces disponibles dependen del navegador y del sistema operativo.
 *
 * Eventos: start {seg,index,owner,rate} · boundary {word,charIndex,seg,index,rate,owner}
 *          segment {seg,index,gotBoundary} · end {owner,cancelled} · idle
 */
(function () {
  "use strict";
  var synth = window.speechSynthesis || null;
  var listeners = {};
  var KEY = "ingles-voice-pref";
  var MALE = /\b(male|guy|david|mark|andrew|brian|christopher|eric|roger|steffan|davis|tony|jason|aaron|alex|fred|tom|daniel|ryan|ralph|bruce|jorge|ra[uú]l|alonso|pablo|diego|gerardo|cecilio|enrique|juan|carlos|lorenzo|hombre|masculin)/i;
  var FEMALE = /female|mujer|zira|aria|jenny|michelle|samantha|victoria|karen|moira|tessa|ava|emma|ana\b|paulina|sabina|helena|laura|dalia|paloma|elena|m[oó]nica|catalina|google us english|google español/i;
  var voices = [];

  // ---- Catálogo de voces en inglés ordenadas por naturalidad (para Ajustes y para elegir por defecto).
  // Cada patrón se busca en el nombre o el voiceURI. q: 3 = casi humana (neuronal), 2 = natural, 1 = aceptable.
  var CATALOG = [
    // Microsoft Edge (voces neuronales «Online (Natural)», gratis en Edge con conexión)
    { re: /\bAndrew(Multilingual)?\b.*(Natural|Online)/i, g: "m", q: 3, label: "Andrew", src: "Microsoft Edge" },
    { re: /\bBrian(Multilingual)?\b.*(Natural|Online)/i, g: "m", q: 3, label: "Brian", src: "Microsoft Edge" },
    { re: /\bGuy\b.*(Natural|Online)/i, g: "m", q: 3, label: "Guy", src: "Microsoft Edge" },
    { re: /\bChristopher\b.*(Natural|Online)/i, g: "m", q: 3, label: "Christopher", src: "Microsoft Edge" },
    { re: /\b(Eric|Roger|Steffan)\b.*(Natural|Online)/i, g: "m", q: 3, src: "Microsoft Edge" },
    { re: /\b(Ryan|Thomas)\b.*(Natural|Online)/i, g: "m", q: 3, src: "Microsoft Edge", note: "británico" },
    { re: /\b(William)\b.*(Natural|Online)/i, g: "m", q: 3, src: "Microsoft Edge", note: "australiano" },
    { re: /\bAva(Multilingual)?\b.*(Natural|Online)/i, g: "f", q: 3, label: "Ava", src: "Microsoft Edge" },
    { re: /\bEmma(Multilingual)?\b.*(Natural|Online)/i, g: "f", q: 3, label: "Emma", src: "Microsoft Edge" },
    { re: /\bJenny\b.*(Natural|Online)/i, g: "f", q: 3, label: "Jenny", src: "Microsoft Edge" },
    { re: /\bAria\b.*(Natural|Online)/i, g: "f", q: 3, label: "Aria", src: "Microsoft Edge" },
    { re: /\bMichelle\b.*(Natural|Online)/i, g: "f", q: 3, label: "Michelle", src: "Microsoft Edge" },
    { re: /\b(Sonia|Libby|Maisie)\b.*(Natural|Online)/i, g: "f", q: 3, src: "Microsoft Edge", note: "británica" },
    { re: /\b(Natasha)\b.*(Natural|Online)/i, g: "f", q: 3, src: "Microsoft Edge", note: "australiana" },
    // Apple (macOS, iPhone, iPad): variantes Premium / Mejorada
    { re: /\b(Evan|Nathan)\b.*(Premium|Enhanced|Mejorad)/i, g: "m", q: 3, src: "Apple" },
    { re: /\b(Tom|Aaron|Daniel|Oliver)\b.*(Premium|Enhanced|Mejorad)/i, g: "m", q: 2, src: "Apple" },
    { re: /\b(Ava|Zoe|Allison|Serena)\b.*(Premium|Enhanced|Mejorad)/i, g: "f", q: 3, src: "Apple" },
    { re: /\b(Samantha|Susan|Kate|Karen|Moira|Tessa|Nicky)\b.*(Premium|Enhanced|Mejorad)/i, g: "f", q: 2, src: "Apple" },
    { re: /^(Evan|Nathan|Tom|Aaron|Alex|Daniel|Oliver|Lee)\b/i, g: "m", q: 1, src: "Apple" },
    { re: /^(Ava|Zoe|Allison|Samantha|Susan|Karen|Moira|Tessa|Kate|Serena|Nicky|Martha)\b/i, g: "f", q: 1, src: "Apple" },
    // Google (Chrome en computador)
    { re: /Google US English/i, g: "f", q: 2, label: "Google (EE. UU.)", src: "Google Chrome" },
    { re: /Google UK English Female/i, g: "f", q: 2, label: "Google (Reino Unido)", src: "Google Chrome", note: "británica" },
    { re: /Google UK English Male/i, g: "m", q: 2, label: "Google (Reino Unido)", src: "Google Chrome", note: "británico" },
    // Android y Chromebook (voces de Google con conexión): códigos internos con género conocido
    { re: /en-us-x-(tpd|iol|iom)/i, g: "m", q: 2, src: "Google (Android)" },
    { re: /en-us-x-(tpc|tpf|sfg|iob|iog)/i, g: "f", q: 2, src: "Google (Android)" }
  ];
  // Voces que suenan robóticas o de juguete: nunca se ofrecen ni se eligen solas.
  var ROBOTIC = /\b(Desktop|eSpeak|Eloquence|Albert|Bad News|Bahh|Bells|Boing|Bubbles|Cellos|Good News|Jester|Organ|Superstar|Trinoids|Whisper|Wobble|Zarvox|Junior|Ralph|Fred|Kathy|Princess|Deranged|Hysterical|Eddy|Flo|Grandma|Grandpa|Reed|Rocko|Sandy|Shelley|Agnes|Bruce|Vicki|Victoria)\b|Microsoft (David|Zira|Mark|Hazel|George|Susan)\b(?!.*(Natural|Online))|\bAna\b.*(Natural|Online)/i;

  function info(v) {
    var hay = (v.name || "") + " " + (v.voiceURI || "");
    if (ROBOTIC.test(hay)) return null;
    for (var i = 0; i < CATALOG.length; i++) {
      var c = CATALOG[i];
      if (c.re.test(hay)) {
        var m = hay.match(/\b([A-Z][a-z]+)(Multilingual)?\b/);
        var label = c.label || (v.name || "").replace(/^Microsoft\s+/, "").replace(/\s+Online.*$/, "").replace(/\s*\(.*$/, "").replace(/Multilingual/, "").trim() || (m && m[1]) || v.name;
        if (/^Android|^English|x-/.test(label)) label = (c.g === "m" ? "Voz masculina" : "Voz femenina") + " de Google";
        return { voice: v, gender: c.g, q: c.q, rank: CATALOG.length - i, label: label, src: c.src, note: c.note || "" };
      }
    }
    return null;
  }
  /** Voces en inglés recomendadas en este equipo: {f:[…], m:[…]} ordenadas de más a menos natural. */
  function recommended(lang) {
    var base = (lang || "en").slice(0, 2), out = { f: [], m: [] }, seen = {};
    var acc = (prefs().accent || "en-US").toLowerCase();
    (synth ? synth.getVoices() : []).forEach(function (v) {
      if ((v.lang || "").replace("_", "-").toLowerCase().indexOf(base) !== 0) return;
      var it = info(v);
      if (!it || seen[v.voiceURI]) return;
      seen[v.voiceURI] = 1;
      it.score = it.q * 100 + it.rank + ((v.lang || "").replace("_", "-").toLowerCase() === acc ? 15 : 0) + (v.localService ? 0 : 1);
      out[it.gender].push(it);
    });
    out.f.sort(function (a, b) { return b.score - a.score; });
    out.m.sort(function (a, b) { return b.score - a.score; });
    return out;
  }

  function emit(ev, data) {
    (listeners[ev] || []).slice().forEach(function (fn) { try { fn(data || {}); } catch (e) { /* un oyente no debe cortar la voz */ } });
  }
  function load() { voices = synth ? synth.getVoices() : []; emit("voices", {}); }
  if (synth) {
    load();
    if (synth.addEventListener) synth.addEventListener("voiceschanged", load);
    else synth.onvoiceschanged = load;
  }
  function norm(l) { return (l || "").replace("_", "-").toLowerCase(); }
  function prefs() { try { return JSON.parse(window.localStorage.getItem(KEY) || "{}"); } catch (e) { return {}; } }
  function setPreferred(base, uri) {
    var p = prefs(); if (uri) p[base] = uri; else delete p[base];
    try { window.localStorage.setItem(KEY, JSON.stringify(p)); } catch (e) { /* sin almacenamiento */ }
  }
  function score(v, lang) {
    var l = norm(v.lang), base = lang.slice(0, 2), s = 0;
    var region = base === "en" ? ["en-us", "en-ca"] : ["es-us", "es-mx", "es-419", "es-cl", "es-co", "es-ar", "es-es"];
    var ri = region.indexOf(l);
    s += ri === -1 ? 0 : (region.length - ri) * 12;
    var isFemale = FEMALE.test(v.name) || /female/i.test(v.name);
    if (MALE.test(v.name) && !isFemale) s += 100;
    if (isFemale) s -= 60;
    if (/natural|neural|online|premium|enhanced/i.test(v.name)) s += 30;
    var it = info(v);
    if (it) s += it.q * 40; else if (ROBOTIC.test(v.name + " " + v.voiceURI)) s -= 400;
    return s;
  }
  function list(lang) {
    if (!voices.length) load();
    var base = lang.slice(0, 2);
    return voices.filter(function (v) { return norm(v.lang).indexOf(base) === 0; })
      .sort(function (a, b) { return score(b, lang) - score(a, lang); });
  }
  function byUri(L, uri) {
    if (!uri) return null;
    for (var i = 0; i < L.length; i++) if (L[i].voiceURI === uri) return L[i];
    return null;
  }
  function chosen(lang, g) {                      // voz elegida en Ajustes para ese género (o la mejor del equipo)
    var base = lang.slice(0, 2), p = prefs(), L = list(lang);
    var v = byUri(L, p[base + "_" + g]);
    if (v) return v;
    var rec = recommended(lang)[g];
    return rec.length ? rec[0].voice : null;
  }
  function pick(lang) {
    var base = lang.slice(0, 2), p = prefs(), L = list(lang);
    if (base === "en" && (p.main === "f" || p.main === "m")) {
      var c = chosen(lang, p.main);
      if (c) return c;
    }
    var wanted = byUri(L, p[base]);
    if (wanted) return wanted;
    if (base === "en") { var m = chosen(lang, "m"); if (m) return m; }
    return L[0] || null;
  }

  // ---- voces por personaje: «f» mujer, «m» hombre (diálogos: Tomás/Linda, Ana/Mark…)
  function isFemale(v) { return FEMALE.test(v.name); }
  function isMale(v) { return MALE.test(v.name) && !FEMALE.test(v.name); }
  function quality(v, lang) {
    var l = norm(v.lang), s = 0;
    var region = lang.slice(0, 2) === "en" ? ["en-us", "en-ca"] : ["es-us", "es-mx", "es-419", "es-cl", "es-co", "es-ar", "es-es"];
    var ri = region.indexOf(l);
    s += ri === -1 ? 0 : (region.length - ri) * 12;
    if (/natural|neural|online|premium|enhanced/i.test(v.name)) s += 30;
    return s;
  }
  function bestOf(L, test, lang) {
    var c = L.filter(test).sort(function (a, b) { return quality(b, lang) - quality(a, lang); });
    return c[0] || null;
  }
  /** Voz y tono para un personaje. Si el equipo no tiene una voz de ese género, cambia el tono
   *  (más agudo para mujer, más grave para hombre) para que igual se distingan. */
  function pickFor(lang, gender) {
    var def = pick(lang);
    if (gender !== "f" && gender !== "m") return { voice: def, pitch: 1 };
    if (lang.slice(0, 2) === "en") {
      var mine = chosen(lang, gender);
      if (mine) return { voice: mine, pitch: 1 };
    }
    var L = list(lang);
    if (gender === "m") {
      if (def && isMale(def)) return { voice: def, pitch: 1 };
      var m = bestOf(L, isMale, lang);
      if (m) return { voice: m, pitch: 1 };
      // sin voz identificable como masculina: la predeterminada, más grave
      return { voice: def, pitch: def && isFemale(def) ? 0.8 : 0.88 };
    }
    var f = bestOf(L, isFemale, lang);
    if (f) return { voice: f, pitch: 1 };
    var other = null;
    for (var i = 0; i < L.length; i++) if (L[i] !== def) { other = L[i]; break; }
    return { voice: other || def, pitch: 1.2 };
  }

  var token = 0, speaking = false;
  function cancel(silent) {
    token++;
    if (synth) synth.cancel();
    var was = speaking; speaking = false;
    if (!silent && was) { emit("end", { cancelled: true }); emit("idle", {}); }
  }

  /** speak("texto", {lang}) o speak([{text, lang}, …], {owner, rate}) */
  function speak(segs, opts) {
    if (!synth) return false;
    opts = opts || {};
    if (typeof segs === "string") segs = [{ text: segs, lang: opts.lang || "en-US" }];
    cancel(false);
    var my = ++token, i = 0;
    if (synth.resume) synth.resume();
    function next() {
      if (my !== token) return;
      if (i >= segs.length) { speaking = false; emit("end", { owner: opts.owner }); emit("idle", {}); return; }
      var seg = segs[i], idx = i; i++;
      var text = String(seg.text || "").replace(/\|/g, " ").replace(/\s+/g, " ").trim();
      if (!text) { next(); return; }
      var lang = seg.lang || opts.lang || "en-US";
      var u = new SpeechSynthesisUtterance(text);
      var choice = pickFor(lang, seg.gender), v = choice.voice;
      u.lang = v ? v.lang : lang;
      if (v) u.voice = v;
      var rate = (opts.rate || 1) * (lang.indexOf("en") === 0 ? (opts.enRate || 0.94) : 1) * (parseFloat(prefs().rate) || 1);
      rate = Math.max(0.5, Math.min(1.6, rate));
      u.rate = rate;
      u.pitch = Math.max(0.1, Math.min(2, (opts.pitch || 1) * choice.pitch));
      var got = false, info = { seg: { text: text, lang: lang, gender: seg.gender || "", speaker: seg.speaker || "" }, index: idx, owner: opts.owner, rate: rate };
      u.onstart = function () { if (my !== token) return; speaking = true; emit("start", info); };
      u.onboundary = function (e) {
        if (my !== token || (e.name && e.name !== "word")) return;
        got = true;
        var m = text.substr(e.charIndex).match(/^[A-Za-zÀ-ÿ0-9'’-]+/);
        emit("boundary", { seg: info.seg, index: idx, owner: opts.owner, rate: rate, charIndex: e.charIndex, word: m ? m[0] : "" });
      };
      u.onend = function () {
        if (my !== token) return;
        emit("segment", { seg: info.seg, index: idx, owner: opts.owner, gotBoundary: got });
        setTimeout(next, opts.gap != null ? opts.gap : 200);
      };
      u.onerror = function () { if (my !== token) return; setTimeout(next, 0); };
      synth.speak(u);
    }
    next();
    return true;
  }

  window.AppVoice = {
    supported: !!synth && typeof window.SpeechSynthesisUtterance === "function",
    speak: speak,
    cancel: function () { cancel(false); },
    pause: function () { if (synth) synth.pause(); },
    resume: function () { if (synth) synth.resume(); },
    isPaused: function () { return !!(synth && synth.paused); },
    isSpeaking: function () { return speaking; },
    on: function (ev, fn) { (listeners[ev] = listeners[ev] || []).push(fn); },
    list: list, pick: pick, pickFor: pickFor, prefs: prefs, setPreferred: setPreferred,
    recommended: recommended, info: info,
    setPref: function (k, v) {
      var p = prefs(); if (v === null || v === undefined || v === "") delete p[k]; else p[k] = v;
      try { window.localStorage.setItem(KEY, JSON.stringify(p)); } catch (e) { /* sin almacenamiento */ }
      emit("voices", {});
    },
  };
  window.addEventListener("pagehide", function () { if (synth) synth.cancel(); });
})();
