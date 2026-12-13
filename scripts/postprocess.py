"""Clean the mirrored Webflow pages for static hosting on GitHub Pages."""
import copy, pathlib, re, sys
from urllib.parse import parse_qs, urlparse
from bs4 import BeautifulSoup

root = pathlib.Path(sys.argv[1])
HOST = "https://nebikurtulus-com-719b786d096ccc4be2db6a.webflow.io"
BADGE_CSS = "<style>.w-webflow-badge{display:none!important}</style>"

CONTENT = pathlib.Path(__file__).resolve().parent.parent / "content"
# Cover background per card image, so the cover can show whole on any card shape.
COVER_BG = {"shl-card.png": "#10231c", "core-card.png": "#0b0b0b", "lean-card.png": "#efe8da"}
# Work card media: slug -> (file prefix, domain). Cards show a looping screen recording in a browser frame.
SHOTS = {"spare-hour-labs": ("shl", "sparehourlabs.com"), "corelogic": ("core", "corelogic0.com"),
         "leaneats": ("lean", "leaneats0.com"), "peritally": ("peri", "peritally.com"),
         "beaute-clinique": ("beaute", "beauteclinique.net.br"), "control-center": ("auto", "control center")}
PORTRAIT = "/images/nebi-portrait.jpg"  # the hero photo, edited to sit on the site's pure black background
SHOT_HTML = ('<div class="nk-shot"><span class="nk-bar"><i></i><i></i><i></i><em>{domain}</em></span>'
             '<video class="nk-vid" src="/images/{prefix}.mp4" poster="/images/{prefix}-poster.jpg" '
             'autoplay muted loop playsinline preload="metadata"></video>'
             '<span class="nk-live"><span{dot}></span>{label}</span></div>')
SHOT_CSS = """<style>
.nk-shot{position:relative;width:100%;max-height:100%;display:flex;flex-direction:column;border-radius:14px;overflow:hidden;
 background:#0f1a16;box-shadow:0 30px 70px -30px rgba(0,0,0,.75)}
.nk-bar{flex:none;display:flex;align-items:center;gap:6px;height:32px;padding:0 14px;background:#1d2a26;border-bottom:1px solid rgba(255,255,255,.06)}
.nk-bar i{width:9px;height:9px;border-radius:50%;display:block}
.nk-bar i:nth-child(1){background:#ff5f57}.nk-bar i:nth-child(2){background:#febc2e}.nk-bar i:nth-child(3){background:#28c840}
.nk-bar em{margin-left:12px;flex:0 1 260px;height:20px;border-radius:6px;background:rgba(255,255,255,.07);color:#cfd8d4;
 font:500 11px/20px Inter,Arial,sans-serif;font-style:normal;text-align:center}
.nk-vid{display:block;width:100%;aspect-ratio:16/10;min-height:0;flex:0 1 auto;object-fit:cover;object-position:top}
.nk-live{position:absolute;left:14px;bottom:14px;display:inline-flex;align-items:center;gap:8px;padding:7px 12px;border-radius:99px;
 background:rgba(16,32,28,.82);backdrop-filter:blur(6px);color:#fff;font:600 12px/1 Inter,Arial,sans-serif;letter-spacing:.02em}
.nk-live span{width:7px;height:7px;border-radius:50%;background:#3ddc84;box-shadow:0 0 0 3px rgba(61,220,132,.25)}
</style>"""
REMOVE_WIP = ("AI VIDEO STUDIO", "THE SOFT START PLANNER", "VEIL & VESPER", "CORELOGIC", "LEANEATS")

