"""Screenshot the live project sites for their case studies, then build a designed cover for each work card."""
import pathlib, shutil, subprocess, sys, time, urllib.request
from playwright.sync_api import sync_playwright

out = pathlib.Path(sys.argv[1]) / "images"
out.mkdir(parents=True, exist_ok=True)

# site prefix -> (url, {image name: list of selectors to try, first match wins})
SITES = {
    "shl": ("https://www.sparehourlabs.com/", {"work": ["#work"], "packages": ["#packages"]}),
    "core": ("https://www.corelogic0.com/", {"archive": ["#films", "#archive", "section:has(input[type=search])"],
                                              "playbook": ["#playbook", "section:has-text('AI Video Studio')"]}),
    "lean": ("https://www.leaneats0.com/", {"finder": ["#finder"], "books": ["#books", "#cookbooks"]}),
    "beaute": ("https://beauteclinique.net.br/en/", {"treatments": ["#tratamentos"], "about": ["#sobre"], "space": [".sp"], "steps": ["#como"], "where": ["#onde"]}),
    "peri": ("https://peritally.com/", {"privacy": ["#privacy"], "price": ["#price"]}),
}

# Cover look per brand: background, glow accent, browser bar colour, bar text colour, shadow strength, address shown.
COVERS = {
    "shl": ("#10231c", "#e2b54a", "#1c2c26", "#93a69d", 0.55, "sparehourlabs.com"),
    "core": ("#0b0b0b", "#b8913f", "#1b1b1b", "#8d8676", 0.70, "corelogic0.com"),
    "lean": ("#efe8da", "#3f7a55", "#ffffff", "#8a8a8a", 0.22, "leaneats0.com"),
}

# Screen recordings already made for the Spare Hour Labs site; reused for the work cards.
VIDEOS = {"core": "https://www.sparehourlabs.com/work/corelogic", "lean": "https://www.sparehourlabs.com/work/leaneats"}
# Sites with no recording yet get one made here: prefix -> url.
RECORD = {"capy": "https://capyzest.com/", "shl": "https://www.sparehourlabs.com/", "beaute": "https://beauteclinique.net.br/en/", "peri": "https://peritally.com/"}

SCROLL_TOUR = """async () => {
  const sleep = ms => new Promise(r => setTimeout(r, ms));
  await sleep(1200);
  const end = Math.min(document.body.scrollHeight - innerHeight, 5200);
  for (let y = 0; y <= end; y += 5) { window.scrollTo(0, y); await sleep(16); }
  await sleep(1200);
}"""

LOAD_LAZY = """async () => {
  for (let y = 0; y < document.body.scrollHeight; y += 600) { window.scrollTo(0, y); await new Promise(r => setTimeout(r, 250)); }
  window.scrollTo(0, 0);
}"""

HIDE_FIXED = """() => {
  for (const el of document.querySelectorAll('body *')) {
    const pos = getComputedStyle(el).position;
    if (pos === 'fixed' || pos === 'sticky') el.style.setProperty('visibility', 'hidden', 'important');
  }
}"""

COVER_HTML = """<!doctype html><html><head><style>
* {{ box-sizing: border-box; margin: 0; }}
body {{ width: 1200px; height: 1200px; background: {bg}; overflow: hidden; position: relative;
       font-family: -apple-system, 'Helvetica Neue', Arial, sans-serif; }}
.glow {{ position: absolute; inset: 0; background: radial-gradient(ellipse 60% 50% at 45% 48%, {accent}55, transparent 70%); }}
.browser {{ position: absolute; left: 90px; top: 198px; width: 900px; border-radius: 18px; overflow: hidden;
           background: {bar}; box-shadow: 0 40px 90px rgba(0,0,0,{shadow}), 0 0 0 1px rgba(0,0,0,.08); }}
.bar {{ height: 44px; display: flex; align-items: center; gap: 8px; padding: 0 18px; position: relative; }}
.bar i {{ width: 12px; height: 12px; border-radius: 50%; display: block; }}
.bar i:nth-child(1) {{ background: #ff5f57; }} .bar i:nth-child(2) {{ background: #febc2e; }} .bar i:nth-child(3) {{ background: #28c840; }}
.bar span {{ position: absolute; left: 50%; transform: translateX(-50%); font-size: 15px; color: {bartext};
            background: rgba(127,127,127,.12); padding: 6px 70px; border-radius: 8px; }}
.browser img {{ display: block; width: 100%; }}
.phone {{ position: absolute; left: 845px; top: 378px; width: 290px; padding: 11px; border-radius: 48px; background: #0d0d0d;
         box-shadow: 0 40px 80px rgba(0,0,0,{shadow}), inset 0 0 0 2px #333; }}
.screen {{ height: 600px; border-radius: 38px; overflow: hidden; position: relative; background: #fff; }}
.screen img {{ width: 100%; height: 100%; object-fit: cover; object-position: top; display: block; }}
.island {{ position: absolute; top: 10px; left: 50%; transform: translateX(-50%); width: 86px; height: 24px;
          border-radius: 14px; background: #0d0d0d; }}
</style></head><body>
<div class="glow"></div>
<div class="browser"><div class="bar"><i></i><i></i><i></i><span>{domain}</span></div><img src="{hero}"></div>
<div class="phone"><div class="screen"><img src="{mobile}"></div></div>
</body></html>"""


def shoot(page, name, selectors):
    for sel in selectors:
        loc = page.locator(sel).first
        try:
            if loc.count():
                loc.scroll_into_view_if_needed()
                page.wait_for_timeout(1200)
                loc.screenshot(path=str(out / name))
                return
        except Exception as err:  # try the next selector
            print("selector failed", sel, err)
    print("no selector matched for", name)


