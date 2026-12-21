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
- News pages (handbook/news/*.md, front matter + Persian translation) are left out of
  the navigation; the current ones are cards on the home page, all are listed on
  news/README.md («همه تازه‌ها»).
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
    # The end of the page is one quiet line: what you can do about this page (report, idea,
    # experience, edit, list of changes) and, on the other side, the signature. Updated date
    # is already under the title; licence and Telegram/GitHub are in the site footer.
    if links:
        found = [(re.sub(r"^[^\w]+", "", t).strip(), u) for t, u in re.findall(r"\[([^\]]+)\]\(([^)]+)\)", links)]
        changes = next((MD_LINK.search(p) for p in rest if "CHANGELOG" in p), None)
        if changes:
            found.append(("فهرست تغییرات", _gh(changes.group(2))))
        out += [" · ".join(f"[{t}]({u})" for t, u in found), "{: .isl-about__links }", ""]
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
    "edit": '<path d="M12 20h9"/><path d="M16.5 3.5a2.121 2.121 0 0 1 3 3L7 19l-4 1 1-4L16.5 3.5z"/>',
    # home page (Lucide, ISC): one line style instead of emoji
    "search": '<circle cx="11" cy="11" r="8"/><path d="m21 21-4.3-4.3"/>',
    "arrow": '<path d="M19 12H5"/><path d="m12 19-7-7 7-7"/>',
    "map": '<path d="M14.106 5.553a2 2 0 0 0 1.788 0l3.659-1.83A1 1 0 0 1 21 4.619v12.764a1 1 0 0 1-.553.894l-4.553 2.277a2 2 0 0 1-1.788 0l-4.212-2.106a2 2 0 0 0-1.788 0l-3.659 1.83A1 1 0 0 1 3 19.381V6.618a1 1 0 0 1 .553-.894l4.553-2.277a2 2 0 0 1 1.788 0z"/><path d="M15 5.764v15"/><path d="M9 3.236v15"/>',
    "download": '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" x2="12" y1="15" y2="3"/>',
    "plane": '<path d="M2 22h20"/><path d="M6.36 17.4 4 17l-2-4 1.1-.55a2 2 0 0 1 1.8 0l.17.1a2 2 0 0 0 1.8 0L8 12 5 6l.9-.45a2 2 0 0 1 2.09.2l4.02 3a2 2 0 0 0 2.1.2l4.19-2.06a2.41 2.41 0 0 1 1.73-.17L21 7a1.4 1.4 0 0 1 .87 1.99l-.38.76c-.23.46-.6.84-1.07 1.08L7.58 17.2a2 2 0 0 1-1.22.18Z"/>',
    "file": '<path d="M15 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7Z"/><path d="M14 2v4a2 2 0 0 0 2 2h4"/><path d="m9 15 2 2 4-4"/>',
    "pin": '<path d="M20 10c0 4.993-5.539 10.193-7.399 11.799a1 1 0 0 1-1.202 0C9.539 20.193 4 14.993 4 10a8 8 0 0 1 16 0"/><circle cx="12" cy="10" r="3"/>',
    "cap": '<path d="M21.42 10.922a1 1 0 0 0-.019-1.838L12.83 5.18a2 2 0 0 0-1.66 0L2.6 9.08a1 1 0 0 0 0 1.832l8.57 3.908a2 2 0 0 0 1.66 0z"/><path d="M22 10v6"/><path d="M6 12.5V16a6 3 0 0 0 12 0v-3.5"/>',
    "siren": '<path d="M7 18v-6a5 5 0 1 1 10 0v6"/><path d="M5 21a1 1 0 0 0 1 1h12a1 1 0 0 0 1-1v-1a2 2 0 0 0-2-2H7a2 2 0 0 0-2 2z"/><path d="M21 12h1"/><path d="M18.5 4.5 18 5"/><path d="M2 12h1"/><path d="M12 2v1"/><path d="m4.929 4.929.707.707"/><path d="M12 12v6"/>',
    "luggage": '<path d="M6 20a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h12a2 2 0 0 1 2 2v10a2 2 0 0 1-2 2"/><path d="M8 18V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v14"/><path d="M10 20h4"/><circle cx="16" cy="20" r="2"/><circle cx="8" cy="20" r="2"/>',
    "home": '<path d="M15 21v-8a1 1 0 0 0-1-1h-4a1 1 0 0 0-1 1v8"/><path d="M3 10a2 2 0 0 1 .709-1.528l7-5.999a2 2 0 0 1 2.582 0l7 5.999A2 2 0 0 1 21 10v9a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/>',
    "briefcase": '<path d="M16 20V4a2 2 0 0 0-2-2h-4a2 2 0 0 0-2 2v16"/><rect width="20" height="14" x="2" y="6" rx="2"/>',
    "calendar": '<path d="M8 2v4"/><path d="M16 2v4"/><rect width="18" height="18" x="3" y="4" rx="2"/><path d="M3 10h18"/>',
    "train": '<path d="M8 3.1V7a4 4 0 0 0 8 0V3.1"/><path d="m9 15-1-1"/><path d="m15 15 1-1"/><path d="M9 19c-2.8 0-5-2.2-5-5v-4a8 8 0 0 1 16 0v4c0 2.8-2.2 5-5 5Z"/><path d="m8 19-2 3"/><path d="m16 19 2 3"/>',
    "id": '<path d="M16 10h2"/><path d="M16 14h2"/><path d="M6.17 15a3 3 0 0 1 5.66 0"/><circle cx="9" cy="11" r="2"/><rect x="2" y="5" width="20" height="14" rx="2"/>',
    "euro": '<path d="M4 10h12"/><path d="M4 14h9"/><path d="M19 6a7.7 7.7 0 0 0-5.2-2A7.9 7.9 0 0 0 6 12c0 4.4 3.5 8 7.8 8 2 0 3.8-.8 5.2-2"/>',
    "food": '<path d="M3 2v7c0 1.1.9 2 2 2h4a2 2 0 0 0 2-2V2"/><path d="M7 2v20"/><path d="M21 15V2a5 5 0 0 0-5 5v6c0 1.1.9 2 2 2h3Zm0 0v7"/>',
    "languages": '<path d="m5 8 6 6"/><path d="m4 14 6-6 2-3"/><path d="M2 5h12"/><path d="M7 2h1"/><path d="m22 22-5-10-5 10"/><path d="M14 18h6"/>',
    "external": '<path d="M15 3h6v6"/><path d="M10 14 21 3"/><path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6"/>',
    "flag": '<path d="M4 15s1-1 4-1 5 2 8 2 4-1 4-1V3s-1 1-4 1-5-2-8-2-4 1-4 1z"/><line x1="4" x2="4" y1="22" y2="15"/>',
    "book": '<path d="M2 3h6a4 4 0 0 1 4 4v14a3 3 0 0 0-3-3H2z"/><path d="M22 3h-6a4 4 0 0 0-4 4v14a3 3 0 0 1 3-3h7z"/>',
}
MD_LINK = re.compile(r"\[([^\]]+)\]\(([^)\s]+)\)")


def _svg(name):
    return (f'<svg class="isl-ico" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" '
            f'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">{ICON[name]}</svg>')


def _gh(url):
    """A link of the disclaimer box, made absolute: ../../CHANGELOG.md → GitHub."""
    return url if re.match(r"^[a-z]+:", url) else f"{GITHUB}/blob/main/{url.rsplit('/', 1)[-1]}"


SIGNATURE = re.compile(r"\n-{3,}\s*\n+> تهیه و تنظیم: \*\*(.+?)\*\*\s*\n(?:>\s*\n)?> \*(.+?)\*\s*\n(?:>\s*\n)?> \*(.+?)\*\s*(?=\n|$)")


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
HERO = {'pdf': 'ISL-Handbook-Living-in-Hannover.pdf', 'home_start': '07-resources/54-checklist/', 'eyebrow': 'دانشگاه لایبنیتس هانوفر · انجمن دانشجویان ایرانی (ISL)', 'title': 'کتابچه راهنمای زندگی و تحصیل در هانوفر', 'sub': 'Living in Hannover — A Practical Handbook', 'lead': 'راهنمای عملی و قدم\u200cبه\u200cقدم برای دانشجویان تازه\u200cوارد: هر کار اداری به ترتیب، با منبع رسمی و تاریخ بررسی.', 'start': 'از کجا شروع کنم؟', 'pdf_label': '📥 دانلود PDF', 'pages': 'صفحه', 'sections': 'بخش', 'free': 'رایگان و کپی\u200cلفت', 'free_page': '09-download/68-free-copyleft/', 'pagesword': 'صفحه', 'digits': True, 'cards_title': 'بخش\u200cها'}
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
    parts = []
    for part in text.split(" · "):
        m = META_PART.match(part.strip())
        if not m:
            parts.append(part.strip())
            continue
        key, value = m.group(1), DATE.sub(_date, m.group(2))
        # One date only: when the links were last opened and the page checked against them.
        # (The section is in the side menu; the content review date is not shown.)
        if "منابع" in key or "Accessed" in key:
            parts.append(f"آخرین بررسی پیوندها و تطابق مطالب با منابع: {value}")
    if not parts:      # nothing left to show (no sources date): no empty line, no stray «{: .isl-meta }»
        return "\n"
    return " · ".join(parts) + "\n{: .isl-meta }\n\n"


STAGES = [   # icon names: ICON above
    ("luggage", "قبل و بعد از رسیدن", ["01"]),
    ("cap", "دانشگاه", ["02", "03"]),
    ("home", "زندگی در هانوفر", ["04", "06"]),
    ("briefcase", "کار و آینده", ["05"]),
    ("book", "مرجع و دانلود", ["07", "08", "09"]),
]
SITUATIONS = [
    ("plane", "هنوز درخواست پذیرش نداده‌ام", "01-arriving-in-hannover/01-application-uni-assist/"),
    ("file", "پذیرش دارم و هنوز در ایران‌ام", "01-arriving-in-hannover/02-before-arrival-visa/"),
    ("pin", "تازه به هانوفر رسیده‌ام", "07-resources/54-checklist/"),
    ("cap", "تحصیلم دارد تمام می‌شود", "05-work-finance-career/46-after-graduation/"),
    ("siren", "وضعیت اضطراری", "04-everyday-life/37-emergency/"),
]
FIRST_WEEK = [
    ("تأییدیه صاحبخانه بگیرید", "Wohnungsgeberbestätigung", "01-arriving-in-hannover/05-anmeldung/"),
    ("نوبت بگیرید و Anmeldung کنید", "حداکثر دو هفته پس از نقل‌مکان", "01-arriving-in-hannover/05-anmeldung/"),
    ("سیم‌کارت بخرید", "تا بانک و ادارات بتوانند تماس بگیرند", "01-arriving-in-hannover/08-sim-internet/"),
    ("بیمه درمانی را ثبت کنید", "بیمه دولتی و ارسال M10", "01-arriving-in-hannover/07-health-insurance/"),
    ("ثبت‌نام نهایی دانشگاه", "Immatrikulation", "02-starting-your-studies/12-admission-enrolment/"),
]
# the theme's own search icon (Material Design Icons «magnify»), so the big box and the
# search field it opens into (ui.js openHere) show the very same icon
MAGNIFY = ('<svg class="isl-magnify" viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="M9.5 3A6.5 6.5 0 0 1 16 9.5c0 1.61-.59 3.09-1.56 4.23l.27.27h.79l5 5-1.5 1.5-5-5v-.79l-.27-.27A6.52 6.52 0 0 1 9.5 16 6.5 6.5 0 0 1 3 9.5 6.5 6.5 0 0 1 9.5 3m0 2C7 5 5 7 5 9.5S7 14 9.5 14 14 12 14 9.5 12 5 9.5 5"/></svg>')
SEARCH_BTN = ('<button type="button" class="isl-search-btn" data-isl-search>'
              '<span class="isl-search-btn__icon">{search}</span>'
              '<span class="isl-search-btn__text">جست‌وجو در کتابچه<span class="isl-search-btn__hint"> — مثلاً «بیمه»، «Anmeldung»</span></span>'
              '</button>')
_tree = {}


def _short(title):
    """Page title for the tree: without the German/English tail after a dash."""
    return re.split(r"\s+[—–]\s+", title, maxsplit=1)[0].strip()


def _sec_head(kicker, title, note=""):
    return (f'<header class="isl-sec__head"><p class="isl-kicker">{kicker}</p>'
            f'<h2 class="isl-sec__title">{title}</h2>'
            + (f'<p class="isl-sec__note">{note}</p>' if note else "") + '</header>')


def _tree_html():
    """The book as five stage blocks; each section folds open to its pages."""
    by_folder = {c[4]: c for c in _cards}
    cards = ""
    for icon, label, folders in STAGES:
        sections = ""
        for f in folders:
            if f not in by_folder:
                continue
            title, url, count, _, _ = by_folder[f]
            title = re.sub(r"^بخش\s*\S+\s*[—–-]\s*", "", title)
            items = "".join(f'<li><a href="{u}">{t}</a></li>' for t, u in _tree.get(f, []))
            sections += (f'<li><details><summary><a class="isl-map__sec" href="{url}">{title}</a>'
                         f'<span class="isl-map__count">{_num(count)}</span></summary>'
                         f'<ul class="isl-map__pages">{items}</ul></details></li>')
        cards += (f'<section class="isl-map__card"><h3 class="isl-map__stage">'
                  f'<span class="isl-map__icon">{_svg(icon)}</span>{label}</h3>'
                  f'<ul class="isl-map__secs">{sections}</ul></section>')
    return (
        '<section class="isl-sec" id="map">'
        + _sec_head("همه بخش‌ها", "نقشه کتابچه", "لازم نیست همه را بخوانید؛ فقط همان بخشی را باز کنید که الان به آن نیاز دارید.")
        + f'<nav class="isl-map" aria-label="نقشه کتابچه">{cards}</nav></section>'
    )


SHORTCUTS = "<!-- isl-shortcuts -->"


NEWS_DIR = Path(__file__).resolve().parent.parent / "handbook" / "news"
NEWS_DUE = DATE
FRONT = re.compile(r"\A---\n(.*?)\n---\n", re.S)


def _day(v):
    import datetime
    return v if isinstance(v, datetime.date) else datetime.date.fromisoformat(str(v))


def _news_items():
    """Every news page in handbook/news/ (its front matter), newest first. `url` is relative to the site root."""
    import yaml
    items = []
    for f in sorted(NEWS_DIR.glob("*.md")):
        if f.name == "README.md":
            continue
        m = FRONT.match(f.read_text(encoding="utf-8"))
        if not m:
            continue
        i = yaml.safe_load(m.group(1)) or {}
        i["url"] = f"news/{f.stem}/"
        items.append(i)
    items.sort(key=lambda i: -_day(i["date"]).toordinal())
    return items


def _live(items, today=None):
    """Current items: deadlines first (soonest first), then the newest."""
    import datetime
    today = today or datetime.date.today()
    live = [i for i in items if _day(i["until"]) >= today and _day(i["date"]) <= today]
    live.sort(key=lambda i: _day(i["due"]) if i.get("due") else datetime.date.max)   # stable: newest stays first
    return live


def _host(url):
    return re.sub(r"^https?://(www\.)?([^/]+).*$", r"\2", url)


def _news_card(i, base="", tag="h3"):
    esc = htmllib.escape
    date, until = _day(i["date"]).isoformat(), _day(i["until"]).isoformat()
    due = ""
    if i.get("due"):
        d = _day(i["due"])   # «مهلت: ۳۰ ژانویه»: the year is clear, and it keeps the phone row one line
        due = (f'<span class="isl-news__due">مهلت: <time datetime="{d.isoformat()}">'
               f'{_num(d.day)} {MONTHS[d.month - 1]}</time></span>')
    return (
        f'<article class="isl-news__card" data-until="{until}">'
        f'<p class="isl-news__top"><span class="isl-news__tag">{_svg(i.get("icon", "bell"))}{esc(i["tag"])}</span>'
        f'<span class="isl-news__when" data-date="{date}">{_date(NEWS_DUE.match(date))}</span></p>'
        f'<{tag} class="isl-news__t"><a href="{base}{i["url"]}">{esc(i["title"])}</a></{tag}>'
        f'<p class="isl-news__text">{esc(i["summary"])}</p>'
        f'<p class="isl-news__foot"><a class="isl-news__src" href="{esc(i["source"])}">منبع: <span dir="ltr">{esc(_host(i["source"]))}</span></a>{due}</p>'
        '</article>'
    )


def _news(today=None):
    """«تازه‌ها» on the home page: the three current news pages as cards (nothing if none is current).
    Items past `until` are dropped here and, between builds, by ui.js (data-until)."""
    live = _live(_news_items(), today)
    if not live:
        return ""
    cards = "".join(_news_card(i) for i in live[:3])
    return ('<section class="isl-sec isl-news" id="news" aria-labelledby="news-title">'
            '<header class="isl-sec__head"><p class="isl-kicker">تازه‌ها</p>'
            '<h2 class="isl-sec__title" id="news-title">این روزها حواستان باشد</h2>'
            f'<a class="isl-news__all" href="news/">همه تازه‌ها{_svg("arrow")}</a></header>'
            f'<div class="isl-news__list">{cards}</div></section>')


def _news_page(html, page):
    """A news page: back link, kicker, title, date, deadline, «this is a translation» box,
    the text, then the handbook page about it and the other current news."""
    import datetime
    esc = htmllib.escape
    m = page.meta
    today = datetime.date.today()
    date, until = _day(m["date"]), _day(m["until"])
    translated = m.get("translated", True)
    old = until < today
    head = (f'<a class="isl-back" href="../">{_svg("arrow")}همه تازه‌ها</a>'
            f'<p class="isl-kicker isl-newspage__tag">{_svg(m.get("icon", "bell"))}{esc(m["tag"])}</p>')
    lead = f'<p class="isl-newspage__lead">{esc(m["summary"])}</p>'
    meta = f'<p class="isl-newspage__meta">{_date(NEWS_DUE.match(date.isoformat()))}'
    meta += (' · ترجمه از متن رسمی' if translated else '') + '</p>'
    due = ""
    if m.get("due"):
        d = _day(m["due"])
        due = (f'<div class="isl-due" data-due="{d.isoformat()}">{_svg("clock")}'
               f'<span class="isl-due__k">مهلت</span><strong>{_date(NEWS_DUE.match(d.isoformat()))}</strong>'
               '<span class="isl-due__left"></span></div>')
    stale = ('<p class="isl-stale"' + ('' if old else ' hidden') + '>'
             f'{_svg("info")}این خبر قدیمی است و دیگر در صفحه اصلی نشان داده نمی‌شود؛ ممکن است اطلاعاتش تغییر کرده باشد.</p>')
    src = esc(m["source"])
    when = _date(NEWS_DUE.match(_day(m.get("checked", date)).isoformat()))
    if translated:
        box = (f'<div class="isl-transl">{_svg("languages")}<div><p><strong>این متن ترجمه فارسی صفحه رسمی است.</strong> '
               'ملاک همیشه متن آلمانی است؛ اگر جایی ناهمخوان بود، متن رسمی درست است.</p>'
               f'<p><a href="{src}" target="_blank" rel="noopener"><span dir="ltr">{esc(m.get("source_title", _host(m["source"])))}</span>{_svg("external")}</a>'
               f' <span class="isl-transl__when">خوانده‌شده در {when}</span></p></div></div>')
    else:
        box = (f'<div class="isl-transl">{_svg("book")}<div><p>'
               f'<a href="{src}" target="_blank" rel="noopener">{esc(m.get("source_title", _host(m["source"])))}{_svg("external")}</a>'
               f' <span class="isl-transl__when">{when}</span></p></div></div>')
    html = re.sub(r"<h1[^>]*>.*?</h1>", lambda h: head + h.group(0) + lead + meta + due + stale + box, html, count=1, flags=re.S)
    foot = ""
    if m.get("page"):
        target = Path(__file__).resolve().parent.parent / "handbook" / m["page"]
        title = target.read_text(encoding="utf-8").split("\n", 1)[0].lstrip("# ").strip() if target.exists() else ""
        href = "../../" + re.sub(r"\.md$", "/", m["page"])
        foot += (f'<a class="isl-related" href="{href}"><span class="isl-related__icon">{_svg("book")}</span>'
                 f'<span><small>در کتابچه، قدم‌به‌قدم</small><strong>{esc(_short(title))}</strong></span>'
                 f'<span class="isl-go">{_svg("arrow")}</span></a>')
    others = [i for i in _live(_news_items()) if i["url"] != f"news/{Path(page.file.src_uri).stem}/"][:2]
    if others:
        foot += ('<section class="isl-news isl-news--more"><header class="isl-sec__head"><p class="isl-kicker">تازه‌ها</p>'
                 '<h2 class="isl-sec__title">خبرهای دیگر</h2></header><div class="isl-news__list">'
                 + "".join(_news_card(i, "../../", "h3") for i in others) + '</div></section>')
    foot += f'<p class="isl-newspage__home"><a href="../../">{_svg("home")}صفحه اصلی</a></p>'
    return (f'<article class="isl-newspage" data-until="{until.isoformat()}">{html}'
            f'<footer class="isl-newspage__foot">{foot}</footer></article>')


def _news_archive(html):
    """handbook/news/README.md: every news page, current ones first."""
    items = _news_items()
    live = _live(items)
    past = [i for i in items if i not in live]
    out = ""
    if live:
        out += '<h2>این روزها</h2><div class="isl-news__list isl-news__list--all">' + "".join(_news_card(i, "../", "h3") for i in live) + "</div>"
    if past:
        out += '<h2>قدیمی‌تر</h2><div class="isl-news__list isl-news__list--all isl-news__list--old">' + "".join(_news_card(i, "../", "h3") for i in past) + "</div>"
    html = re.sub(r"<h1[^>]*>(.*?)</h1>", r'<p class="isl-kicker">تازه‌ها</p><h1>\1</h1>', html, count=1, flags=re.S)
    return ('<div class="isl-newspage isl-newspage--all">'
            + html.replace("<!-- isl-news-archive -->", f'<div class="isl-news">{out}</div>')
            + f'<p class="isl-newspage__home"><a href="../">{_svg("home")}صفحه اصلی</a></p></div>')


def _hero():
    pdf = f"{GITHUB}/releases/latest/download/{HERO['pdf']}"
    arrow = _svg("arrow")
    week = "".join(
        f'<li><a class="isl-week__step" href="{u}"><span class="isl-week__n">{_num(i)}</span>'
        f'<span class="isl-week__b"><strong>{t}</strong><small>{d}</small></span>'
        f'<span class="isl-go">{arrow}</span></a></li>'
        for i, (t, d, u) in enumerate(FIRST_WEEK, 1)
    )
    situ = "".join(
        f'<a class="isl-situ__card{" isl-situ__card--sos" if i == "siren" else ""}" href="{u}">'
        f'<span class="isl-situ__icon">{_svg(i)}</span><span class="isl-situ__t">{t}</span>'
        f'<span class="isl-go">{arrow}</span></a>'
        for i, t, u in SITUATIONS
    )
    words = HERO["title"].rsplit(" ", 1)
    title = f'{words[0]} <span class="isl-head__accent">{words[1]}</span>' if len(words) == 2 else HERO["title"]
    return (
        '<div class="isl-first"><section class="isl-head">'
        f'<p class="isl-head__eyebrow"><span class="isl-dot" aria-hidden="true"></span>{HERO["eyebrow"]}</p>'
        f'<h1>{title}</h1>'
        f'<p class="isl-free-row"><a class="isl-free" href="{HERO["free_page"]}">{HERO["free"]}{_svg("arrow")}</a></p>'
        '<p class="isl-head__lead">نگران نباشید؛ لازم نیست همه‌چیز را همین حالا بدانید. '
        'هر کار اداری اینجا قدم‌به‌قدم و به ترتیب آمده است.</p>'
        + SEARCH_BTN.format(search=MAGNIFY) +
        '<p class="isl-head__actions">'
        f'<a class="isl-btn isl-btn--solid" href="{HERO["home_start"]}">{HERO["start"]}{arrow}</a>'
        f'<a class="isl-btn isl-btn--line" href="06-student-community/69-hannover-student-map/">{_svg("map")}نقشه شهر</a>'
        f'<a class="isl-btn isl-btn--text" href="{pdf}">{_svg("download")}دانلود PDF</a></p>'
        '</section>'
        + _news() + '</div>'
        '<section class="isl-sec" id="situation">'
        + _sec_head("شروع سریع", "الان در کدام مرحله‌اید؟")
        + f'<div class="isl-situ">{situ}</div>{SHORTCUTS}</section>'
        '<section class="isl-sec isl-sec--split" id="first-week">'
        + _sec_head("هفته اول", "فقط همین پنج کار", "بقیه کارها بعداً می‌رسند. همین پنج‌تا را که انجام دهید، شروع خوبی دارید.")
        + f'<ol class="isl-week">{week}</ol></section>'
        + _tree_html()
    )


def _h2_block(html, words):
    """(start, end) of the h2 whose text contains `words`, up to the next h2."""
    m = re.search(r'<h2 id="[^"]*">\s*' + words + r'.*?</h2>', html, re.S)
    if not m:
        return None
    return m.start(), _section_end(html, m.end()), m.end()


def _calm_home(html):
    """Home page after the map: the README's own blocks, made quiet. The long book index
    repeats the map and goes; the «where do I start» list becomes folded shortcuts under the
    situation cards; «what is this book» stays as a short intro; the rest (page structure,
    marks, contributing) is folded into one «more about the book»."""
    html = re.sub(r'<div class="admonition tip">.*?</div>\s*', "", html, count=1, flags=re.S)
    index = _h2_block(html, "فهرست کتابچه")
    if index:
        html = html[: index[0]] + html[index[1]:]
    start = _h2_block(html, "از کجا شروع کنم")
    shortcuts = ""
    if start:
        lst = re.search(r"<ul>.*?</ul>", html[start[2]:start[1]], re.S)
        if lst:
            shortcuts = ('<details class="isl-shortcuts"><summary>همه موقعیت‌ها و میان‌برها</summary>'
                         f'<ul>{lst.group(0)[4:-5]}</ul></details>')
        html = html[: start[0]] + html[start[1]:]
    html = html.replace(SHORTCUTS, shortcuts)
    about = _h2_block(html, "این کتابچه چیست")
    if about:
        body = html[about[2]:about[1]].strip()
        intro = ('<section class="isl-sec isl-intro" id="about-book">'
                 + _sec_head("درباره", "این کتابچه چیست؟") + f'<div class="isl-intro__body">{body}')
        rest_start = about[1]
        end = html.find('<div class="isl-about"', rest_start)
        end = len(html) if end == -1 else end
        rest = re.sub(r"<hr\s*/?>\s*$", "", html[rest_start:end].strip())
        if rest:
            intro += f'<details class="isl-more"><summary>ساختار صفحه‌ها، راهنمای نشانه‌ها و مشارکت</summary>{rest}</details>'
        intro += "</div></section>"
        html = html[: about[0]] + intro + html[end:]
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
                f'<span>{title}</span></summary><p>{rest}</p><!--isl-open--></details>')
        note = '<div class="isl-warnbox">' + note + "</div>"
        html = html[: about.start()] + html[about.end():]
    actions = re.search(r'<p class="isl-about__links">(.*?)</p>\s*', html, re.S)
    tools = ""
    if actions:   # «this is an open handbook — you can help»: right under the title
        html = html[: actions.start()] + html[actions.end():]
        html = re.sub(r'<div class="isl-about" id="isl-about">\s*</div>', "", html)   # nothing left in it
        tools = (f'<p class="isl-open"><span class="isl-open__k">{_svg("edit")}کتابچه آزاد؛ شما هم می‌توانید:</span> '
                 f'{re.sub(r"\s*·\s*", "", actions.group(1))}</p>')
    if tools and "<!--isl-open-->" in note:   # the page's actions sit inside the red box
        note, tools = note.replace("<!--isl-open-->", tools), ""
    head = f'<div class="isl-pagehead"><p class="isl-meta">{meta.group(1)}</p>{tools}{note}</div>'
    h1 = html.find("</h1>")
    return html if h1 == -1 else html[: h1 + 5] + head + html[h1 + 5:]


