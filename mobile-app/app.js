function showFatalError(message) {
  var box = document.createElement("div");
  box.setAttribute(
    "style",
    "position:fixed;inset:0;z-index:9999;display:flex;flex-direction:column;" +
      "align-items:center;justify-content:center;gap:14px;padding:32px;text-align:center;" +
      "background:#0e1517;color:#ece6d8;font-family:ui-monospace,Menlo,monospace;"
  );
  var title = document.createElement("div");
  title.textContent = "Signal Deck couldn't start";
  title.setAttribute("style", "font-size:15px;font-weight:600;letter-spacing:0.02em;");
  var detail = document.createElement("div");
  detail.textContent = String(message || "Unknown error");
  detail.setAttribute("style", "font-size:12px;color:#96a8a3;max-width:36ch;line-height:1.5;");
  box.appendChild(title);
  box.appendChild(detail);
  document.body.appendChild(box);
}

window.addEventListener("error", function (e) {
  showFatalError(e.message || (e.error && e.error.message));
});
window.addEventListener("unhandledrejection", function (e) {
  showFatalError(e.reason && e.reason.message ? e.reason.message : String(e.reason));
});

(function () {
  "use strict";

  if (!window.SIGNAL_DECK) {
    showFatalError("data.js did not load (window.SIGNAL_DECK missing).");
    return;
  }
  var DECK = window.SIGNAL_DECK;
  var signals = DECK.signals;
  var STORAGE_KEY = "signal-deck-v1";

  var state = loadState();

  var els = {
    deck: document.getElementById("deck"),
    empty: document.getElementById("deckEmpty"),
    count: document.getElementById("count"),
    date: document.getElementById("date"),
    passBtn: document.getElementById("passBtn"),
    saveBtn: document.getElementById("saveBtn"),
    resetBtn: document.getElementById("resetBtn"),
    scrim: document.getElementById("scrim"),
    sheet: document.getElementById("sheet"),
    sheetClose: document.getElementById("sheetClose"),
    sheetBody: document.getElementById("sheetBody"),
    savedChips: document.getElementById("savedChips"),
    controls: document.querySelector(".controls"),
  };

  els.date.textContent = DECK.dispatchDate;

  function loadState() {
    try {
      var raw = localStorage.getItem(STORAGE_KEY);
      if (raw) return JSON.parse(raw);
    } catch (e) {}
    return { cursor: 0, saved: [] };
  }

  function saveState() {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(state));
    } catch (e) {}
  }

  function remaining() {
    return signals.slice(state.cursor);
  }

  function render() {
    els.deck.innerHTML = "";
    var visible = remaining().slice(0, 3);

    if (visible.length === 0) {
      els.empty.style.display = "flex";
      els.count.textContent = signals.length + "/" + signals.length;
      els.controls.style.visibility = "hidden";
      renderSavedChips();
      return;
    }
    els.empty.style.display = "none";
    els.controls.style.visibility = "visible";
    els.count.textContent = (state.cursor + 1) + "/" + signals.length;

    // Back-to-front so first child (index 0) ends up on top visually via z-index.
    for (var i = visible.length - 1; i >= 0; i--) {
      var signal = visible[i];
      var card = buildCard(signal, state.cursor + i, i);
      els.deck.appendChild(card);
    }

    var topCard = els.deck.querySelector('[data-depth="0"]');
    if (topCard) attachDrag(topCard);
  }

  function sigBars(metrics) {
    var order = [
      ["Reach", metrics.reach],
      ["Velo", metrics.velocity],
      ["Relv", metrics.relevance],
      ["X-Plat", metrics.crossPlatform],
    ];
    return order.map(function (pair) {
      var pct = (pair[1] / 5) * 100;
      return (
        '<div class="sig-bar">' +
          '<div class="sig-bar-track"><div class="sig-bar-fill" style="height:' + pct + '%"></div></div>' +
          '<span class="sig-bar-label">' + pair[0] + '</span>' +
        '</div>'
      );
    }).join("");
  }

  function buildCard(signal, rank, depth) {
    var card = document.createElement("div");
    card.className = "card";
    card.dataset.depth = String(depth);
    card.dataset.index = String(rank);
    var scale = 1 - depth * 0.035;
    var ty = depth * 14;
    card.style.transform = "translateY(" + ty + "px) scale(" + scale + ")";
    card.style.zIndex = String(10 - depth);
    if (depth > 0) card.style.opacity = String(1 - depth * 0.28);

    card.innerHTML =
      '<div class="card-row">' +
        '<span class="card-rank">RANK ' + pad(rank + 1) + '/' + pad(signals.length) + '</span>' +
        '<span class="card-category">[' + signal.category + ']</span>' +
      '</div>' +
      '<h2 class="card-headline">' + escapeHtml(signal.headline) + '</h2>' +
      '<p class="card-dek">' + escapeHtml(signal.dek) + '</p>' +
      '<div class="card-signature">' + sigBars(signal.metrics) + '</div>' +
      '<div class="card-footer">' +
        '<span class="card-ticker">' + escapeHtml(signal.ticker) + '</span>' +
        '<span class="card-tap-hint">Tap for dispatch →</span>' +
      '</div>' +
      '<div class="stamp pass">Pass</div>' +
      '<div class="stamp save">Signal</div>';

    if (depth === 0) {
      card.addEventListener("click", function (ev) {
        if (card.dataset.dragged === "1") {
          card.dataset.dragged = "0";
          return;
        }
        openSheet(signal);
      });
    }
    return card;
  }

  function pad(n) {
    return n < 10 ? "0" + n : String(n);
  }

  function escapeHtml(str) {
    var div = document.createElement("div");
    div.textContent = str;
    return div.innerHTML;
  }

  function attachDrag(card) {
    var startX = 0, startY = 0, dx = 0, dy = 0, dragging = false;
    var passStamp = card.querySelector(".stamp.pass");
    var saveStamp = card.querySelector(".stamp.save");

    function pointerDown(e) {
      dragging = true;
      card.classList.add("dragging");
      var p = point(e);
      startX = p.x; startY = p.y;
      card.setPointerCapture && e.pointerId != null && card.setPointerCapture(e.pointerId);
    }

    function pointerMove(e) {
      if (!dragging) return;
      var p = point(e);
      dx = p.x - startX;
      dy = p.y - startY;
      if (Math.abs(dx) > 6) card.dataset.dragged = "1";
      var rotate = dx / 18;
      card.style.transform = "translate(" + dx + "px," + dy + "px) rotate(" + rotate + "deg)";
      var progress = Math.min(Math.abs(dx) / 120, 1);
      if (dx > 0) {
        saveStamp.style.opacity = String(progress);
        passStamp.style.opacity = "0";
      } else {
        passStamp.style.opacity = String(progress);
        saveStamp.style.opacity = "0";
      }
    }

    function pointerUp() {
      if (!dragging) return;
      dragging = false;
      card.classList.remove("dragging");
      var threshold = 100;
      if (dx > threshold) {
        commit(card, "right");
      } else if (dx < -threshold) {
        commit(card, "left");
      } else {
        card.style.transform = "translateY(0px) scale(1)";
        passStamp.style.opacity = "0";
        saveStamp.style.opacity = "0";
      }
      dx = 0; dy = 0;
    }

    function point(e) {
      if (e.touches && e.touches[0]) return { x: e.touches[0].clientX, y: e.touches[0].clientY };
      return { x: e.clientX, y: e.clientY };
    }

    card.addEventListener("pointerdown", pointerDown);
    window.addEventListener("pointermove", pointerMove);
    window.addEventListener("pointerup", pointerUp);
  }

  function commit(card, direction) {
    var flyX = direction === "right" ? 900 : -900;
    var rotate = direction === "right" ? 26 : -26;
    card.style.transition = "transform 0.4s ease, opacity 0.4s ease";
    card.style.transform = "translate(" + flyX + "px, 40px) rotate(" + rotate + "deg)";
    card.style.opacity = "0";
    var index = parseInt(card.dataset.index, 10);
    setTimeout(function () {
      advance(index, direction === "right");
    }, 220);
  }

  function advance(index, saved) {
    var signal = signals[index];
    if (saved && signal) {
      var already = state.saved.some(function (s) { return s.ticker === signal.ticker; });
      if (!already) state.saved.push({ ticker: signal.ticker, headline: signal.headline });
    }
    state.cursor += 1;
    saveState();
    render();
  }

  function renderSavedChips() {
    els.savedChips.innerHTML = "";
    if (state.saved.length === 0) {
      els.savedChips.style.display = "none";
      return;
    }
    els.savedChips.style.display = "flex";
    state.saved.forEach(function (s) {
      var signal = signals.filter(function (x) { return x.ticker === s.ticker; })[0];
      var chip = document.createElement("button");
      chip.className = "saved-chip";
      chip.innerHTML = '<span class="dot"></span><span class="title">' + escapeHtml(s.headline) + '</span>';
      chip.addEventListener("click", function () {
        if (signal) openSheet(signal);
      });
      els.savedChips.appendChild(chip);
    });
  }

  function meterRow(label, value) {
    var pct = (value / 5) * 100;
    return (
      '<div class="meter-row">' +
        '<span class="meter-label">' + label + '</span>' +
        '<div class="meter-track"><div class="meter-fill" style="width:' + pct + '%"></div></div>' +
        '<span class="meter-value">' + value + '/5</span>' +
      '</div>'
    );
  }

  function openSheet(signal) {
    var isSaved = state.saved.some(function (s) { return s.ticker === signal.ticker; });
    els.sheetBody.innerHTML =
      '<div class="card-row">' +
        '<span class="card-rank">' + escapeHtml(signal.ticker) + '</span>' +
        '<span class="card-category">[' + escapeHtml(signal.category) + ']</span>' +
      '</div>' +
      '<h2>' + escapeHtml(signal.headline) + '</h2>' +
      '<p class="sheet-body">' + escapeHtml(signal.body) + '</p>' +
      '<div class="section-label">Why It Matters</div>' +
      '<p class="pull-quote">' + escapeHtml(signal.whyItMatters) + '</p>' +
      '<div class="section-label">Signal Read</div>' +
      '<div class="meters">' +
        meterRow("Reach", signal.metrics.reach) +
        meterRow("Velocity", signal.metrics.velocity) +
        meterRow("Relevance", signal.metrics.relevance) +
        meterRow("Cross-Platform", signal.metrics.crossPlatform) +
      '</div>' +
      '<div class="section-label">Original Sources</div>' +
      '<ul class="sources">' +
        signal.sources.map(function (s) {
          return '<li><a href="' + s.url + '" target="_blank" rel="noopener noreferrer"><span class="arrow">→</span>' + escapeHtml(s.label) + '</a></li>';
        }).join("") +
      '</ul>' +
      '<div class="sheet-actions">' +
        '<button class="pill pass" id="sheetPass">Pass</button>' +
        '<button class="pill save" id="sheetSave">' + (isSaved ? "Saved" : "Save Signal") + '</button>' +
      '</div>';

    document.getElementById("sheetPass").addEventListener("click", function () {
      closeSheet();
      var idx = signals.indexOf(signal);
      if (idx === state.cursor) advance(idx, false);
    });
    document.getElementById("sheetSave").addEventListener("click", function () {
      var already = state.saved.some(function (s) { return s.ticker === signal.ticker; });
      if (!already) state.saved.push({ ticker: signal.ticker, headline: signal.headline });
      saveState();
      closeSheet();
      var idx = signals.indexOf(signal);
      if (idx === state.cursor) advance(idx, true);
      else renderSavedChips();
    });

    els.scrim.classList.add("open");
    els.sheet.classList.add("open");
  }

  function closeSheet() {
    els.scrim.classList.remove("open");
    els.sheet.classList.remove("open");
  }

  els.scrim.addEventListener("click", closeSheet);
  els.sheetClose.addEventListener("click", closeSheet);

  els.passBtn.addEventListener("click", function () {
    var top = els.deck.querySelector('[data-depth="0"]');
    if (top) commit(top, "left");
  });
  els.saveBtn.addEventListener("click", function () {
    var top = els.deck.querySelector('[data-depth="0"]');
    if (top) commit(top, "right");
  });
  els.resetBtn.addEventListener("click", function () {
    state = { cursor: 0, saved: [] };
    saveState();
    render();
  });

  render();
})();
