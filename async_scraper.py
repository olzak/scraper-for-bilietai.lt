import asyncio
import csv
from datetime import datetime
from playwright.async_api import async_playwright

url_link = "https://www.bilietai.lt/lit/"
search_term = "vilnius"


def parse_date(date_str):
    if not date_str:
        return None
    try:
        return datetime.strptime(date_str[-10:], "%Y-%m-%d").date()
    except ValueError:
        return None


async def accept_cookies_and_ads(page):
    try:
        await page.locator(
            "#CybotCookiebotDialogBodyLevelButtonLevelOptinAllowAll"
        ).click(timeout=5000)
    except:
        pass

    try:
        await page.locator("div.popupbanner_close").click(timeout=5000)
    except:
        pass


async def extract_events(page):
    events = []

    container = page.locator("div.search_results_main")
    await container.wait_for(state="visible", timeout=10000)

    tops = container.locator("span.event_short_top")
    bottoms = container.locator("span.event_short_bottom")

    count = await tops.count()
    print(f"  → Found {count} events")

    for i in range(count):
        top = tops.nth(i)
        bottom = bottoms.nth(i)

        title = await top.locator(
            "span.event_short_title"
        ).first.inner_text()

        date = None
        if await bottom.locator(
            "span.mobile_layout_list_mobile_hidden"
        ).count() > 0:
            date = await bottom.locator(
                "span.mobile_layout_list_mobile_hidden"
            ).first.inner_text()

        time = None
        if await bottom.locator("span.event_short_time").count() > 0:
            time = await bottom.locator(
                "span.event_short_time"
            ).first.inner_text()

        venue = None
        if await bottom.locator(
            "span.event_short_venue_text"
        ).count() > 0:
            venue = await bottom.locator(
                "span.event_short_venue_text"
            ).first.inner_text()

        events.append(
            {
                "title": title,
                "date": parse_date(date),
                "time": time,
                "venue": venue,
                "city": search_term.title(),
            }
        )

    return events


async def main():
    async with async_playwright() as pw:
        browser = await pw.firefox.launch(headless=False)
        page = await browser.new_page()

        print("Opening site…")
        await page.goto(url_link)
        await accept_cookies_and_ads(page)

        print("Searching…")
        await page.fill("input[name='search']", search_term)
        await page.press("input[name='search']", "Enter")

        # CRITICAL WAIT
        await page.locator("div.search_results_main").wait_for(
            state="visible", timeout=10000
        )

        # Get pagination
        pages = page.locator("a.pager_page")
        page_count = await pages.count()

        hrefs = []
        if page_count > 0:
            hrefs = [
                await pages.nth(i).get_attribute("href")
                for i in range(page_count)
            ]
        else:
            # Single-page fallback
            hrefs = [""]

        events = []

        for i, href in enumerate(hrefs, start=1):
            if href:
                full_url = f"{url_link}search:{search_term}{href[-8:]}"
                await page.goto(full_url)
            else:
                full_url = page.url

            print(f"Scraping page {i}: {full_url}")
            page_events = await extract_events(page)
            events.extend(page_events)

        await browser.close()
        return events


# ---------- RUN ----------
events = asyncio.run(main())

# ---------- WRITE CSV ----------
csv_file = "events.csv"

with open(csv_file, "w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(
        f,
        fieldnames=["title", "date", "time", "venue", "city"]
    )
    writer.writeheader()
    writer.writerows(events)

print(f"\n✅ {len(events)} events saved to {csv_file}")
