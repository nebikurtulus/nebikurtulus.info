"""Screenshot the live Spare Hour Labs site for its case study."""
import pathlib, sys
from playwright.sync_api import sync_playwright

out = pathlib.Path(sys.argv[1]) / "images"
out.mkdir(parents=True, exist_ok=True)
URL = "https://www.sparehourlabs.com/"

with sync_playwright() as p:
    browser = p.chromium.launch()
    # Reduced motion makes scroll-reveal content visible immediately.
    desk = browser.new_page(viewport={"width": 1440, "height": 900}, device_scale_factor=1, reduced_motion="reduce")
    desk.goto(URL, wait_until="networkidle")
    desk.wait_for_timeout(1500)
    desk.screenshot(path=str(out / "shl-hero.png"))
    desk.screenshot(path=str(out / "shl-card.png"), clip={"x": 0, "y": 0, "width": 1440, "height": 900})
    desk.locator("#work").screenshot(path=str(out / "shl-work.png"))
    desk.locator("#packages").screenshot(path=str(out / "shl-packages.png"))
    phone = browser.new_page(viewport={"width": 390, "height": 844}, device_scale_factor=2, reduced_motion="reduce")
    phone.goto(URL, wait_until="networkidle")
    phone.wait_for_timeout(1500)
    phone.screenshot(path=str(out / "shl-mobile.png"))
    browser.close()
print("screenshots saved to", out)
