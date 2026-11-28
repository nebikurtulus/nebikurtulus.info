"""Clean the mirrored Webflow pages for static hosting on GitHub Pages."""
import pathlib, re, sys
from urllib.parse import parse_qs, urlparse
from bs4 import BeautifulSoup

root = pathlib.Path(sys.argv[1])
HOST = "https://nebikurtulus-com-719b786d096ccc4be2db6a.webflow.io"
BADGE_CSS = "<style>.w-webflow-badge{display:none!important}</style>"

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

    out = str(soup)
    out = out.replace("</head>", BADGE_CSS + "</head>", 1)
    page.write_text(out, encoding="utf-8")
    print("cleaned", page)
