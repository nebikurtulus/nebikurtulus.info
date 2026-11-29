"""Screenshot the live project sites for their case studies."""
import pathlib, sys
from playwright.sync_api import sync_playwright

out = pathlib.Path(sys.argv[1]) / "images"
out.mkdir(parents=True, exist_ok=True)

# site prefix -> (url, {image name: list of selectors to try, first match wins})
SITES = {
    "shl": ("https://www.sparehourlabs.com/", {"work": ["#work"], "packages": ["#packages"]}),
    "core": ("https://www.corelogic0.com/", {"archive": ["#films", "#archive", "section:has(input[type=search])"],
                                              "playbook": ["#playbook", "section:has-text('AI Video Studio')"]}),
    "lean": ("https://www.leaneats0.com/", {"finder": ["#finder"], "books": ["#books", "#cookbooks"]}),
}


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


with sync_playwright() as p:
    browser = p.chromium.launch()
    for prefix, (url, sections) in SITES.items():
        try:
            # Reduced motion makes scroll-reveal content visible immediately.
            desk = browser.new_page(viewport={"width": 1440, "height": 900}, reduced_motion="reduce")
            desk.goto(url, wait_until="networkidle", timeout=60000)
            desk.wait_for_timeout(2000)
            desk.screenshot(path=str(out / f"{prefix}-hero.png"))
            desk.screenshot(path=str(out / f"{prefix}-card.png"))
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
    browser.close()
print("screenshots saved to", out)