def _reading(html):
    """Calmer body: numbered headings, the steps as a timeline."""
    html = H2.sub(lambda m: f'<h2 id="{m.group(1)}"><span class="isl-n">{m.group(2)}.</span> ', html)
    html = PROCEDURE.sub(r'\1<ol class="isl-procedure">', html, count=1)
    # The sources list (last section) is folded; its own heading opens it (no extra button).
    src = re.search(r'<h2 id="[^"]*">(?:(?!</h2>).)*منابع و پیوندهای رسمی(?:(?!</h2>).)*</h2>', html, re.S)
    if src:
        end = _section_end(html, src.end())
        html = (html[:src.start()] + '<details class="isl-srcfold"><summary>' + src.group(0) + '</summary>'
                + html[src.end():end] + '</details>' + html[end:])
    return html


SRC_MD = re.compile(r"^## ۶\. (منابع و پیوندهای رسمی.*)$", re.M)
EXP_MD = re.compile(r"^## ۷\. (تجربه دانشجویان.*)$", re.M)


def _sources_last(markdown):
    """The list of sources is the last thing on a page: «۶. منابع» and «۷. تجربه دانشجویان»
    swap places and numbers (the comment box then sits just before the sources)."""
    src, exp = SRC_MD.search(markdown), EXP_MD.search(markdown)
    if not src or not exp or exp.start() < src.start():
        return markdown
    nxt = re.compile(r"^## ", re.M).search(markdown, exp.end())
    end = nxt.start() if nxt else len(markdown.rstrip()) + 1
    sources = markdown[src.start():exp.start()].rstrip() + "\n\n"
    experiences = markdown[exp.start():end].rstrip() + "\n\n"
    sources = "## ۷. " + sources[len(src.group(0)) - len(src.group(1)):]
    experiences = "## ۶. " + experiences[len(exp.group(0)) - len(exp.group(1)):]
    return markdown[:src.start()] + experiences + sources + markdown[end:].lstrip("\n")


