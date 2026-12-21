import asyncio

from playwright.async_api import async_playwright


async def check_search(browser, width):
    page = await browser.new_page(viewport={"width": width, "height": 900})
    started = asyncio.Event()
    release = asyncio.Event()
    finished = asyncio.Event()

    async def delay_default(route):
        if started.is_set():
            return await route.continue_()
        started.set()
        response = await route.fetch()
        await release.wait()
        await route.fulfill(response=response)
        finished.set()

    await page.route("**/profile?*", delay_default)
    await page.goto("http://127.0.0.1:8765/explore")
    await asyncio.wait_for(started.wait(), timeout=15)
    field = page.locator("input").first
    await field.fill("Netflix")
    release.set()
    await asyncio.wait_for(finished.wait(), timeout=15)
    await page.wait_for_load_state("networkidle")
    assert await field.input_value() == "Netflix"
    await field.press("Enter")
    await page.locator("h1").filter(has_text="Netflix").wait_for()
    print(width, "Delayed default profile OK")
    await page.close()


async def main():
    async with async_playwright() as playwright:
        browser = await playwright.chromium.launch()
        try:
            for width in (1366, 390):
                await check_search(browser, width)
        finally:
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