# New case studies added on top of the Webflow ones: slug, card image, card title, card text, page title, meta description.
CASE_STUDIES = [
    ("control-center", "auto-card.png",
     "Control Center: one dashboard to measure and publish across every account",
     "A web app I designed and built for five brands: every account's numbers on one screen, advice from my own posts, and one approval to post everywhere.",
     "Control Center: Social Media Dashboard Case Study | Nebi Kurtulus",
     "How I designed and built Control Center, a dashboard and publishing tool for five brands across YouTube, Instagram, Facebook and TikTok."),
    ("beaute-clinique", "beaute-card.png",
     "Beauté Clinique: a boutique clinic site that puts one specialist first",
     "Research, design, a four-language build and online booking that help a one-practitioner aesthetics clinic stand out from the chains on its street.",
     "Beauté Clinique: Client Website Case Study | Nebi Kurtulus",
     "How I researched, designed and built beauteclinique.net.br, a four-language site with online booking for a boutique aesthetics clinic."),
    ("peritally", "peri-card.png",
     "Peritally: a private perimenopause tracker for the doctor's visit",
     "UX research, design and build of an iPhone app: ten-second daily logging, before-and-after dose charts and a one-page doctor report, with every byte kept on the phone.",
     "Peritally: iOS App UX Case Study | Nebi Kurtulus",
     "How I researched, designed and built Peritally, a private perimenopause and HRT symptom tracker with a one-page doctor report."),
    ("spare-hour-labs", "shl-card.png",
     "Spare Hour Labs: designing a studio that sells less busywork",
     "Positioning, brand and website for my own automation and web studio for Toronto small businesses, built with AI tools and designed to earn trust before there is proof.",
     "Spare Hour Labs: Brand & Website Case Study | Nebi Kurtulus",
     "How I designed the positioning, brand and website for Spare Hour Labs, my automation and web studio for Toronto small businesses."),
    ("corelogic", "core-card.png",
     "CoreLogic: a home for an AI military history channel",
     "A searchable archive of 87 AI-made short films, a newsletter funnel and a playbook sold on the brand's own Stripe checkout, for a channel with 3.9M views.",
     "CoreLogic: Content Brand & Website Case Study | Nebi Kurtulus",
     "How I designed and built corelogic0.com: a searchable film archive, newsletter funnel and Stripe checkout for an AI military history channel."),
    ("leaneats", "lean-card.png",
     "LeanEats: a recipe brand you can search by macros",
     "A macro finder that filters every recipe by calories and protein, mood-based browsing and a three-tier cookbook store on Stripe for my healthy recipe brand.",
     "LeanEats: Recipe Brand & Website Case Study | Nebi Kurtulus",
     "How I designed and built leaneats0.com: a macro finder, mood-based browsing and a cookbook store for a healthy recipe brand."),
]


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


SITE = "https://nebikurtulus.info"
EMAIL = "nebi.kurtuluss@gmail.com"  # the address on the public resume
LINKEDIN = "https://www.linkedin.com/in/nebi-kurtulus/"
HOME_TITLE = "Nebi Kurtulus: Creative Technologist | Design, Generative AI & AI-Built Products | Toronto"
HOME_DESC = ("Creative technologist in Toronto with a product design background, designing products and building them with AI: a publishing dashboard for five brands, "
             "an iPhone health app, client websites and UX research case studies.")
MORE_CSS = """<style>
.nk-more{grid-column:1/-1;width:100%;display:flex;align-items:center;gap:18px;margin:28px 0 4px;color:#fff;
 font:600 14px/1 Montserrat,Inter,Arial,sans-serif;letter-spacing:.14em;text-transform:uppercase}
.nk-more:after{content:"";flex:1;height:1px;background:rgba(255,255,255,.18)}
.nk-mail{margin:22px 0 0;color:#fff;font:400 16px/1.5 Montserrat,Inter,Arial,sans-serif}
.nk-mail a{color:#fabc05;text-decoration:underline}
</style>"""
CONTACT_JS = """<script>
document.addEventListener('DOMContentLoaded',function(){var f=document.getElementById('email-form-2');if(!f)return;
f.addEventListener('submit',function(e){e.preventDefault();var v=function(n){var el=f.elements[n];return el?el.value.trim():''};
var name=(v('name')+' '+v('Last-Name')).trim();
var body=v('Business-2')+'\n\n'+name+'\n'+v('Email');
location.href='mailto:%s?subject='+encodeURIComponent('Portfolio contact from '+name)+'&body='+encodeURIComponent(body);});});
</script>""" % EMAIL