def on_page_markdown(markdown, page, config, files, **kwargs):
    # Home page: one column. Reading pages: section menu on one side, «on this page» on the other.
    if page.file.src_uri == "README.md" or page.file.src_uri.startswith("news/"):
        hide = list(page.meta.get("hide", []))
        hide += [h for h in ("toc", "navigation") if h not in hide]
        page.meta["hide"] = hide
    _about[0] = ""
    markdown = DISCLAIMER.sub(_disclaimer, markdown)
    markdown = ALERT.sub(lambda m: (lambda meta: _admonition(m.group(1), m.group(2)) if meta is None else meta)(_meta_alert(m.group(1), m.group(2))), markdown)
    sign = SIGNATURE.search(markdown)
    if sign:   # the «تهیه و تنظیم» line is in the site footer (overrides/partials/copyright.html)
        markdown = markdown[: sign.start()] + markdown[sign.end():]
    markdown = _sources_last(markdown)
    if re.sub(r"<[^>]+>|\s", "", _about[0]):
        markdown = markdown.rstrip("\n") + "\n\n" + _about[0]
    return LINK.sub(_outside_link(page, config), markdown)


EXPERIENCES = re.compile(r'<h2 id="[^"]*">\s*[۶۷]\.\s*تجربه دانشجویان.*?</h2>', re.S)

