/* Canciones del capítulo: video de YouTube que se carga solo al hacer clic, y ejercicio de completar.

El video usa la API oficial del reproductor de YouTube para enterarse si falla: algunos sellos discográficos
no permiten ver sus videos fuera de YouTube (errores 101/150/153). En ese caso se muestra un aviso claro con
el botón «Ver en YouTube», en vez de una caja negra. Si la API no carga, se usa un iframe simple.
*/
(function () {
  "use strict";

  var apiPromise = null;
  function loadApi() {
    if (window.YT && window.YT.Player) return Promise.resolve(window.YT);
    if (apiPromise) return apiPromise;
    apiPromise = new Promise(function (resolve, reject) {
      var prev = window.onYouTubeIframeAPIReady;
      window.onYouTubeIframeAPIReady = function () {
        if (typeof prev === "function") { try { prev(); } catch (e) { /* nada */ } }
        resolve(window.YT);
      };
      var s = document.createElement("script");
      s.src = "https://www.youtube.com/iframe_api";
      s.async = true;
      s.onerror = function () { reject(new Error("api")); };
      document.head.appendChild(s);
      setTimeout(function () { reject(new Error("timeout")); }, 8000);
    });
    apiPromise.catch(function () { apiPromise = null; });
    return apiPromise;
  }

  // Abre YouTube en una ventana pequeña al lado (computador) para no perder de vista la tarea;
  // en el celular, o si el navegador bloquea la ventana, abre una pestaña normal.
  function openSide(e) {
    if (window.innerWidth < 900) return;
    var w = Math.min(760, Math.round(screen.availWidth * 0.45)), h = Math.round(w * 9 / 16) + 90;
    var left = Math.max(0, screen.availWidth - w - 20);
    var win = window.open(this.href, "cancion-youtube", "popup=yes,width=" + w + ",height=" + h + ",left=" + left + ",top=60");
    if (win) { e.preventDefault(); try { win.focus(); } catch (err) { /* nada */ } }
  }

  function blocked(box, code) {
    var card = document.createElement("div");
    card.className = "yt-blocked";
    card.style.backgroundImage = "linear-gradient(rgba(10,49,97,.78), rgba(10,49,97,.88)), url(https://i.ytimg.com/vi/" +
      encodeURIComponent(box.dataset.id) + "/hqdefault.jpg)";
    var inner = document.createElement("div");
    var p1 = document.createElement("p");
    p1.className = "yt-blocked-title";
    p1.textContent = "Este video se ve en YouTube";
    var p2 = document.createElement("p");
    p2.className = "small";
    p2.textContent = "Su dueño no permite reproducirlo dentro de otras páginas. Se abre en una ventana al lado: escúchalo ahí y haz la tarea aquí.";
    var a = document.createElement("a");
    a.className = "button yt-open";
    a.href = box.dataset.watch;
    a.target = "_blank";
    a.rel = "noopener";
    a.textContent = "▶ Abrir el video";
    a.addEventListener("click", openSide);
    var p3 = document.createElement("p");
    p3.className = "yt-code";
    p3.textContent = "Código de YouTube: " + code;
    inner.append(p1, p2, a, p3);
    card.append(inner);
    box.replaceChildren(card);
    box.classList.remove("playing");
    box.classList.add("is-blocked");
    a.focus();
  }

  function plainIframe(box) {
    var frame = document.createElement("iframe");
    frame.title = "Video de YouTube";
    frame.allow = "autoplay; encrypted-media; picture-in-picture; fullscreen";
    frame.allowFullscreen = true;
    frame.referrerPolicy = "strict-origin-when-cross-origin";
    frame.src = box.dataset.embed;
    box.replaceChildren(frame);
    box.classList.add("playing");
  }

  // ---- Subtítulos con la letra: inglés (pista del video), español (traducción de YouTube) o sin ----
  // Videos con subtítulos del sello: la lista de pistas trae la pista. Videos con subtítulos solo automáticos:
  // YouTube entrega la lista vacía, pero acepta pedir la pista automática {languageCode:"en", kind:"asr"}.
  function translationTo(player, code) {
    try {
      return (player.getOption("captions", "translationLanguages") || []).filter(function (l) { return l.languageCode === code; })[0];
    } catch (e) { return null; }
  }

  function setTrack(player, mode, list, auto) {
    var pick = function (code) { return list.filter(function (t) { return (t.languageCode || "").indexOf(code) === 0; })[0]; };
    var en = pick("en"), es = pick("es");
    var base = en || list[0] || (auto ? { languageCode: "en", kind: "asr" } : null);
    if (!base) return false;
    if (mode === "en") {
      if (en || (!list.length && auto)) { player.setOption("captions", "track", base); return true; }
      var ten = translationTo(player, "en");
      player.setOption("captions", "track", ten ? Object.assign({}, base, { translationLanguage: ten }) : base);
      return true;
    }
    if (es) { player.setOption("captions", "track", es); return true; }
    var tes = translationTo(player, "es");
    if (!tes) return false;
    player.setOption("captions", "track", Object.assign({}, base, { translationLanguage: tes }));
    return true;
  }

  function applyCaptions(box, tries) {
    var player = box._player, mode = box._cc;
    if (!player || !player.setOption) return;
    tries = tries || 0;
    try {
      if (mode === "off") { player.unloadModule("captions"); return; }
      player.loadModule("captions");
      var list = player.getOption("captions", "tracklist") || [];
      var auto = box.dataset.captions === "A";
      if (!list.length && !auto && tries < 8) {            // la lista aún no carga: reintentar
        setTimeout(function () { if (box._cc === mode) applyCaptions(box, tries + 1); }, 700);
        return;
      }
      if (!setTrack(player, mode, list, true) && tries < 8) {
        setTimeout(function () { if (box._cc === mode) applyCaptions(box, tries + 1); }, 700);
      }
    } catch (e) {
      if (tries < 8) setTimeout(function () { if (box._cc === mode) applyCaptions(box, tries + 1); }, 700);
    }
  }

  function setPressed(group, sel, value, attr) {
    group.querySelectorAll(sel).forEach(function (b) {
      var on = b.getAttribute(attr) === value;
      b.classList.toggle("on", on);
      b.setAttribute("aria-pressed", on ? "true" : "false");
    });
  }

  function play(box) {
    var holder = document.createElement("div");
    box.replaceChildren(holder);
    box.classList.add("playing");
    var hasCc = box.dataset.captions === "M" || box.dataset.captions === "A";
    loadApi().then(function (YT) {
      box._player = new YT.Player(holder, {
        host: "https://www.youtube-nocookie.com",
        videoId: box.dataset.id,
        width: "100%",
        height: "100%",
        playerVars: { autoplay: 1, rel: 0, playsinline: 1, cc_load_policy: hasCc ? 1 : 0, cc_lang_pref: "en", hl: "es", origin: location.origin },
        events: {
          onReady: function (e) { try { e.target.playVideo(); } catch (err) { /* nada */ } },
          onStateChange: function (e) {
            if (e.data === 1 && box._cc && !box._ccApplied) { box._ccApplied = true; setTimeout(function () { applyCaptions(box); }, 500); }
          },
          onError: function (e) {
            // 2 = ID inválido · 5 = error HTML5 · 100 = no existe/privado · 101/150/153 = no permite incrustar
            if (e.data !== 5) blocked(box, e.data);
          }
        }
      });
    }).catch(function () { plainIframe(box); });
  }

  document.querySelectorAll("[data-song-tools]").forEach(function (tools) {
    var box = tools.parentNode.querySelector("[data-yt]");
    if (!box) return;
    box._cc = (box.dataset.captions === "M" || box.dataset.captions === "A") ? "en" : null;
    tools.querySelectorAll("[data-cc]").forEach(function (b) {
      b.addEventListener("click", function () {
        box._cc = b.dataset.cc;
        setPressed(tools, "[data-cc]", box._cc, "data-cc");
        if (box._player && box._player.getOption) { box._ccApplied = true; applyCaptions(box); }
        else { box._ccApplied = false; play(box); }
      });
    });
    tools.querySelectorAll("[data-video]").forEach(function (b) {
      b.addEventListener("click", function () {
        var want = b.dataset.video === "lyric" ? box.dataset.lyric : box.dataset.main;
        setPressed(tools, "[data-video]", b.dataset.video, "data-video");
        box.dataset.id = want;
        box.dataset.watch = "https://www.youtube.com/watch?v=" + want;
        box.dataset.embed = box.dataset.embed.replace(/embed\/[A-Za-z0-9_-]{11}/, "embed/" + want);
        box._ccApplied = false;
        if (box._player && box._player.loadVideoById) {
          try { box._player.loadVideoById(want); return; } catch (e) { /* se recrea abajo */ }
        }
        play(box);
      });
    });
  });

  // Letra con licencia (Musixmatch no permite mostrarse dentro de otras páginas): se abre en una ventana
  // alta pegada al borde derecho de la pantalla, para ver el video y la letra al mismo tiempo.
  document.querySelectorAll("[data-lyrics-side]").forEach(function (a) {
    a.addEventListener("click", function (e) {
      if (window.innerWidth < 900) return;                 // celular: pestaña normal
      var w = Math.max(420, Math.min(620, Math.round(screen.availWidth * 0.36)));
      var h = screen.availHeight - 40;
      var left = (screen.availLeft || 0) + screen.availWidth - w;
      var win = window.open(a.href, "letra-cancion",
        "popup=yes,width=" + w + ",height=" + h + ",left=" + left + ",top=" + (screen.availTop || 0));
      if (win) { e.preventDefault(); try { win.focus(); } catch (err) { /* nada */ } }
    });
  });

  document.querySelectorAll("[data-yt]").forEach(function (box) {
    var btn = box.querySelector(".yt-play");
    if (btn) btn.addEventListener("click", function () { box._ccApplied = false; play(box); });
  });

  function norm(s) {
    return (s || "").trim().toLowerCase().replace(/[’`]/g, "'").replace(/\s+/g, " ");
  }

  document.querySelectorAll("[data-cloze]").forEach(function (box) {
    var check = box.querySelector("[data-cloze-check]");
    var out = box.querySelector("[data-cloze-result]");
    var inputs = Array.prototype.slice.call(box.querySelectorAll("input[data-answer]"));
    function run() {
      var ok = 0;
      inputs.forEach(function (inp) {
        var good = norm(inp.value) === norm(inp.dataset.answer);
        inp.classList.toggle("ok", good);
        inp.classList.toggle("bad", !good && inp.value.trim() !== "");
        if (good) ok += 1;
      });
      out.textContent = ok === inputs.length ? "¡Perfecto! " + ok + " de " + inputs.length + " ✓"
        : ok + " de " + inputs.length + " correctas. Escucha otra vez las líneas y vuelve a intentar.";
    }
    if (check) check.addEventListener("click", run);
    inputs.forEach(function (inp) {
      inp.addEventListener("keydown", function (e) { if (e.key === "Enter") { e.preventDefault(); run(); } });
    });
  });
})();