def set_meta(soup, title, description):
    if soup.title:
        soup.title.string = title
    for meta in soup.find_all("meta"):
        key = meta.get("name") or meta.get("property") or ""
        if key in ("description", "og:description", "twitter:description"):
            meta["content"] = description
        if key in ("og:title", "twitter:title"):
            meta["content"] = title


def fix_contact(soup):
    """The Webflow form has no backend off Webflow: open the visitor's mail app with the message, and show the address."""
    form = soup.find("form", id="email-form-2")
    if form is None:
        return
    for attr in [a for a in form.attrs if a.startswith("data-wf")]:
        del form[attr]
    wrap = form.find_parent(class_="w-form")
    if wrap is not None:
        wrap["class"] = [c for c in wrap["class"] if c != "w-form"]  # keeps Webflow's script from taking over the submit
        for box in wrap.select(".w-form-done, .w-form-fail"):
            box.decompose()
    btn = form.find("input", type="submit")
    if btn is not None:
        btn["value"] = "SEND EMAIL"
        btn.attrs.pop("data-wait", None)
    form.insert_after(BeautifulSoup(
        f'<p class="nk-mail">Or email me directly: <a href="mailto:{EMAIL}">{EMAIL}</a></p>', "html.parser"))
    if soup.body is not None:
        soup.body.append(BeautifulSoup(CONTACT_JS, "html.parser"))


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

    # Older case studies no longer shown on the site.
    for box in soup.select(".project-box"):
        if any(name in box.get_text(" ", strip=True).upper() for name in ("LEAFLOVE", "IOS CONTROL CENTER")):
            box.decompose()

    boxes = soup.select(".project-box")
    if not boxes:
        return
    first = boxes[0]
    for slug, image, title, text, _, _ in CASE_STUDIES:
        if soup.find("a", href=f"/{slug}"):
            continue
        card = copy.copy(first)
        for a in card.find_all("a", href=True):
            a["href"] = f"/{slug}"
        img = card.select_one(".project-im2g")
        if img is not None:
            prefix, domain = SHOTS[slug]
            img["style"] = "background:#10201c;display:flex;align-items:center;justify-content:center;padding:16px"
            img.clear()
            private = slug == "control-center"  # an owner-only internal app, not a public site
            label = "Private app \u00b7 owner only" if private else f"Live site \u00b7 {domain}"
            dot = ' style="background:#f2b544;box-shadow:0 0 0 3px rgba(242,181,68,.25)"' if private else ""
            img.append(BeautifulSoup(SHOT_HTML.format(prefix=prefix, domain=domain, label=label, dot=dot), "html.parser"))
        heading = card.find(["h2", "h3"])
        if heading is not None:
            heading.string = title
        para = card.find("p")
        if para is not None:
            para.string = text
        first.insert_before(card)

    # Airbnb goes to the end of the work list.
    boxes = soup.select(".project-box")
    for box in boxes:
        if box.find("a", href=re.compile(r"airbnb", re.I)) and box is not boxes[-1]:
            boxes[-1].insert_after(box.extract())
            break

    # Four lead case studies, then the rest under "More work": hiring teams read two or three, so the strongest go first.
    def box_for(pattern):
        for b in soup.select(".project-box"):
            if b.find("a", href=re.compile(pattern, re.I)):
                return b
        return None
    peri, shouldice, rest = box_for(r"/peritally"), box_for(r"shouldice"), box_for(r"/spare-hour-labs")
    if peri is not None and shouldice is not None:
        peri.insert_after(shouldice.extract())
    if rest is not None and soup.select_one(".nk-more") is None:
        rest.insert_before(BeautifulSoup('<div class="nk-more"><span>More work</span></div>', "html.parser"))

    # Hero line and page title say what the work shows: a designer who also builds with AI.
    for text in soup.find_all(string=re.compile(r"Design systems and hands-on AI")):
        text.replace_with("Creative technologist in Toronto. I design products and build them with AI.")
    set_meta(soup, HOME_TITLE, HOME_DESC)

    # Selected work first, "Currently building" after it.
    wip = soup.select_one(".wip-section-2")
    work = soup.select_one(".section-3")
    if wip is not None and work is not None:
        block = wip
        while block.parent is not None and block.parent.name == "section" and len(block.parent.find_all(recursive=False)) == 1:
            block = block.parent
        work.insert_after(block.extract())