COMMENTS = """
<div class="isl-comments" id="isl-comments" data-repo="{repo}">
<p class="isl-comments__title">این صفحه را با هم کامل‌تر کنیم</p>
<p class="isl-comments__lead">شما همین تازگی از این مسیر گذشته‌اید؛ همان چیزی که می‌دانید، کار نفر بعدی را راحت می‌کند. یک جمله هم کافی است.</p>
<p class="isl-comments__chips">
<a class="isl-chip-act" href="{form}" target="_blank" rel="noopener"><span aria-hidden="true">✍️</span> تجربه‌ام را می‌نویسم</a>
<a class="isl-chip-act" href="{idea}" target="_blank" rel="noopener"><span aria-hidden="true">➕</span> چیزی جا افتاده</a>
<a class="isl-chip-act" href="{error}" target="_blank" rel="noopener"><span aria-hidden="true">✏️</span> این‌جا اشتباه است</a>
</p>
<p class="isl-comments__more"><button type="button" class="isl-comments-load">💬 نظرهای دیگران را ببینید و بنویسید</button></p>
<p class="isl-comments__note">نظرها عمومی‌اند و با نام کاربری GitHub ثبت می‌شوند. اطلاعات شخصی (نشانی، شماره پرونده، پاسپورت) ننویسید؛ تاریخ تجربه را بنویسید. <a href="{github}/blob/main/COMMENTS.md" target="_blank" rel="noopener">قواعد</a> · پیش از کلیک، هیچ چیزی از utteranc.es یا GitHub بارگذاری نمی‌شود.</p>
<div class="isl-comments-box"></div>
<noscript><p>برای دیدن نظرها جاوااسکریپت لازم است؛ از دکمه‌های بالا استفاده کنید.</p></noscript>
</div>
"""


