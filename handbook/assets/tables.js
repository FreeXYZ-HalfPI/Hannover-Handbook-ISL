/* SPDX-License-Identifier: GPL-3.0-or-later */
/* Copyleft 🄯 2026 ISL and contributors — tables on the website.
   Short cells (class isl-short, tools/mkdocs_hooks.py) stay on one line. If a table then
   is wider than the page, the column whose short cells have the most words (an address,
   not a phone number; the first column, usually the name, last of all) may wrap again, one column at a time, until it fits. */
(function () {
  "use strict";

  function fit(table) {
    table.querySelectorAll(".isl-short--wrap").forEach(function (c) { c.classList.remove("isl-short--wrap"); });
    var guard = 0;
    while (table.scrollWidth > table.clientWidth + 1 && guard++ < 12) {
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

  var timer;
  function init() {
    all();
    window.addEventListener("resize", function () { clearTimeout(timer); timer = setTimeout(all, 150); });
    if (document.fonts && document.fonts.ready) document.fonts.ready.then(all);
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})();