RESUME = "/Nebi_Kurtulus_Resume.pdf"


def add_resume_link(soup):
    """Add a Resume link next to the last item of the main navigation, styled like its neighbours."""
    # Old resume links from Webflow (a Drive file or a PDF on the CDN) point to an outdated copy: send them to the current PDF.
    replaced = False
    for a in soup.find_all("a", href=True):
        h = a["href"].lower()
        label = a.get_text(" ", strip=True).lower()
        if (h.endswith(".pdf") or "drive.google.com" in h or "docs.google.com" in h
                or label in ("resume", "cv", "my resume", "download resume", "download cv")):
            a["href"] = RESUME
            a["target"] = "_blank"
            a["rel"] = "noopener"
            replaced = True
    if replaced or soup.find("a", href=RESUME):
        return
    nav = soup.select_one(".w-nav-menu") or soup.find("nav")
    if nav is None:
        return
    links = [a for a in nav.find_all("a", href=True) if a.get_text(strip=True)]
    if not links:
        return
    last = links[-1]
    link = copy.copy(last)
    link["href"] = RESUME
    link["target"] = "_blank"
    link["rel"] = "noopener"
    for cls in ("w--current",):
        if cls in link.get("class", []):
            link["class"].remove(cls)
    link.attrs.pop("aria-current", None)
    texts = [t for t in link.find_all(string=True) if t.strip()]
    if texts:
        texts[0].replace_with("Resume")
        for t in texts[1:]:
            t.replace_with("")
    else:
        link.string = "Resume"
    last.insert_after(link)


for slug, _, _, _, page_title, description in CASE_STUDIES:
    build_case_study(slug, page_title, description)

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

    add_resume_link(soup)

    # Leftovers from the old template: a fallback box with a placeholder link, a dead Behance profile, an old LinkedIn address.
    for el in soup.select("#fallback-message"):
        el.decompose()
    for a in soup.find_all("a", href=re.compile(r"behance\.net", re.I)):
        a.decompose()
    for a in soup.find_all("a", href=re.compile(r"linkedin\.com/in/", re.I)):
        a["href"] = LINKEDIN
    for span in soup.select("#current-year"):
        span.string = "2026"
    fix_contact(soup)
    # Pages still carrying the old template title get the current one.
    if soup.title and soup.title.string and "UX/UI Designer" in soup.title.string:
        name = {"about.html": "About | ", "contact.html": "Contact | "}.get(page.name, "")
        set_meta(soup, name + HOME_TITLE, HOME_DESC)
    # Link previews (LinkedIn, Slack, iMessage) need an image.
    if soup.head is not None and not soup.head.find("meta", property="og:image"):
        for tag in (f'<meta property="og:image" content="{SITE}/images/og.jpg"/>',
                    f'<meta name="twitter:image" content="{SITE}/images/og.jpg"/>'):
            soup.head.append(BeautifulSoup(tag, "html.parser"))

    # New hero portrait on a pure black background.
    for img in soup.find_all("img", src=re.compile(r"photo-3\.jpg")):
        img["src"] = PORTRAIT
        img.attrs.pop("srcset", None)
        img.attrs.pop("sizes", None)

    if page.name == "index.html" and page.parent == root:
        edit_home(soup)
        if soup.head is not None:
            soup.head.append(BeautifulSoup(SHOT_CSS, "html.parser"))

    out = str(soup)
    out = re.sub(r"(©\s*(?:Nebi Kurtulus\s*)?)20(?:1\d|2[0-5])", r"\g<1>2026", out)  # footer year from the old template
    out = out.replace("</head>", BADGE_CSS + MORE_CSS + "</head>", 1)
    page.write_text(out, encoding="utf-8")
    print("cleaned", page)