def on_page_content(html, page, config, files, **kwargs):
    """Home: hero and map. Reading pages: calm header and body. Every page: the comment
    box at the end of the «تجربه دانشجویان» section."""
    if page.file.src_uri == "news/README.md":
        return _news_archive(html)
    if page.file.src_uri.startswith("news/"):
        return _news_page(html, page)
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
        title = f"&title=%5Bhandbook/{page.file.src_uri}%5D%20"
        box = COMMENTS.format(repo=GITHUB.split("github.com/")[1], github=GITHUB, form=form,
                              idea=f"{GITHUB}/issues/new?template=idea.md{title}",
                              error=f"{GITHUB}/issues/new?template=broken-link-or-error.md{title}")
        # One box, not two: the section's own «this is personal experience, send yours» note
        # becomes a quiet line under the heading (the comment box already invites to send),
        # and «no experience yet» turns the box into «be the first».
        section = html[heading.end():cut]
        section = re.sub(r'\s*<div class="admonition note">\s*<p class="admonition-title">[^<]*</p>\s*<p>[^\n]*?(?:تجربه)[\s\S]*?</div>',
                         '<p class="isl-exp-note">تجربه‌های شخصی دانشجویان است؛ نه قاعده عمومی و نه مشاوره حقوقی.</p>',
                         section, count=1)
        empty = re.search(r'\s*<ul>\s*<li>\s*هنوز تجربه‌ای ثبت نشده است\.?\s*</li>\s*</ul>', section)
        if empty:
            section = section[:empty.start()] + section[empty.end():]
            box = box.replace("این صفحه را با هم کامل‌تر کنیم", "هنوز کسی تجربه‌ای ننوشته؛ اولین نفر شما باشید")
        html = html[:heading.end()] + section + box + html[cut:]
    return _contact_cards(html if home else _reading(html))


