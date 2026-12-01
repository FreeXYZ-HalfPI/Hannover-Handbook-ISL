# SPDX-License-Identifier: GPL-3.0-or-later
# Copyleft 🄯 2026 ISL and contributors
"""MkDocs hooks that turn the GitHub Markdown in handbook/ into the website.

The files stay written for GitHub; only the built site changes:
- GitHub alerts (> [!TIP] ...) become Material admonitions with Persian titles.
- The disclaimer box that tools/disclaimer.py puts on every page is collapsed,
  with its warning and last-updated date kept in the visible title.
- Links that leave handbook/ (CHANGELOG, LICENSE, README, the PDF) point to
  GitHub; the Handbook Searcher is copied into the site under searcher/.
- Section titles in the navigation come from each section's README heading;
  the start page is called «صفحه اصلی».
- Under «۷. تجربه دانشجویان (غیررسمی)» on every page a comment box is added
  (utterances, assets/comments.js): each comment is stored as a GitHub issue
  comment in this repository, so feedback stays there and reaches the team.
"""
import html as htmllib
import json
import posixpath
import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
GITHUB = "https://github.com/FreeXYZ-HalfPI/Hannover-Handbook-ISL"

ALERTS = {
    "NOTE": ("note", "یادداشت"),
    "TIP": ("tip", "نکته"),
    "IMPORTANT": ("info", "مهم"),
    "WARNING": ("warning", "هشدار"),
    "CAUTION": ("danger", "احتیاط"),
}
ALERT = re.compile(r"^> \[!(NOTE|TIP|IMPORTANT|WARNING|CAUTION)\][ \t]*\n((?:>.*\n?)*)", re.M)
DISCLAIMER = re.compile(r"<!-- disclaimer:start -->\n(.*?)<!-- disclaimer:end -->", re.S)
LINK = re.compile(r"(\]\()([^)\s#]+)(#[^)\s]*)?\)")


def _admonition(kind, body, collapsed=False, css=""):
    """Indent a blockquote body under an admonition; a leading ### line becomes its title."""
    lines = [re.sub(r"^> ?", "", line) for line in body.rstrip("\n").split("\n")]
    marker, title = ALERTS[kind]
    if lines and lines[0].startswith("### "):
        title = lines.pop(0)[4:].strip()
        while lines and not lines[0].strip():
            lines.pop(0)
    title = title.replace('"', "'")
    head = f'{"???" if collapsed else "!!!"} {marker}{" " + css if css else ""} "{title}"'
    return head + "\n" + "\n".join(("    " + line) if line.strip() else "" for line in lines) + "\n\n"


def _disclaimer(match):
    """The disclaimer box moves to the end of the page as a quiet «about this page» block
    (its first sentence is also offered, folded, under the title: see _page_head).
    Other alerts in the box (e.g. the medical disclaimer) stay on top as usual."""
    block = match.group(1)
    first = ALERT.search(block)
    if not first:
        return block
    lines = [re.sub(r"^> ?", "", line) for line in first.group(2).rstrip("\n").split("\n")]
    headings = [line[4:].strip() for line in lines if line.startswith("### ")]
    paras = [line.strip() for line in lines if line.strip() and not line.startswith("### ")]
    title = re.sub(r"^\W+", "", headings[0]) if headings else ""
    updated = next((h for h in headings[1:] if DATE.search(h)), "")
    links = next((p for p in paras if p.startswith("💬")), "")
    rest = [p for p in paras if p is not links]
    out = ['<div class="isl-about" id="isl-about" markdown="1">', ""]
    if title:
        out += [f"**{title}.** {rest.pop(0) if rest else ''}", "{: .isl-about__lead }", ""]
    if links:   # «💬 درباره این صفحه: [🐞 …](…) · [💡 …](…)» → a row of quiet buttons
        found = re.findall(r"\[([^\]]+)\]\(([^)]+)\)", links)
        out += [" ".join(f"[{re.sub(r'^[^\w]+', '', t).strip()}]({u})" for t, u in found),
                "{: .isl-about__links }", ""]
    out += [_about_tiles(updated, rest), ""]
    out += ["</div>", ""]
    _about[0] = "\n".join(out) + "\n"
    return ALERT.sub(lambda m: _admonition(m.group(1), m.group(2)), block[first.end():])


ICON = {   # small line icons (Feather, MIT) for the «about this page» tiles
    "clock": '<circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/>',
    "list": '<line x1="8" y1="6" x2="21" y2="6"/><line x1="8" y1="12" x2="21" y2="12"/><line x1="8" y1="18" x2="21" y2="18"/><line x1="3" y1="6" x2="3.01" y2="6"/><line x1="3" y1="12" x2="3.01" y2="12"/><line x1="3" y1="18" x2="3.01" y2="18"/>',
    "eye": '<path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"/><circle cx="12" cy="12" r="3"/>',
    "send": '<line x1="22" y1="2" x2="11" y2="13"/><polygon points="22 2 15 22 11 13 2 9 22 2"/>',
    "unlock": '<rect x="3" y="11" width="18" height="11" rx="2" ry="2"/><path d="M7 11V7a5 5 0 0 1 9.9-1"/>',
    "bell": '<path d="M18 8A6 6 0 0 0 6 8c0 7-3 9-3 9h18s-3-2-3-9"/><path d="M13.73 21a2 2 0 0 1-3.46 0"/>',
    "info": '<circle cx="12" cy="12" r="10"/><line x1="12" y1="16" x2="12" y2="12"/><line x1="12" y1="8" x2="12.01" y2="8"/>',
}
MD_LINK = re.compile(r"\[([^\]]+)\]\(([^)\s]+)\)")


def _svg(name):
    return (f'<svg class="isl-ico" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" '
            f'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">{ICON[name]}</svg>')


def _gh(url):
    """A link of the disclaimer box, made absolute: ../../CHANGELOG.md → GitHub."""
    return url if re.match(r"^[a-z]+:", url) else f"{GITHUB}/blob/main/{url.rsplit('/', 1)[-1]}"


