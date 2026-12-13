from playwright.sync_api import sync_playwright


def capture_poster(url):

    with sync_playwright() as p:

        browser = p.chromium.launch(headless=True)

        try:
            page = browser.new_page(
                viewport={"width": 1400, "height": 2000},
                device_scale_factor=2
            )

            page.goto(url, wait_until="load")
            # goes to posts webpage and waits for the page's load event

            page.evaluate("document.fonts.ready")
            # executes js inside chromium and waits for custom fonts to finish loading

            poster = page.locator("#poster")
            # locates the html element with id="poster"

            image = poster.screenshot(type="png")
            # takes a ss of tht particular element
            # stored as bytes in server rather than a file on server in a variable image

            return image

        finally:
            browser.close()