CONTACT_LABELS = ("نام رسمی", "نشانی", "راه تماس")


def _tap_links(text):
    """Plain e-mail addresses and phone numbers (outside links) become mailto:/tel: links."""
    chunks = re.split(r"(<a\b.*?</a>|<[^>]+>)", text, flags=re.S)
    for i, c in enumerate(chunks):
        if i % 2:
            continue
        c = re.sub(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+", lambda m: f'<a href="mailto:{m.group(0)}">{m.group(0)}</a>', c)
        c = re.sub(r"\+\d[\d \-/]{6,}\d",
                   lambda m: f'<a href="tel:{re.sub(r"[^+0-9]", "", m.group(0))}" dir="ltr">{m.group(0)}</a>', c)
        chunks[i] = c
    return "".join(chunks)


def _contact_cards(html):
    """«نهاد مسئول» lists (name, address, phone, source …) are facts, not prose: each item
    becomes a small label over its value, and «a · b» values get one line per part.
    Only lists whose every item starts with «**label:**» and that hold a contact label."""
    def one_list(m):
        items = re.findall(r"<li>(.*?)</li>", m.group(1), flags=re.S)
        pairs = [re.match(r"\s*<strong>([^<]+?):</strong>\s*(.*)", it, flags=re.S) for it in items]
        if len(items) < 2 or not all(pairs) or not any(p.group(1).strip() in CONTACT_LABELS for p in pairs):
            return m.group(0)
        rows = []
        for p in pairs:
            value = p.group(2).strip()
            value = _tap_links(value)
            parts = [x.strip() for x in value.split(" · ")]
            if len(parts) > 1 and all(x.count("<a ") == x.count("</a>") for x in parts):
                value = "".join(f'<span class="isl-kv__part">{x}</span>' for x in parts)
            rows.append(f'<li><span class="isl-kv__k">{p.group(1).strip()}</span>'
                        f'<span class="isl-kv__v">{value}</span></li>')
        return '<ul class="isl-kv">\n' + "\n".join(rows) + "\n</ul>"
    return re.sub(r"<ul>\s*((?:<li>.*?</li>\s*)+)</ul>", one_list, html, flags=re.S)


def on_env(env, config, files, **kwargs):
    """For the header's quick links (overrides/partials/header.html): the line icons, and the `until`
    dates of the current news (the badge on «تازه‌ها»; ui.js drops those that pass after the build)."""
    env.globals["isl_svg"] = _svg
    env.filters["fa"] = lambda v: str(v).translate(FA_DIGITS)
    env.globals["isl_news_until"] = [str(i["until"]) for i in _live(_news_items())]
    return env


def on_nav(nav, config, files, **kwargs):
    """Name each section after its README heading, without the English part in brackets."""
    docs = Path(config["docs_dir"])
    _cards.clear()
    _tree.clear()
    nav.items[:] = [i for i in nav.items if not (i.is_section and any(
        c.is_page and c.file.src_uri.startswith("news/") for c in i.children))]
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
    # A cell that only holds links becomes source numbers — except in directory tables
    # (a «وب‌سایت» or map column), where the links are the content itself.
    text = re.sub(r"<table>.*?</table>", lambda t: t.group(0) if re.search(r"<th[^>]*>[^<]*(?:وب‌سایت|نقشه)", t.group(0))
                  else CELL_LINKS.sub(lambda m: m.group(1) + _cite_links(m.group(2), found) + m.group(3), t.group(0)),
                  text, flags=re.S)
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
# A label right after the icon names its kind; it moves into the icon and leaves the text.
MARK_LABELS = {"تجربه دانشجویان": "people", "تجربه عمومی": "people", "تجربه تکراری گروه": "people",
               "توضیح عمومی ISL": "info", "پیشنهاد ISL": "info"}
LABEL_AFTER = re.compile(r"\s*(?:<strong>)?(" + "|".join(MARK_LABELS) + r")\s*([.:؛—–-])?\s*(?:</strong>)?\s?")
EXPERIENCE_WORDS = re.compile(r"تجربه|تجربی")


def _mark(kind, label):
    return (f'<span class="isl-mark isl-mark--{kind}" role="img" aria-label="{label}">'
            f'<svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2" '
            f'stroke-linecap="round" stroke-linejoin="round">{MARK_ICON[kind]}</svg></span>')


BLOCK_END = ("</li>", "</p>", "</td>", "</th>", "<li", "<ul", "<ol", "<p>", "<p ")


LEGEND_TEXT = {"warn": "نیازمند تأیید یا تکمیل", "info": "توضیح تکمیلی ISL", "people": "تجربه دانشجویان"}


def _marks(html):
    """Each ℹ️ / ⚠️ in the text (not in tag attributes) → a small icon in the same place: as
    written in the handbook, the sign stands before the sentence it is about. No tooltip."""
    out, pos, used = [], 0, []
    for m in re.finditer("ℹ️|⚠️", html):
        if m.start() < pos or html.rfind("<", 0, m.start()) > html.rfind(">", 0, m.start()):
            continue
        end = m.end()
        block_end = min([i for i in (html.find(t, end) for t in BLOCK_END) if i != -1] or [len(html)])
        label = LABEL_AFTER.match(html, end)
        if m.group(0) == "⚠️":
            kind = "warn"
        elif label:
            kind, end = MARK_LABELS[label.group(1)], label.end()
            out.append(html[pos:m.start()] + _mark(kind, LEGEND_TEXT[kind]) + " ")
            pos = end
            used.append(kind)
            continue
        else:
            kind = "people" if EXPERIENCE_WORDS.search(_plain(html[end:min(block_end, end + 200)])[:60]) else "info"
        out.append(html[pos:m.start()] + _mark(kind, LEGEND_TEXT[kind]))
        pos = end
        used.append(kind)
    html = "".join(out) + html[pos:]
    return html


# «← [۲۶. مرکز زبان دانشگاه](…)» — a pointer to another page of the handbook — becomes one
# small, always-the-same «بیشتر» button; the page's name is in its tooltip.
XREF = re.compile(r'←\s*<a href="(?!https?:|#)([^"]+)"([^>]*)>(.*?)</a>', re.S)


XREF_NEXT = re.compile(r'(<a class="isl-more"[^>]*>(?:(?!</a>).)*</a>)(\s*[؛،,]\s*|\s+و\s+)<a href="(?!https?:|#)([^"]+)"([^>]*)>(.*?)</a>', re.S)


def _xref(m, first=1):
    href, attrs, text = m.group(first), m.group(first + 1), m.group(first + 2)
    title = _plain(text)
    num = re.match(r"([۰-۹0-9]+)\.\s*(.*)", title)
    tip = f"صفحه {num.group(1)}: {num.group(2)}" if num else title
    return (f'<a class="isl-more" href="{href}"{attrs} data-tip="{htmllib.escape(tip)}" '
            f'aria-label="بیشتر — {htmllib.escape(tip)}">بیشتر<span aria-hidden="true">←</span></a>')


MORE_A = r'<a class="isl-more"[^>]*>(?:(?!</a>).)*</a>'
MORE_RUN = re.compile(MORE_A + r'(?:(?:\s*[؛،,]\s*|\s+و\s+|\s+)' + MORE_A + r')+', re.S)


def _more_group(m):
    """Two or more «بیشتر» buttons in a row → one «بیشتر ←» label followed by small chips
    with each page's number (its name in the tooltip)."""
    chips = []
    for a in re.finditer(r'<a class="isl-more" href="([^"]+)"([^>]*?) data-tip="([^"]*)"[^>]*>', m.group(0)):
        num = re.match(r"صفحه ([۰-۹0-9]+)", htmllib.unescape(a.group(3)))
        label = num.group(1) if num else "•"
        chips.append(f'<a class="isl-more-chip" href="{a.group(1)}"{a.group(2)} data-tip="{a.group(3)}" '
                     f'aria-label="بیشتر — {a.group(3)}">{label}</a>')
    return ('<span class="isl-more-group"><span class="isl-more-group__k">بیشتر<span aria-hidden="true">←</span></span>'
            + "".join(chips) + "</span>")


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


_BUILD = str(int(__import__("time").time()))


SECTION_LIST = re.compile(r'(<h2 id="[^"]*">صفحه‌های این بخش.*?</h2>)\s*<ul>(.*?)</ul>', re.S)
SECTION_ITEM = re.compile(r'<li><a href="([^"]+)">\s*([۰-۹0-9]+)\.\s*(.*?)</a>\s*(?:[—–-]\s*(.*?))?</li>', re.S)


def _section_cards(html):
    """Section start pages: «صفحه‌های این بخش» as a grid of cards (number, title, what it covers)."""
    def cards(m):
        items = SECTION_ITEM.findall(m.group(2))
        if not items:
            return m.group(0)
        out = "".join(
            f'<a class="isl-pcard" href="{href}"><span class="isl-pcard__n">{num}</span>'
            f'<span class="isl-pcard__body"><span class="isl-pcard__t">{title}</span>'
            + (f'<span class="isl-pcard__d">{desc}</span>' if desc else "")
            + '</span><span class="isl-pcard__go" aria-hidden="true">←</span></a>'
            for href, num, title, desc in items)
        return m.group(1) + f'<nav class="isl-pcards" aria-label="صفحه‌های این بخش">{out}</nav>'
    return SECTION_LIST.sub(cards, html, count=1)


def _drop_toc(html):
    """Remove every <nav class="md-nav md-nav--secondary"> block (nested navs included)."""
    tag = re.compile(r'<nav\b[^>]*md-nav--secondary[^>]*>')
    while True:
        m = tag.search(html)
        if not m:
            return html
        depth, pos = 1, m.end()
        while depth:
            n = re.compile(r"<(/?)nav\b").search(html, pos)
            if not n:
                return html
            depth += -1 if n.group(1) else 1
            pos = n.end()
        end = html.find(">", pos) + 1
        html = html[:m.start()] + html[end:]


def on_post_page(output, page, config, **kwargs):
    """Side menu and prev/next links: the German or English tail of a long title
    («— Anmeldung / Bürgeramt», «(Arriving in Hannover)») is marked so CSS can hide it."""
    def tail(m):
        if not re.search(r"[A-Za-zÄÖÜäöüß]", m.group(3)):
            return m.group(0)
        return f'{m.group(1)}{m.group(2)}<span class="isl-tail">{m.group(3)}</span>{m.group(4)}'
    output = ELLIPSIS.sub(tail, output)
    if page.file.src_uri.endswith("/README.md"):
        output = _section_cards(output)
    if page.file.src_uri != "README.md":
        start, end = output.find("<article"), output.find("</article>")
        if start != -1 and end > start:
            body = _marks(_citations(output[start:end]))
            body = XREF.sub(_xref, body)
            while True:   # «← [A](…)؛ [B](…)»: the second page link becomes a «بیشتر» too
                body, n = XREF_NEXT.subn(lambda m: m.group(1) + m.group(2) + _xref(m, 3), body)
                if not n:
                    break
            body = MORE_RUN.sub(_more_group, body)
            output = output[:start] + body + output[end:]
    output = _new_tab(output, config["site_url"] or "")
    # a new build gets new URLs for our own styles and scripts, so no browser mixes a fresh
    # page with yesterday's cached CSS (or the other way round)
    output = re.sub(r'((?:href|src)="[^"]*assets/[\w-]+\.(?:css|js))"', r'\1?v=' + _BUILD + '"', output)
    start, end = output.find('md-nav--primary'), output.find('md-sidebar--secondary')
    if start != -1 and end > start:
        output = output[:start] + _nav_look(output[start:end]) + output[end:]
    # the «skip to content» link points at the page title's id; pages whose title is built by
    # a hook (home, news list) have none, so the link went nowhere: give the first h1 that id
    if page.file.src_uri == "README.md":
        # the home page's headings are replaced by the hero, so its «On this page» lists (side
        # column and mobile menu) would link to ids that do not exist: leave them out
        output = _drop_toc(output)
    skip = re.search(r'<a href="#([^"]+)" class="md-skip"', output)
    if skip and f'id="{skip.group(1)}"' not in output:
        output = output.replace("<h1>", f'<h1 id="{skip.group(1)}">', 1)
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