def _about_tiles(updated, paras):
    """The facts at the end of the page as four small tiles: last update, how to follow
    changes, the licence, and (added by _meta_alert) the key to the marks."""
    def tile(icon, title, body):
        return (f'<div class="isl-tile"><p class="isl-tile__k">{_svg(icon)}{title}</p>{body}</div>')
    tiles = []
    if updated:
        tiles.append(tile("clock", "آخرین به‌روزرسانی", f'<p class="isl-tile__v">{_date(DATE.search(updated))}</p>'))
    for para in paras:
        links = MD_LINK.findall(para)
        if para.startswith("کپی‌لفت"):
            lic = links[0] if links else ("GNU GPL", "../../LICENSE")
            tiles.append(tile("unlock", "مجوز آزاد",
                              '<p>آزاد برای استفاده، پخش و تغییر</p>'
                              f'<p><a href="{_gh(lic[1])}">{lic[0]}</a></p>'
                              '<p class="isl-tile__note">کپی‌لفت 🄯 ISL و مشارکت‌کنندگان</p>'))
        elif "باخبر" in para:
            items = []
            for text, url in links:
                icon = "send" if "t.me" in url else "list"
                items.append(f'<li><a href="{_gh(url)}">{_svg(icon)}{re.sub(r"\s*\(CHANGELOG\)", "", text)}</a></li>')
            if "Watch" in para:
                items.insert(1, f'<li><a href="{GITHUB}">{_svg("eye")}پیگیری در GitHub</a></li>')
            items.sort(key=lambda li: "t.me" not in li)   # the Telegram channel first
            tiles.append(tile("bell", "باخبر شوید", f'<ul class="isl-tile__links">{"".join(items)}</ul>'))
    return f'<div class="isl-tiles" data-search-exclude>{"".join(tiles)}<!--isl-legend--></div>'


SIGNATURE = re.compile(r"\n-{3,}\s*\n+> تهیه و تنظیم: \*\*(.+?)\*\*\s*\n(?:>\s*\n)?> \*(.+?)\*\s*\n(?:>\s*\n)?> \*(.+?)\*\s*(?=\n|$)")


def _signature(m):
    """«تهیه و تنظیم: ISL» with its German and English names → one quiet signature line:
    a monogram, the Persian name, and the German name (the English one on hover)."""
    fa, de, en = (x.strip() for x in m.groups())
    return (f'<div class="isl-sign" data-search-exclude><span class="isl-sign__mark" aria-hidden="true">ISL</span>'
            f'<p><span class="isl-sign__by">تهیه و تنظیم</span><strong>{fa}</strong>'
            f'<span class="isl-sign__de" lang="de" dir="ltr" title="{htmllib.escape(en)}">{re.sub(r"\s*\(ISL\)$", "", de)}</span></p></div>')


MONTHS = ["ژانویه", "فوریه", "مارس", "آوریل", "مه", "ژوئن", "ژوئیه", "اوت", "سپتامبر", "اکتبر", "نوامبر", "دسامبر"]
DATE = re.compile(r"(\d{4})-(\d{2})-(\d{2})")
_about = [""]


def _date(m):
    """2026-10-23 → «۲۳ اکتبر ۲۰۲۶» (ISO dates break apart in right-to-left text)."""
    y, mo, d = int(m.group(1)), int(m.group(2)), int(m.group(3))
    fa = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")
    return f'<time datetime="{m.group(0)}">{str(d).translate(fa)} {MONTHS[mo - 1]} {str(y).translate(fa)}</time>'


def _outside_link(page, config):
    """Rewrite relative links that leave docs_dir to GitHub (or to the copied searcher)."""
    docs = Path(config["docs_dir"]).resolve()
    src_dir = posixpath.dirname(page.file.src_uri)

    def fix(match):
        target, anchor = match.group(2), match.group(3) or ""
        if re.match(r"^[a-z][a-z0-9+.-]*:", target, re.I) or target.startswith("/"):
            return match.group(0)
        full = (docs / src_dir / target).resolve()
        try:
            full.relative_to(docs)
            return match.group(0)
        except ValueError:
            pass
        rel = full.relative_to(ROOT).as_posix()
        if rel.startswith("search/"):
            url = config["site_url"].rstrip("/") + "/searcher/"
        elif rel.endswith(".pdf"):
            url = f"{GITHUB}/releases/latest/download/{rel.rsplit('/', 1)[-1]}"
        else:
            url = f"{GITHUB}/blob/main/{rel}"
        return f"{match.group(1)}{url}{anchor})"

    return fix


# --- Look and feel: home page hero, section cards, compact page header -------------
HERO = {'pdf': 'ISL-Handbook-Living-in-Hannover.pdf', 'home_start': '07-resources/54-checklist/', 'eyebrow': 'دانشگاه لایبنیتس هانوفر · انجمن دانشجویان ایرانی (ISL)', 'title': 'کتابچه راهنمای زندگی و تحصیل در هانوفر', 'sub': 'Living in Hannover — A Practical Handbook', 'lead': 'راهنمای عملی و قدم\u200cبه\u200cقدم برای دانشجویان تازه\u200cوارد: هر کار اداری به ترتیب، با منبع رسمی و تاریخ بررسی.', 'start': 'از کجا شروع کنم؟', 'pdf_label': '📥 دانلود PDF', 'pages': 'صفحه', 'sections': 'بخش', 'free': 'رایگان و کپی\u200cلفت', 'pagesword': 'صفحه', 'digits': True, 'cards_title': 'بخش\u200cها'}
ICONS = {"01": "🧳", "02": "🎓", "03": "🏛️", "04": "🏠", "05": "💼", "06": "🤝", "07": "📚", "08": "🏷️", "09": "📥"}
_cards = []


