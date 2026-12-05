/* SPDX-License-Identifier: GPL-3.0-or-later */
/* Copyleft 🄯 2026 ISL and contributors — tables on the website.
   A link to a row of the folded sources list (#src-3) opens the list.
   Short cells (class isl-short, tools/mkdocs_hooks.py) stay on one line. If a table then
   is wider than the page, the column whose short cells have the most words (an address,
   not a phone number; the first column, usually the name, last of all) may wrap again, one column at a time, until it fits. */
(function () {
  "use strict";

  function fit(table) {
    var box = table.closest(".md-typeset__scrollwrap") || table;
    table.querySelectorAll(".isl-short--wrap").forEach(function (c) { c.classList.remove("isl-short--wrap"); });
    var guard = 0;
    while (box.scrollWidth > box.clientWidth + 1 && guard++ < 12) {
      var words = {}, count = {}, best = -1, bestScore = 0;
      table.querySelectorAll("tr").forEach(function (row) {
        Array.prototype.forEach.call(row.cells, function (cell, i) {
          if (!cell.classList.contains("isl-short") || cell.classList.contains("isl-short--wrap")) return;
          words[i] = (words[i] || 0) + cell.textContent.trim().split(/\s+/).length;
          count[i] = (count[i] || 0) + 1;
        });
      });
      Object.keys(words).forEach(function (i) {
        var score = (words[i] / count[i]) / (+i === 0 ? 10 : 1);   // the first column (the name) last
        if (score > bestScore) { bestScore = score; best = +i; }
      });
      if (best < 0) return;
      table.querySelectorAll("tr").forEach(function (row) {
        var cell = row.cells[best];
        if (cell && cell.classList.contains("isl-short")) cell.classList.add("isl-short--wrap");
      });
    }
  }

  function all() { document.querySelectorAll(".md-typeset table:not([class])").forEach(fit); }

  /* A source number [۳] points into the folded sources list: open it first. */
  function openTarget() {
    var id = decodeURIComponent(location.hash.slice(1));
    var el = id && document.getElementById(id);
    if (!el) return;
    var opened = false;
    for (var d = el.closest("details"); d; d = d.parentElement && d.parentElement.closest("details")) {
      if (!d.open) { d.open = true; opened = true; }
    }
    if (opened) el.scrollIntoView({ block: "center" });
  }

  var timer;
  function init() {
    all();
    openTarget();
    window.addEventListener("hashchange", openTarget);
    window.addEventListener("resize", function () { clearTimeout(timer); timer = setTimeout(all, 150); });
    if (document.fonts && document.fonts.ready) document.fonts.ready.then(all);
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})();