def dismiss_cookies(page):
    # HubSpot's cookie banner: hide it outright so it never shows in a shot or recording.
    try:
        page.add_style_tag(content="#hs-eu-cookie-confirmation,#hs-banner-parent,#sug{display:none!important} [data-r],[data-reveal]{opacity:1!important;transform:none!important}")
    except Exception:
        pass
    for label in ("Decline", "Reject all"):
        try:
            page.get_by_role("button", name=label).first.click(timeout=2000)
            page.wait_for_timeout(500)
            return
        except Exception:
            pass


# App screens from the product's own site, for its case study.
APP_SCREENS = {"capy-answer.webp": "screen-answer", "capy-feedback.webp": "screen-feedback", "capy-gym.webp": "screen-gym"}


def fetch_app_screens():
    for name, screen in APP_SCREENS.items():
        try:
            req = urllib.request.Request(f"https://capyzest.com/img/{screen}.webp", headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=60) as resp:
                (out / name).write_bytes(resp.read())
        except Exception as err:
            print("could not download", screen, err)


def fetch_videos():
    for prefix, base in VIDEOS.items():
        for ext, name in ((".mp4", f"{prefix}.mp4"), ("-poster.jpg", f"{prefix}-poster.jpg")):
            try:
                req = urllib.request.Request(base + ext, headers={"User-Agent": "Mozilla/5.0"})
                with urllib.request.urlopen(req, timeout=60) as resp:
                    (out / name).write_bytes(resp.read())
            except Exception as err:
                print("could not download", base + ext, err)


def record_scroll(browser, prefix, url):
    """Record a slow scroll through a live site and save it as a small looping mp4."""
    tmp = out / "_rec"
    started = time.time()
    ctx = browser.new_context(viewport={"width": 1200, "height": 750}, record_video_dir=str(tmp),
                              record_video_size={"width": 1200, "height": 750})
    page = ctx.new_page()
    page.goto(url, wait_until="networkidle", timeout=60000)
    dismiss_cookies(page)
    page.wait_for_timeout(1500)
    page.screenshot(path=str(out / f"{prefix}-poster.jpg"), type="jpeg", quality=85)
    skip = time.time() - started
    page.evaluate(SCROLL_TOUR)
    video = page.video
    ctx.close()
    if shutil.which("ffmpeg") is None:
        # No encoder available: keep the browser's own recording (plays in modern browsers).
        shutil.copy(video.path(), out / f"{prefix}.mp4")
        shutil.rmtree(tmp, ignore_errors=True)
        return
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{skip:.2f}", "-i", str(video.path()), "-an",
                    "-vf", "scale=960:-2,fps=24",
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "28", "-pix_fmt", "yuv420p",
                    "-movflags", "+faststart", str(out / f"{prefix}.mp4")], check=True)
    shutil.rmtree(tmp, ignore_errors=True)


def make_cover(browser, prefix):
    hero, mobile = out / f"{prefix}-hero.png", out / f"{prefix}-mobile.png"
    if prefix not in COVERS:
        return
    if not hero.exists() or not mobile.exists():
        print("cover skipped, missing screenshots for", prefix)
        return
    bg, accent, bar, bartext, shadow, domain = COVERS[prefix]
    html = out / f"_{prefix}-cover.html"
    html.write_text(COVER_HTML.format(bg=bg, accent=accent, bar=bar, bartext=bartext, shadow=shadow,
                                      domain=domain, hero=hero.name, mobile=mobile.name), encoding="utf-8")
    page = browser.new_page(viewport={"width": 1200, "height": 1200})
    page.goto(html.resolve().as_uri())
    page.wait_for_timeout(500)
    page.screenshot(path=str(out / f"{prefix}-card.png"))
    page.close()
    html.unlink()


with sync_playwright() as p:
    browser = p.chromium.launch()
    for prefix, (url, sections) in SITES.items():
        try:
            # Reduced motion makes scroll-reveal content visible immediately.
            desk = browser.new_page(viewport={"width": 1440, "height": 900}, reduced_motion="reduce")
            desk.goto(url, wait_until="networkidle", timeout=60000)
            desk.wait_for_timeout(2000)
            dismiss_cookies(desk)
            desk.screenshot(path=str(out / f"{prefix}-hero.png"))
            # Load lazy images and hide the sticky menu so section shots are clean.
            desk.evaluate(LOAD_LAZY)
            desk.wait_for_timeout(1000)
            desk.evaluate(HIDE_FIXED)
            for key, selectors in sections.items():
                shoot(desk, f"{prefix}-{key}.png", selectors)
            desk.close()
            phone = browser.new_page(viewport={"width": 390, "height": 844}, device_scale_factor=2, reduced_motion="reduce")
            phone.goto(url, wait_until="networkidle", timeout=60000)
            phone.wait_for_timeout(2000)
            phone.screenshot(path=str(out / f"{prefix}-mobile.png"))
            phone.close()
        except Exception as err:
            print("could not capture", url, err)
        try:
            make_cover(browser, prefix)
        except Exception as err:
            print("could not build cover for", prefix, err)
    fetch_videos()
    fetch_app_screens()
    for prefix, url in RECORD.items():
        try:
            record_scroll(browser, prefix, url)
        except Exception as err:
            print("could not record", url, err)
    for prefix in SITES:
        # Without a poster the card would show an empty frame until the video loads.
        if not (out / f"{prefix}-poster.jpg").exists() and (out / f"{prefix}-hero.png").exists():
            shutil.copy(out / f"{prefix}-hero.png", out / f"{prefix}-poster.jpg")
    browser.close()
print("screenshots saved to", out)