def _num(n):
    text = str(n)
    return text.translate(str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")) if HERO["digits"] else text


META_KEYS = ("**تاریخ آخرین بررسی:**", "**Last reviewed:**")
LEGEND = re.compile(r" · (\*\*(?:راهنما|Key):\*\*.*)$")
META_PART = re.compile(r"\*\*([^*]+):\*\*\s*(.*)")


def _meta_alert(kind, body):
    """The 'last reviewed / section / key' tip on every page becomes one quiet line under
    the title; the key to the ⚠️/ℹ️ marks goes to the «about this page» block at the end."""
    if kind != "TIP":
        return None
    lines = [re.sub(r"^> ?", "", line).strip() for line in body.rstrip("\n").split("\n")]
    text = " ".join(line for line in lines if line)
    if not text.startswith(META_KEYS):
        return None
    legend = LEGEND.search(text)
    if legend:
        text = text[: legend.start()]
        key = re.sub(r"^\*\*[^*]+:\*\*\s*", "", legend.group(1))
        marks = (f'<li><span class="isl-key">{_mark("warn", WARN_DEFAULT)}</span>نیازمند تأیید یا تکمیل</li>'
                 f'<li><span class="isl-key">{_mark(*INFO_DEFAULT)}</span>توضیح تکمیلی</li>'
                 f'<li><span class="isl-key">{_mark("people", EXPERIENCE)}</span>تجربه دانشجویان</li>'
                 '<li class="isl-tile__hint">موس را روی هر آیکون نگه دارید تا توضیحش را ببینید.</li>')
        _about[0] = _about[0].replace("<!--isl-legend-->", f'<div class="isl-tile"><p class="isl-tile__k">{_svg("info")}نشانه‌ها</p><ul class="isl-tile__marks">{marks}</ul></div>', 1)
    parts = []
    for part in text.split(" · "):
        m = META_PART.match(part.strip())
        if not m:
            parts.append(part.strip())
            continue
        key, value = m.group(1), DATE.sub(_date, m.group(2))
        if key.startswith(("تاریخ آخرین بررسی", "Last reviewed")):
            parts.append(f"بررسی‌شده: {value}")
        elif key.startswith(("بخش", "Section")):
            parts.append(value)
        elif "منابع" in key or "Accessed" in key:
            parts.append(f"منابع: {value}")
        else:
            parts.append(f"{key}: {value}")
    return " · ".join(parts) + "\n{: .isl-meta }\n\n"


STAGES = [
    ("🧳", "قبل و بعد از رسیدن", ["01"]),
    ("🎓", "دانشگاه", ["02", "03"]),
    ("🏠", "زندگی در هانوفر", ["04", "06"]),
    ("💼", "کار و آینده", ["05"]),
    ("📚", "مرجع و دانلود", ["07", "08", "09"]),
]
SITUATIONS = [
    ("🛫", "هنوز درخواست پذیرش نداده‌ام", "01-arriving-in-hannover/01-application-uni-assist/"),
    ("📄", "پذیرش دارم و هنوز در ایران‌ام", "01-arriving-in-hannover/02-before-arrival-visa/"),
    ("📍", "تازه به هانوفر رسیده‌ام", "07-resources/54-checklist/"),
    ("🎓", "تحصیلم دارد تمام می‌شود", "05-work-finance-career/46-after-graduation/"),
    ("🚑", "وضعیت اضطراری", "04-everyday-life/37-emergency/"),
]
FIRST_WEEK = [
    ("تأییدیه صاحبخانه بگیرید", "Wohnungsgeberbestätigung", "01-arriving-in-hannover/05-anmeldung/"),
    ("نوبت بگیرید و Anmeldung کنید", "حداکثر دو هفته پس از نقل‌مکان", "01-arriving-in-hannover/05-anmeldung/"),
    ("سیم‌کارت بخرید", "تا بانک و ادارات بتوانند تماس بگیرند", "01-arriving-in-hannover/08-sim-internet/"),
    ("بیمه درمانی را ثبت کنید", "بیمه دولتی و ارسال M10", "01-arriving-in-hannover/07-health-insurance/"),
    ("ثبت‌نام نهایی دانشگاه", "Immatrikulation", "02-starting-your-studies/12-admission-enrolment/"),
]
SEARCH_BTN = ('<button type="button" class="isl-search-btn" data-isl-search>'
              '<span class="isl-search-btn__icon" aria-hidden="true">🔍</span>'
              '<span class="isl-search-btn__text">جست‌وجو در کتابچه<span class="isl-search-btn__hint"> — مثلاً «بیمه»، «Anmeldung»، «سیم‌کارت»</span></span></button>')
_tree = {}


def _short(title):
    """Page title for the tree: without the German/English tail after a dash."""
    return re.split(r"\s+[—–]\s+", title, maxsplit=1)[0].strip()


def _tree_html():
    by_folder = {c[4]: c for c in _cards}
    branches = ""
    for icon, label, folders in STAGES:
        sections = ""
        for f in folders:
            if f not in by_folder:
                continue
            title, url, count, sicon, _ = by_folder[f]
            title = re.sub(r"^بخش\s*\S+\s*[—–-]\s*", "", title)
            items = "".join(f'<li><a href="{u}">{t}</a></li>' for t, u in _tree.get(f, []))
            sections += (f'<li><details><summary><span class="isl-tree__icon">{sicon}</span>'
                         f'<a class="isl-tree__sec" href="{url}">{title}</a></summary>'
                         f'<ul class="isl-tree__pages">{items}</ul></details></li>')
        branches += (f'<li class="isl-tree__stage"><span class="isl-tree__label">{icon} {label}</span>'
                     f'<ul>{sections}</ul></li>')
    return (
        '<h2 class="isl-block-title" id="map">🗺️ نقشه کتابچه</h2>'
        '<p class="isl-block-note">هر شاخه را باز کنید؛ لازم نیست همه را بخوانید. فقط همان‌جا بروید که الان به آن نیاز دارید.</p>'
        f'<nav class="isl-tree" aria-label="نقشه کتابچه"><div class="isl-tree__root">📖 کتابچه</div><ul>{branches}</ul></nav>'
    )


def _hero():
    pdf = f"{GITHUB}/releases/latest/download/{HERO['pdf']}"
    week = "".join(
        f'<li><a class="isl-step" href="{u}"><span class="isl-step__n">{_num(i)}</span>'
        f'<span class="isl-step__body"><strong>{t}</strong><small>{d}</small></span></a></li>'
        for i, (t, d, u) in enumerate(FIRST_WEEK, 1)
    )
    chips = "".join(f'<a class="isl-chip" href="{u}"><span aria-hidden="true">{i}</span> {t}</a>' for i, t, u in SITUATIONS)
    return (
        '<section class="isl-hero">'
        f'<p class="isl-hero__eyebrow">{HERO["eyebrow"]}</p>'
        f'<h1>{HERO["title"]}</h1>'
        f'<p class="isl-hero__sub" dir="ltr">{HERO["sub"]}</p>'
        '<p class="isl-hero__lead">نگران نباشید؛ لازم نیست همه‌چیز را همین حالا بدانید. '
        'اینجا هر کار اداری قدم‌به‌قدم و به ترتیب آمده است — هر بار فقط یک قدم.</p>'
        f'{SEARCH_BTN}'
        '<p class="isl-hero__actions">'
        f'<a class="md-button" href="{HERO["home_start"]}">{HERO["start"]}</a> '
        f'<a class="md-button md-button--ghost" href="{pdf}">{HERO["pdf_label"]}</a></p>'
        '</section>'
        '<h2 class="isl-block-title" id="situation">📍 الان در کدام مرحله‌اید؟</h2>'
        f'<div class="isl-chips">{chips}</div>'
        '<h2 class="isl-block-title" id="first-week">🚀 هفته اول: فقط این ۵ کار</h2>'
        '<p class="isl-block-note">بقیه کارها بعداً می‌رسند. همین پنج‌تا را که انجام دهید، شروع خوبی دارید.</p>'
        f'<ol class="isl-steps">{week}</ol>'
        + _tree_html()
    )


def _calm_home(html):
    """Home page: the long book index repeats the map above it, and the long start list is folded."""
    index = re.search(r'<h2 id="[^"]*">\s*فهرست کتابچه.*?</h2>', html, re.S)
    if index:
        nxt = html.find("<h2", index.end())
        html = html[: index.start()] + (html[nxt:] if nxt != -1 else "")
    start = re.search(r'(<h2 id="[^"]*">\s*از کجا شروع کنم.*?</h2>)\s*(<ul>.*?</ul>)', html, re.S)
    if start:
        folded = f'{start.group(1)}<details class="isl-more"><summary>همه موقعیت‌ها و میان‌برها</summary>{start.group(2)}</details>'
        html = html[: start.start()] + folded + html[start.end():]
    return html


H2 = re.compile(r'<h2 id="([^"]*)">([۰-۹0-9]+)\.\s*')
PROCEDURE = re.compile(r'(<h2 id="[^"]*">(?:(?!</h2>).)*مراحل(?:(?!</h2>).)*</h2>\s*)<ol>', re.S)
SOURCES = re.compile(r'<h2 id="[^"]*">(?:(?!</h2>).)*منابع و پیوندهای رسمی(?:(?!</h2>).)*</h2>', re.S)
META_P = re.compile(r'<p class="isl-meta">(.*?)</p>\s*', re.S)


def _section_end(html, start):
    nxt = html.find("<h2", start)
    return len(html) if nxt == -1 else nxt


def _page_head(html):
    """Under the title: one quiet line (reviewed · section · sources) and the red folded
    «this is a guide, not official advice» note. The disclaimer is then shown only there,
    not again in the «about this page» box at the end."""
    meta = META_P.search(html)
    if not meta:
        return html
    html = html[: meta.start()] + html[meta.end():]
    about = re.search(r'<p class="isl-about__lead">(.*?)</p>', html, re.S)
    note = ""
    if about:
        lead = about.group(1)
        first = re.match(r"\s*<strong>(.*?)\.?</strong>\s*", lead, re.S)
        title = first.group(1) if first else "این کتابچه فقط راهنماست — نه قانون و نه مشاوره رسمی"
        rest = lead[first.end():] if first else lead
        note = ('<details class="isl-warn"><summary><span class="isl-warn__icon" aria-hidden="true">⚠</span>'
                f'<span>{title}</span></summary><p>{rest}</p></details>')
        html = html[: about.start()] + html[about.end():]
    head = f'<div class="isl-pagehead"><p class="isl-meta">{meta.group(1)}</p>{note}</div>'
    h1 = html.find("</h1>")
    return html if h1 == -1 else html[: h1 + 5] + head + html[h1 + 5:]


def _reading(html):
    """Calmer body: numbered headings, the steps as a timeline, the sources folded."""
    html = H2.sub(lambda m: f'<h2 id="{m.group(1)}"><span class="isl-n">{m.group(2)}.</span> ', html)
    html = PROCEDURE.sub(r'\1<ol class="isl-procedure">', html, count=1)
    src = SOURCES.search(html)
    if src:
        end = _section_end(html, src.end())
        body = html[src.end():end]
        hr = body.rfind("<hr")
        tail = ""
        if hr != -1:
            body, tail = body[:hr], body[hr:]
        rows = max(len(re.findall(r"<tr>", body)) - 1, 0)
        label = f"فهرست {_num(rows)} منبع و نتیجه بررسی پیوندها" if rows else "فهرست منابع"
        html = (html[: src.end()] + f'<details class="isl-sources"><summary>{label}</summary>{body}</details>'
                + tail + html[end:])
    return html


def on_page_markdown(markdown, page, config, files, **kwargs):
    # Home page: one column. Reading pages: section menu on one side, «on this page» on the other.
    if page.file.src_uri == "README.md":
        hide = list(page.meta.get("hide", []))
        hide += [h for h in ("toc", "navigation") if h not in hide]
        page.meta["hide"] = hide
    _about[0] = ""
    markdown = DISCLAIMER.sub(_disclaimer, markdown)
    markdown = ALERT.sub(lambda m: _meta_alert(m.group(1), m.group(2)) or _admonition(m.group(1), m.group(2)), markdown)
    sign = SIGNATURE.search(markdown)
    if sign and _about[0]:   # the «تهیه و تنظیم» line closes the «about this page» box
        markdown = markdown[: sign.start()] + markdown[sign.end():]
        _about[0] = _about[0][: _about[0].rfind("</div>")] + _signature(sign) + "\n\n</div>\n"
    if _about[0]:
        markdown = markdown.rstrip("\n") + "\n\n" + _about[0]
    return LINK.sub(_outside_link(page, config), markdown)


EXPERIENCES = re.compile(r'<h2 id="[^"]*">\s*۷\.\s*تجربه دانشجویان.*?</h2>', re.S)

COMMENTS = """
<div class="isl-comments" id="isl-comments" data-repo="{repo}">
<p><strong>💬 تجربه یا نظر شما</strong></p>
<p>تجربه، نکته یا اصلاحیه‌تان درباره این صفحه را همین‌جا بنویسید. نظر شما <strong>عمومی</strong> است و با <strong>نام کاربری GitHub شما</strong> به‌صورت یک نظر در <a href="{github}/issues?q=is%3Aissue+label%3A%22%F0%9F%92%AC+comments%22">Issueهای مخزن</a> ثبت می‌شود؛ تیم ISL آن را می‌بیند. اطلاعات شخصی (آدرس، شماره پرونده، پاسپورت) و جزئیات شناسایی‌کننده در موضوع‌های حساس (کنسولی، وظیفه، اقامت) ننویسید. <a href="{github}/blob/main/COMMENTS.md">قواعد بخش نظرها</a>.</p>
<p><em>این بخش غیررسمی است: هر نظر تجربه یک نفر است، نه قانون و نه مشاوره رسمی. تاریخ و منبع را بنویسید.</em></p>
<p><button type="button" class="md-button md-button--primary isl-comments-load">💬 نمایش نظرها و نوشتن نظر</button><br><small>با کلیک، مرورگر شما به utteranc.es و GitHub وصل می‌شود؛ پیش از آن هیچ درخواستی فرستاده نمی‌شود. حساب GitHub لازم است؛ اگر حساب ندارید از <a href="{form}">فرم ثبت تجربه</a> استفاده کنید.</small></p>
<div class="isl-comments-box"></div>
<noscript><p>برای دیدن و نوشتن نظرها جاوااسکریپت لازم است؛ یا از <a href="{form}">فرم ثبت تجربه</a> استفاده کنید.</p></noscript>
</div>
"""


def on_page_content(html, page, config, files, **kwargs):
    """Home: hero and map. Reading pages: calm header and body. Every page: the comment
    box at the end of the «تجربه دانشجویان» section."""
    home = page.file.src_uri == "README.md"
    if home:
        html = re.sub(r"<h1[^>]*>.*?</h1>", lambda m: _hero(), html, count=1, flags=re.S)
        html = _calm_home(html)
    else:
        html = _page_head(html)
    heading = EXPERIENCES.search(html)
    if heading:
        cut = _section_end(html, heading.end())
        for end in ("<hr", '<div class="isl-about"'):   # inside the section, above the page footer
            pos = html.find(end, heading.end(), cut)
            if pos != -1:
                cut = pos
        form = f"{GITHUB}/issues/new?template=experience.md&title=%5Bhandbook/{page.file.src_uri}%5D%20"
        box = COMMENTS.format(repo=GITHUB.split("github.com/")[1], github=GITHUB, form=form)
        html = html[:cut] + box + html[cut:]
    return html if home else _reading(html)


def on_nav(nav, config, files, **kwargs):
    """Name each section after its README heading, without the English part in brackets."""
    docs = Path(config["docs_dir"])
    _cards.clear()
    _tree.clear()
    for item in nav.items:
        if item.is_page and item.file.src_uri == "README.md":
            item.title = "صفحه اصلی"
        if not item.is_section or not item.children:
            continue
        index = next((c for c in item.children if c.is_page and c.file.src_uri.endswith("README.md")), None)
        if index is None:
            continue
        folder = index.file.src_uri.split("/")[0][:2]
        count = len([c for c in item.children if c.is_page and not c.file.src_uri.endswith("README.md")])
        _cards.append([item.title, index.url, count, ICONS.get(folder, "📄"), folder])
        _tree[folder] = []
        for child in item.children:
            if child.is_page and not child.file.src_uri.endswith("README.md"):
                head = (docs / child.file.src_uri).read_text(encoding="utf-8").split("\n", 1)[0]
                _tree[folder].append((_short(head.lstrip("# ").strip()), child.url))
        first = (docs / index.file.src_uri).read_text(encoding="utf-8").split("\n", 1)[0]
        title = re.sub(r"\s*\(.*\)\s*$", "", first.lstrip("# ").strip())
        if title:
            item.title = title
            _cards[-1][0] = title
    return nav


# --- Sources as numbered notes, like Wikipedia ---------------------------------------
# «(<a>LUH – …</a>؛ <a>…</a>)» in the text and a table cell that only holds links become
# small numbers [۳] that jump to row ۳ of «منابع و پیوندهای رسمی» at the end of the page.
# A PDF gets a «PDF» mark; a source that did not open on the check day (❌/⚠️ in the
# «نتیجه بررسی» column) a warning mark. Done after the search index has read the page.
SRC_HEAD = re.compile(r'<h2 id="[^"]*">(?:(?!</h2>).)*منابع و پیوندهای رسمی(?:(?!</h2>).)*</h2>', re.S)
A_TAG = re.compile(r'<a href="(https?://[^"]+)"[^>]*>(.*?)</a>', re.S)
SEP = r'\s*[؛،;,]\s*'
CITE_GROUP = re.compile(r'\s*\(\s*((?:<a href="https?://[^"]+"[^>]*>(?:(?!</a>).)*</a>)(?:' + SEP + r'<a href="https?://[^"]+"[^>]*>(?:(?!</a>).)*</a>)*)\s*\)', re.S)
CELL_LINKS = re.compile(r'(<td[^>]*>)\s*((?:<a href="https?://[^"]+"[^>]*>(?:(?!</a>).)*</a>)(?:' + SEP + r'<a href="https?://[^"]+"[^>]*>(?:(?!</a>).)*</a>)*)\s*(</td>)', re.S)
FA_DIGITS = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")


def _key(url):
    return htmllib.unescape(url).split("#")[0].rstrip("/")


def _plain(fragment):
    return re.sub(r"\s+", " ", htmllib.unescape(re.sub(r"<[^>]+>", "", fragment))).strip()


def _sources(html):
    """Rows of the sources table: url → (number, name, publisher, problem?). Rows get an id."""
    head = SRC_HEAD.search(html)
    if not head:
        return html, {}
    start = html.find("<table", head.end())
    nxt = html.find("<h2", head.end())
    if start == -1 or (nxt != -1 and start > nxt):
        return html, {}
    end = html.find("</table>", start)
    table, found = html[start:end], {}

    def row(m):
        cells = re.findall(r"<td[^>]*>(.*?)</td>", m.group(1), re.S)
        link = A_TAG.search(cells[1]) if len(cells) > 1 else None
        if not link:
            return m.group(0)
        num = _plain(cells[0]).translate(DIGITS)
        if not num.isdigit():
            return m.group(0)
        status = _plain(cells[-1])
        found.setdefault(_key(link.group(1)), (int(num), _plain(link.group(2)), _plain(cells[2]) if len(cells) > 2 else "",
                                              "❌" in status or "⚠" in status))
        return f'<tr id="src-{num}">{m.group(1)}</tr>'

    table = re.sub(r"<tr>(.*?)</tr>", row, table, flags=re.S)
    return html[:start] + table + html[end:], found


def _cite_links(group, found):
    out = []
    links = sorted(A_TAG.finditer(group), key=lambda m: found.get(_key(m.group(1)), (999,))[0])
    for m in links:
        url, text = m.group(1), _plain(m.group(2))
        hit = found.get(_key(url))
        pdf = url.lower().split("?")[0].endswith(".pdf") or "(PDF)" in text
        if hit:
            num, name, publisher, bad = hit
            href, label = f"#src-{num}", f"[{str(num).translate(FA_DIGITS)}]"
            tip = name + (f" — {publisher}" if publisher and publisher != name else "")
        else:   # not in the table: the number still links straight to the source
            bad, href, label, tip = False, url, "[↗]", text
        marks = ""
        if pdf:
            marks += '<span class="isl-cite__pdf">PDF</span>'
        if bad:
            marks += '<span class="isl-cite__warn" aria-hidden="true">⚠</span>'
            tip += " — این منبع در روز بررسی باز نشد؛ دوباره بررسی کنید"
        aria = f'منبع {label.strip("[]")}: {tip}' + (" (فایل PDF)" if pdf else "")
        out.append(f'<a class="isl-cite{" isl-cite--warn" if bad else ""}" href="{href}" title="{htmllib.escape(tip)}" '
                   f'aria-label="{htmllib.escape(aria)}">{label}{marks}</a>')
    return '<sup class="isl-cites">' + "".join(out) + "</sup>"


SHORT_CELL = 32   # characters: a name, a date, «الزامی» … stays on one line


def _short_cells(html):
    """Table cells with only a short text (a name, a date) get a class that keeps them on
    one line; long text still wraps."""
    def cell(m):
        tag, attrs, body = m.group(1), m.group(2) or "", m.group(3)
        text = _plain(re.sub(r'<sup class="isl-cites">.*?</sup>', "", body, flags=re.S))
        extra = ""
        if text and re.search(r"\d", text) and not re.search(r"[؀-ۿ]", text) and "dir=" not in attrs:
            extra = ' dir="ltr"'   # phone numbers, dates, addresses keep their own order
        if text and len(text) <= SHORT_CELL and "class=" not in attrs:
            extra += ' class="isl-short"'
        return f'<{tag}{extra}{attrs}>{body}' if extra else m.group(0)
    return re.sub(r'<(td|th)((?:\s[^>]*)?)>(.*?)(?=</\1>)', cell, html, flags=re.S)


def _citations(html):
    body_end = html.find('<div class="isl-about"')
    body, rest = (html, "") if body_end == -1 else (html[:body_end], html[body_end:])
    body, found = _sources(body)
    head = SRC_HEAD.search(body)
    cut = head.start() if head else len(body)
    text, tail = body[:cut], body[cut:]
    text = CITE_GROUP.sub(lambda m: _cite_links(m.group(1), found), text)
    text = CELL_LINKS.sub(lambda m: m.group(1) + _cite_links(m.group(2), found) + m.group(3), text)
    # a PDF link left in running text still says it is a download
    text = re.sub(r'(<a href="https?://[^"]+\.pdf"[^>]*>)(.*?)(</a>)',
                  lambda m: m.group(0) if "isl-cite" in m.group(1) else m.group(1) + m.group(2) + '<span class="isl-pdf">PDF</span>' + m.group(3),
                  text, flags=re.S | re.I)
    return _short_cells(text + tail) + rest


NAV_SECTION = re.compile(r'<span class="md-ellipsis">\s*بخش\s*([۰-۹0-9]+)\s*[—–-]\s*')
NAV_PAGE = re.compile(r'<span class="md-ellipsis">\s*([۰-۹0-9]+)\.\s*')


def _nav_look(nav):
    """Side menu: «بخش N — title» and «N. title» become a quiet number and the title."""
    nav = NAV_SECTION.sub(lambda m: f'<span class="md-ellipsis isl-nav-sec"><span class="isl-nav-num">{m.group(1)}</span> ', nav)
    return NAV_PAGE.sub(lambda m: f'<span class="md-ellipsis isl-nav-page"><span class="isl-nav-num">{m.group(1)}</span> ', nav)


ELLIPSIS = re.compile(r'(<(?:span|div) class="md-ellipsis">\s*)([^<]*?)(\s+(?:[—–]\s+[^<]*?|\([^<)]*\)))(\s*</(?:span|div)>)')


# ℹ️ and ⚠️ in the text become small icons with a tooltip (assets/marks.js) saying what
# they mean; a label right after the icon («تجربه دانشجویان», «توضیح عمومی ISL») moves
# into the tooltip instead of standing in the text.
MARK_ICON = {
    "info": '<circle cx="12" cy="12" r="10"/><line x1="12" y1="16" x2="12" y2="12"/><line x1="12" y1="8" x2="12.01" y2="8"/>',
    "warn": '<path d="M10.29 3.86 1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z"/><line x1="12" y1="9" x2="12" y2="13"/><line x1="12" y1="17" x2="12.01" y2="17"/>',
    "people": '<path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M23 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/>',
}
ISL_VIEW = "این توضیح را انجمن (ISL) بر پایه منابع همین صفحه نوشته است و متن رسمی نیست. ملاک نهایی همیشه نهاد مسئول است."
EXPERIENCE = "این مورد از تجربه دانشجویان است: غیررسمی است و برای همه یکسان نیست. قاعده عمومی یا مشاوره رسمی به شمار نمی‌آید."
# A label right after the icon: it moves into the tooltip and leaves the text.
MARK_LABELS = {"تجربه دانشجویان": ("people", EXPERIENCE), "تجربه عمومی": ("people", EXPERIENCE),
               "تجربه تکراری گروه": ("people", EXPERIENCE),
               "توضیح عمومی ISL": ("info", ISL_VIEW), "پیشنهاد ISL": ("info", "این پیشنهاد انجمن (ISL) است، نه الزام رسمی. می‌توانید راه دیگری هم انتخاب کنید.")}
LABEL_AFTER = re.compile(r"\s*(?:<strong>)?(" + "|".join(MARK_LABELS) + r")\s*([.:؛—–-])?\s*(?:</strong>)?\s?")
# Otherwise the tooltip says what kind of note follows, from its words.
INFO_KINDS = [
    (r"تجربه|تجربی", ("people", EXPERIENCE)),
    (r"\bISL\b", ("info", ISL_VIEW)),
    (r"هر ترم|هر سال|ترم بعد|سال بعد|دوره بعد|۲۰۲[۰-۹]|20[23]\d|عوض می‌شود|تغییر می‌کند|هنوز", ("info", "این اطلاعات زمان‌دار است و ممکن است برای ترم یا سال بعد تغییر کند. پیش از اقدام، تاریخ‌ها و مبالغ را در منبع رسمی دوباره بررسی کنید.")),
    (r"بپرسید|بررسی کنید|مشورت|بخوانید", ("info", "این مورد برای هر نفر ممکن است فرق کند. پیش از اقدام، از نهاد مسئول بپرسید یا منبع رسمی را بررسی کنید.")),
    (r"متفاوت|فرق|برخی|ممکن است|معمولاً|بسته به|اغلب", ("info", "این مورد بسته به شرایط شما (نوع اقامت، رشته، قرارداد یا نهاد) فرق می‌کند. آن را با وضعیت خودتان تطبیق دهید.")),
]
WARN_KINDS = [
    (r"منبع غیررسمی|غیررسمی", "این اطلاعات از منبع غیررسمی آمده و هنوز با منبع رسمی تأیید نشده است. پیش از اقدام آن را بررسی کنید."),
    (r"به‌زودی", "این بخش هنوز آماده نیست و به‌زودی تکمیل می‌شود."),
    (r"خطای سرور|پاسخ نداد|باز نشد", "این پیوند در روز بررسی باز نشد. ممکن است موقتاً در دسترس نباشد؛ بعداً دوباره امتحان کنید."),
]
WARNING_NOTES = json.loads((ROOT / "tools" / "warning-notes.json").read_text(encoding="utf-8"))["notes"]
WARN_SCOPE = "این بخش از مطلب هنوز نیازمند تأیید یا تکمیل است."
WARN_DEFAULT = "این مورد هنوز با منبع رسمی تأیید یا تکمیل نشده است. پیش از اقدام، از نهاد مسئول بپرسید."
INFO_DEFAULT = ("info", "توضیح تکمیلی انجمن (ISL) برای روشن‌تر شدن موضوع است و متن رسمی نیست.")


def _mark(kind, tip):
    return (f'<span class="isl-mark isl-mark--{kind}" role="img" tabindex="0" aria-label="{tip}" data-tip="{tip}">'
            f'<svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2" '
            f'stroke-linecap="round" stroke-linejoin="round">{MARK_ICON[kind]}</svg></span>')


BLOCK_END = ("</li>", "</p>", "</td>", "</th>", "<li", "<ul", "<ol", "<p>", "<p ")
BLOCK_START = ("<li>", "<li ", "<p>", "<p ", "<td>", "<td ", "<th", "</ul>", "</ol>")
STOP = re.compile(r"(?<![A-Za-z])[.؟!](?=\s|<|$)|(?<=[A-Za-z]{2})[.](?=\s+[\u0600-\u06FF]|<|$)")
VOID = {"br", "img", "hr", "input", "wbr"}


def _balanced(fragment):
    stack = []
    for tag in re.finditer(r"<(/?)([a-zA-Z][\w-]*)[^>]*?(/?)>", fragment):
        name = tag.group(2).lower()
        if tag.group(3) or name in VOID:
            continue
        if tag.group(1):
            if not stack or stack.pop() != name:
                return False
        else:
            stack.append(name)
    return not stack


def _stops(html, start, end):
    """Sentence ends (., ؟, !) in the text between start and end, not inside tags."""
    out = []
    for m in STOP.finditer(html, start, end):
        if html.rfind("<", 0, m.start()) > html.rfind(">", 0, m.start()):
            continue
        out.append(m.start())
    return out


def _marks(html):
    """Each ℹ️ / ⚠️ in the text (not in tag attributes) → an icon whose tooltip explains it,
    chosen from the words that follow it (or, for an icon that closes a sentence, before it).
    The sentence an ℹ/people icon belongs to is wrapped with it in a span that lights up
    when the icon is pointed at: the one after a leading icon, the one before a trailing
    one. A ⚠ warning is about the whole paragraph or list item: its icon moves to the
    start of that block, and the whole block lights up."""
    icons, ranges, blocks = [], [], {}
    for m in re.finditer("ℹ️|⚠️", html):
        if html.rfind("<", 0, m.start()) > html.rfind(">", 0, m.start()):
            continue
        end = m.end()
        label = LABEL_AFTER.match(html, end)
        block_end = min([i for i in (html.find(t, end) for t in BLOCK_END) if i != -1] or [len(html)])
        block_start = max([html.rfind(t, 0, m.start()) for t in BLOCK_START] + [0])
        block_start = html.find(">", block_start) + 1 if block_start else 0
        after = _plain(html[end:min(block_end, end + 600)])[:90]
        nothing_after = not after or after[0] in "←|—"
        if m.group(0) == "⚠️":
            # The tooltip says why this part needs checking, in words that do not repeat the
            # text next to the ⚠ (tools/warning-notes.json); otherwise the general sentence.
            row = html.rfind("<tr", 0, m.start())
            in_row = row > html.rfind("</tr>", 0, m.start())   # in a table: the whole row so far
            before = _plain(html[row if in_row else max(block_start, m.start() - 400):m.start()])[-160:]
            kind, tip = "warn", next((n["tip"] for n in WARNING_NOTES
                                      if n["match"] in after[:80] or n["match"] in before), WARN_SCOPE)
            if html.rfind("<strong>", block_start, m.start()) > html.rfind("</strong>", block_start, m.start()):
                icons.append((m.start(), end, kind, tip))      # «موارد ⚠️» names the sign itself: stays in place
                continue
        elif label:
            (kind, tip), end = MARK_LABELS[label.group(1)], label.end()
            after = _plain(html[end:min(block_end, end + 600)])[:90]
            nothing_after = not after or after[0] in "←|—"
        else:
            context = _plain(html[max(block_start, m.start() - 600):m.start()])[-120:] if nothing_after else after
            kind, tip = ("info", ISL_VIEW) if nothing_after else next((v for k, v in INFO_KINDS if re.search(k, context)), INFO_DEFAULT)
        if kind == "warn":
            while end < len(html) and html[end] == " ":
                end += 1
            icons.append((m.start(), end, None, None))          # out of the sentence ...
            tips = blocks.setdefault((block_start, block_end), [])
            if tip not in tips:
                tips.append(tip)                                 # ... to the start of its block
            continue
        icons.append((m.start(), end, kind, tip))
        if nothing_after:   # the icon closes the sentence before it
            stops = [i for i in _stops(html, block_start, m.start()) if _plain(html[i + 1:m.start()])]
            r = (stops[-1] + 1 if stops else block_start, end)
        else:               # the icon opens the sentence after it
            stops = _stops(html, end, block_end)
            r = (m.start(), stops[0] + 1 if stops else block_end)
        while r[0] < r[1] and html[r[0]].isspace():
            r = (r[0] + 1, r[1])
        ranges.append((r, kind, tip))
    # warnings first (outermost), then whole, non-overlapping, well-formed sentences, then icons
    edits, last_end = [], -1
    for (start, end), tips in blocks.items():
        marks = "".join(_mark("warn", t) for t in tips)
        if _balanced(html[start:end]):
            edits.append((start, f'<span class="isl-note isl-note--warn isl-note--block">{marks} '))
            edits.append((end, "</span>"))
        else:
            edits.append((start, marks + " "))
    for (start, end), kind, tip in ranges:
        if start < last_end or not _balanced(html[start:end]):
            continue
        edits.append((start, f'<span class="isl-note isl-note--{kind}">'))
        edits.append((end, "</span>"))
        last_end = end
    for start, end, kind, tip in icons:
        edits.append((start, ("icon", end, _mark(kind, tip) if kind else "")))
    edits.sort(key=lambda e: (e[0], 0 if e[1] == "</span>" else 1 if isinstance(e[1], str) and "isl-note--block" in e[1] else 2))
    out, pos = [], 0
    for at, what in edits:
        out.append(html[pos:at])
        if isinstance(what, tuple):
            out.append(what[2])
            pos = what[1]
        else:
            out.append(what)
            pos = at
    out.append(html[pos:])
    return "".join(out)


# «← [۲۶. مرکز زبان دانشگاه](…)» — a pointer to another page of the handbook — becomes one
# small, always-the-same «بیشتر» button; the page's name is in its tooltip.
XREF = re.compile(r'←\s*<a href="(?!https?:|#)([^"]+)"([^>]*)>(.*?)</a>', re.S)


def _xref(m):
    title = _plain(m.group(3))
    num = re.match(r"([۰-۹0-9]+)\.\s*(.*)", title)
    tip = f"صفحه {num.group(1)}: {num.group(2)}" if num else title
    return (f'<a class="isl-more" href="{m.group(1)}"{m.group(2)} data-tip="{htmllib.escape(tip)}" '
            f'aria-label="بیشتر — {htmllib.escape(tip)}">بیشتر<span aria-hidden="true">←</span></a>')


EXTERNAL_A = re.compile(r'<a\s(?=[^>]*\bhref="https?://)(?![^>]*\btarget=)([^>]*)>')


def _new_tab(output, site_url):
    """Every link that leaves the website opens in a new tab (rel=noopener for safety)."""
    own = site_url.rstrip("/")

    def fix(m):
        attrs = m.group(1)
        href = re.search(r'href="([^"]+)"', attrs).group(1)
        if own and href.startswith(own):
            return m.group(0)
        rel = "" if "rel=" in attrs else ' rel="noopener"'
        return f'<a {attrs} target="_blank"{rel}>'
    return EXTERNAL_A.sub(fix, output)


def on_post_page(output, page, config, **kwargs):
    """Side menu and prev/next links: the German or English tail of a long title
    («— Anmeldung / Bürgeramt», «(Arriving in Hannover)») is marked so CSS can hide it."""
    def tail(m):
        if not re.search(r"[A-Za-zÄÖÜäöüß]", m.group(3)):
            return m.group(0)
        return f'{m.group(1)}{m.group(2)}<span class="isl-tail">{m.group(3)}</span>{m.group(4)}'
    output = ELLIPSIS.sub(tail, output)
    if page.file.src_uri != "README.md":
        start, end = output.find("<article"), output.find("</article>")
        if start != -1 and end > start:
            body = _marks(_citations(output[start:end]))
            body = XREF.sub(_xref, body)
            output = output[:start] + body + output[end:]
    output = _new_tab(output, config["site_url"] or "")
    start, end = output.find('md-nav--primary'), output.find('md-sidebar--secondary')
    if start != -1 and end > start:
        output = output[:start] + _nav_look(output[start:end]) + output[end:]
    return output


DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")
ARABIC = str.maketrans({"ي": "ی", "ك": "ک"})
DIACRITICS = re.compile("[\u064b-\u0652]")


def _normalise(text):
    """Same rules as assets/search-fa.js, which applies them to what the reader types."""
    return DIACRITICS.sub("", text.translate(DIGITS).translate(ARABIC))


def on_post_build(config, **kwargs):
    """The offline Handbook Searcher (search/) is served at searcher/ on the site;
    the site search index gets Persian digits, Arabic letters and diacritics normalised."""
    shutil.copytree(ROOT / "search", Path(config["site_dir"]) / "searcher", dirs_exist_ok=True)
    index = Path(config["site_dir"]) / "search" / "search_index.json"
    if not index.exists():
        print("WARNING: search_index.json not found; Persian normalisation skipped")
        return
    data = json.loads(index.read_text(encoding="utf-8"))
    for doc in data["docs"]:
        doc["title"] = _normalise(doc["title"])
        doc["text"] = _normalise(doc["text"])
    # ASCII-escaped like the search plugin writes it: servers that omit the charset still decode it.
    index.write_text(json.dumps(data, ensure_ascii=True, separators=(",", ":")), encoding="utf-8")
