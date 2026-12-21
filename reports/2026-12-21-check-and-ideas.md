# Check and improvement report — Persian handbook (ISL) — 2026-12-21

Prepared after v1.5.0 (student map). Covers what was checked, what was updated, what still needs a person, and ideas for next steps.

## 1. What was checked

| Check | Result |
|---|---|
| `mkdocs build --strict` | passes, no warnings |
| Search index (`tools/build_search.py`, `tools/check_search_index.py`) | rebuilt, up to date (both handbooks in one index) |
| External links (`tools/refresh.py`) | 389 checked, 371 answered 200; 18 only look broken to the automatic check (bot challenge, maintenance, or allowlisted) |
| Content size | 69 pages, about 72,000 words |
| Open ⚠️ items (counted from page text, legend lines excluded) | about 52 on 24 pages (ROADMAP said 41 on 21) |
| Release | v1.5.0 published as latest with PDF (includes the v1.4.1 mobile fixes, which were never released on their own) |

## 2. What was updated

- Source access dates refreshed on every row whose links answered 200; the review dates ("Last reviewed") were **not** changed, because they record that a person re-read the page.
- `tools/link-allowlist.txt`: added the German foreign-office hosts (`auswaertiges-amt.de`, `teheran`, `italien`, `luxemburg`, `managua`, `san-jose`, `vietnam` `.diplo.de`). They answer curl with a bot challenge (HTTP 400) but open normally in a browser (checked by hand on 2026-12-21).
- `ROADMAP.md`: status table brought up to date (pages, words, links, open ⚠️).

### Still needs a person

- **DAAD and Study in Germany** pages answered 503 ("maintenance") on 2026-12-21; their source rows keep the old access date. Re-run `python3 tools/refresh.py` in a few days and check these: `www2.daad.de/.../21148-scholarship-database/`, `study-in-germany.com/.../refugees/`, `study-in-germany.de/en/`.
- **⚠️ on the new map page:** Herrenhausen evening-ticket price (2023 list), Landesmuseum regular ticket price, and whether Sprengel's free Fridays cover the current special exhibition. Verify on the official sites.
- **Neues Rathaus dome lift** is seasonal (the city listed it as running 31 July to 31 October in 2026); the page says "seasonal" without dates.

## 3. Ideas for improvement

Ordered by value for students against effort. Effort: S = hours, M = a day or two, L = a week or more.

### A. The student map (new feature, next steps)

1. **One "all places" link (S).** Create a public Google My Maps list with the 13 places and link it next to the map, so students open every place in one tap and save the whole list to their own Google Maps. The per-place links stay as the fallback.
2. **More map layers (M).** Same schematic map, switchable themes: official offices (Anmeldung, Ausländerbehörde, Servicecenter), cheap groceries and Mensa, Persian-speaking doctors (ISL page 63), sports and Hochschulsport. Students mostly need "where do I go for X", not only free fun.
3. **Single source for places (M).** Today the places live in `tools/build_map.py` and again in the page text, and the Persian and English pages are written separately. Move them to one data file (name, coordinates, category, cost, hours, source, translations) and generate the SVG and the list from it, so map and list cannot drift apart and a new place is one entry.
4. **Better on phones (S–M).** The SVG shrinks to about a third on a 375 px screen. Add tap-to-zoom (it is already a link to the full SVG), or a larger-label mobile variant, and a dark-mode variant.
5. **Per-place "last verified" date and owner (S).** Prices and hours change (Herrenhausen evening ticket and Landesmuseum day ticket are still marked ⚠️). Add a date per place and put the map page into the monthly calendar of things to re-check.
6. **Seasonal and free-event layer (M).** Christmas markets, Maschseefest, Fête de la Musique, free Open-Air events, with months, as the page *Annual calendar* already lists dates but without places.
7. **Community side (S, outside the repo).** ISL could host a monthly language café ("Chai & German") and list it on the map as a 🔵 place; it directly serves "international students should be able to visit locals".

### B. Quality and tooling

8. **Link check cannot see bot-protected sites (M).** The German foreign-office sites (`auswaertiges-amt.de`, `*.diplo.de`) now answer curl with a bot challenge, so 11–13 links per repo show as broken. They are allowlisted by hand today. Option: a monthly check with a headless browser for the allowlisted hosts, so a truly dead link is still found.
9. **`tools/refresh.py` stops on the first non-200 (S).** One temporary 503 (DAAD maintenance today) blocks every date update. Let it finish, update the rows that passed, and print the failures.
10. **CI guards for the new generated files (S).** Add to the existing workflows: fail if `tools/build_map.py` output differs from the committed SVG, and keep the existing search-index check. Also a check that every page appears in its section README and in `handbook/README.md`.
11. **Release automation (M).** Releases are cut by hand (PDF build, draft, publish) and v1.4.1 was nearly forgotten. A tag-triggered `release-pdf.yml` that builds both PDFs and attaches them, with notes taken from the CHANGELOG section, removes that step.
12. **Material for MkDocs end of life on 2027-05-05 (L).** Plan the move to Zensical now: try the build on a branch, list which hooks (`mkdocs_hooks.py`, search hooks, overrides) break, decide by March 2027.
13. **⚠️ burn-down (M).** Counting from page text, there are more open ⚠️ than ROADMAP claimed (about 52 on 24 pages in the Persian handbook, 65 on 36 in the English one; ROADMAP said 41 and 56). Generate the count automatically in `tools/reviewers.py` and show it in `REVIEWERS.md`, so ROADMAP numbers stop going stale.

### C. Content

14. **A "student budget" page (M).** One place for everything free or cheap: Kulturticket and Theaterflatrate, museum free Fridays, Mensa prices, Hochschulsport rates, cheap supermarkets, free events calendar. The map becomes the visual front door of that page.
15. **Search synonyms for the map (S).** Add "map", "Karte", "نقشه", "Sprachcafé", "کافه زبان", "free", "رایگان" to the search intents so the map is found by need, not only by title.
16. **Meeting locals (M).** A short page on how to use a language café and Tandem (what to say, what to bring, what to expect), linked from each 🔵 place. This is the part students are least sure how to start.
17. **Accessibility of the map (S).** Add a text version of the map (the list already is one) and note step-free access per place where the city publishes it.
