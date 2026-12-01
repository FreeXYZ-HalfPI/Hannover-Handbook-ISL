/* SPDX-License-Identifier: GPL-3.0-or-later */
/* Copyleft 🄯 2026 ISL and contributors — the small ℹ / ⚠ / people icons in the text
   (tools/mkdocs_hooks.py, _marks): on hover or keyboard focus a tooltip says what the icon
   means; hovering the tinted sentence the icon belongs to shows it too. The tooltip lives on <body>,
   so a table that scrolls sideways does not cut it off. */
(function () {
  "use strict";
  var tip;

  function show(mark) {
    if (!tip) {
      tip = document.createElement("div");
      tip.className = "isl-tip";
      tip.setAttribute("role", "tooltip");
      document.body.appendChild(tip);
    }
    tip.textContent = mark.getAttribute("data-tip");
    tip.classList.add("is-on");
    var r = mark.getBoundingClientRect(), t = tip.getBoundingClientRect();
    var x = Math.min(Math.max(8, r.left + r.width / 2 - t.width / 2), window.innerWidth - t.width - 8);
    var y = r.top - t.height - 8;
    if (y < 8) y = r.bottom + 8;
    tip.style.left = x + "px";
    tip.style.top = y + "px";
  }
  function hide() { if (tip) tip.classList.remove("is-on"); }

  function init() {
    document.addEventListener("mouseover", function (e) {
      // hovering the icon or the tinted sentence it belongs to
      var m = e.target.closest && (e.target.closest(".isl-mark") ||
        (e.target.closest(".isl-note") && e.target.closest(".isl-note").querySelector(".isl-mark")));
      if (m) show(m); else hide();
    });
    document.addEventListener("focusin", function (e) { if (e.target.classList && e.target.classList.contains("isl-mark")) show(e.target); });
    document.addEventListener("focusout", hide);
    document.addEventListener("keydown", function (e) { if (e.key === "Escape") hide(); });
    window.addEventListener("scroll", hide, { passive: true });
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})();
