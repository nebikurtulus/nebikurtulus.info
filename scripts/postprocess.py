"""Clean the mirrored Webflow pages for static hosting on GitHub Pages."""
import copy, pathlib, re, sys
from urllib.parse import parse_qs, urlparse
from bs4 import BeautifulSoup

root = pathlib.Path(sys.argv[1])
HOST = "https://nebikurtulus-com-719b786d096ccc4be2db6a.webflow.io"
BADGE_CSS = "<style>.w-webflow-badge{display:none!important}</style>"

CONTENT = pathlib.Path(__file__).resolve().parent.parent / "content"
REMOVE_WIP = ("AI VIDEO STUDIO", "THE SOFT START PLANNER", "VEIL & VESPER")


def build_case_study(slug, title, description):
    """Make a new case study page from the Airbnb page's shell (nav, footer, styles, scripts)."""
    shell = root / "airbnb.html"
    body = CONTENT / f"{slug}.html"
    if not shell.exists() or not body.exists():
        return
    soup = BeautifulSoup(shell.read_text(encoding="utf-8"), "html.parser")
    old = soup.select_one(".ll-wrap")
    if old is None:
        return
    old.replace_with(BeautifulSoup(body.read_text(encoding="utf-8"), "html.parser"))
    if soup.title:
        soup.title.string = title
    for meta in soup.find_all("meta"):
        key = meta.get("name") or meta.get("property") or ""
        if key in ("description", "og:description", "twitter:description"):
            meta["content"] = description
        if key in ("og:title", "twitter:title"):
            meta["content"] = title
    (root / f"{slug}.html").write_text(str(soup), encoding="utf-8")


def edit_home(soup):
    """Home page: drop e-book and Etsy cards from Currently building, add the Spare Hour Labs case study."""
    cards = soup.select(".wip-card-2")
    for card in cards:
        text = card.get_text(" ", strip=True).upper()
        if any(name in text for name in REMOVE_WIP):
            card.decompose()
    for i, card in enumerate(soup.select(".wip-card-2"), start=1):
        for el in card.find_all(string=re.compile(r"^\s*0\d\s*$")):
            el.replace_with(f"{i:02d}")
            break
        for el in card.find_all(string=re.compile("recipe e-book")):
            el.replace_with(re.sub(r",? plus a recipe e-book", "", el))

    boxes = soup.select(".project-box")
    if not boxes or soup.find("a", href="/spare-hour-labs"):
        return
    card = copy.copy(boxes[0])
    for a in card.find_all("a", href=True):
        a["href"] = "/spare-hour-labs"
    img = card.select_one(".project-im2g")
    if img is not None:
        img["style"] = "background-image:url('/images/shl-card.png');background-size:cover;background-position:50% 0%"
    heading = card.find(["h2", "h3"])
    if heading is not None:
        heading.string = "Spare Hour Labs: designing a studio that sells less busywork"
    para = card.find("p")
    if para is not None:
        para.string = ("Positioning, brand and website for my own automation and web studio for Toronto small "
                       "businesses, built with AI tools and designed to earn trust before there is proof.")
    boxes[0].insert_before(card)


build_case_study(
    "spare-hour-labs",
    "Spare Hour Labs: Brand & Website Case Study | Nebi Kurtulus",
    "How I designed the positioning, brand and website for Spare Hour Labs, my automation and web studio for Toronto small businesses.",
)

for page in root.rglob("*.html"):
    html = page.read_text(encoding="utf-8")
    soup = BeautifulSoup(html, "html.parser")

    # 1. Drop the RhytMix case study card from the home page work grid.
    for a in soup.find_all("a", href=re.compile("rhythmix", re.I)):
        box = a.find_parent(class_="project-box")
        if box is not None:
            box.decompose()
        elif a.parent is not None:
            # Any other link to RhytMix (e.g. "next project") points back to the work list.
            a["href"] = "/#work"

    # 2. Make links to the old staging host relative so they stay on the new domain.
    for tag in soup.find_all(href=True):
        if tag["href"].startswith(HOST):
            tag["href"] = tag["href"][len(HOST):] or "/"

    # 3. wget may rewrite links to "page.html"; GitHub Pages serves clean URLs, so keep them clean.
    for tag in soup.find_all("a", href=True):
        h = tag["href"]
        if not h.startswith(("http", "mailto:", "tel:", "#")) and h.endswith(".html"):
            h = h[:-5]
            tag["href"] = "/" if h in ("index", "/index") else h

    # 4. Load embedded videos straight from YouTube over https (the embed.ly wrapper breaks off Webflow).
    for frame in soup.find_all("iframe", src=True):
        src = frame["src"]
        if src.startswith("//"):
            src = "https:" + src
        if "embedly.com" in src:
            original = parse_qs(urlparse(src).query).get("src")
            if original:
                src = original[0]
        frame["src"] = src

    # 5. Keep the current day job off the site: drop sentences about working at a bank.
    for text in soup.find_all(string=re.compile(r"big banks|banking operations")):
        if "big banks" in text:
            # About bio: remove the whole paragraph and the line breaks that followed it.
            for _ in range(2):
                nxt = text.find_next_sibling()
                if nxt is not None and nxt.name == "br":
                    nxt.decompose()
            text.extract()
        else:
            text.replace_with(re.sub(r"\s*The idea came from what I see every day working in banking operations\.", "", text))

    # 6. The Etsy shops are no longer shown, so the bio should not mention them.
    for text in soup.find_all(string=re.compile("on Etsy and Gumroad")):
        text.replace_with(text.replace(" on Etsy and Gumroad", ""))

    if page.name == "index.html" and page.parent == root:
        edit_home(soup)

    out = str(soup)
    out = out.replace("</head>", BADGE_CSS + "</head>", 1)
    page.write_text(out, encoding="utf-8")
    print("cleaned", page)
