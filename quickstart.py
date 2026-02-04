from playwright.sync_api import sync_playwright
import csv
from datetime import datetime
import psycopg2
from psycopg2.extras import execute_values

url_link = "http://www.bilietai.lt/lit/"
search_term = "vilnius"

def parse_date(date_str):
    if not date_str:
        return None
    return datetime.strptime(date_str[-10:], "%Y-%m-%d").date()

pw = sync_playwright().start()
browser = pw.firefox.launch(headless=False)
page = browser.new_page()
page.goto(url_link)

try:
    cookie_button = page.locator("#CybotCookiebotDialogBodyLevelButtonLevelOptinAllowAll")
    cookie_button.wait_for(state="visible", timeout=5000)
    cookie_button.click()
except:
    pass

ad_close_button = page.locator("div.popupbanner_close")

try:
    ad_close_button.wait_for(state="visible", timeout=5000)
    ad_close_button.click()
except:
    pass


search_input = page.locator("input[name='search']")
search_input.fill(search_term)
search_input.press("Enter")

events_container = page.locator("div.search_results_main")
events_container.first.wait_for(state="visible", timeout=3000)

page_block = page.locator("div.content_inner_center")
pages = page_block.locator("a.pager_page")
page_count = pages.count()
page_hrefs = [pages.nth(i).get_attribute("href") for i in range(page_count)]

events = []


def extract_events():
    top_elements = events_container.locator("span.event_short_top")
    bottom_elements = events_container.locator("span.event_short_bottom")
    top_count = top_elements.count()
    bottom_count = bottom_elements.count()

    for i in range(top_count):
        event_top = top_elements.nth(i)
        event_bottom = bottom_elements.nth(i)

        title = event_top.locator("span.event_short_title").first.inner_text()

        date = (
            event_bottom.locator("span.mobile_layout_list_mobile_hidden").first.inner_text()
            if event_bottom.locator("span.mobile_layout_list_mobile_hidden").count() > 0
            else None
        )

        time = (
            event_bottom.locator("span.event_short_time").first.inner_text()
            if event_bottom.locator("span.event_short_time").count() > 0
            else None
        )

        venue = (
            event_bottom.locator("span.event_short_venue_text").first.inner_text()
            if event_bottom.locator("span.event_short_venue_text").count() > 0
            else None
        )

        events.append({
            "title" : title,
            "date" : parse_date(date),
            "time" : time,
            "venue" : venue,
            "city" : search_term.title(),
        })

for href in page_hrefs:
    full_url = f"{url_link}search:{search_term}{href[-8:]}"
    page.goto(full_url)
    page.wait_for_timeout(1000)
    extract_events()

for aggregate in events:
    print("####### Information about event ######")
    for k, v in aggregate.items():
        print(f"{k.title()}: {v}")


## writing to a file

# with open("events.csv", "w", newline="", encoding="utf-8") as f:
#     writer = csv.DictWriter(
#         f,
#         fieldnames=events[0].keys(),
#     )
#     writer.writeheader()
#     writer.writerows(events)



# PostgreSQL connection parameters
db_params = {
    "host": "localhost",
    "database": "eventsdb",
    "user": "myuser",
    "password": "mypassword",
}

# Connect to PostgreSQL
conn = psycopg2.connect(**db_params)
cur = conn.cursor()

# Prepare insert
insert_query = """
    INSERT INTO events (title, date, time, venue, city)
    VALUES %s
    ON CONFLICT DO NOTHING;
"""

# Convert events to tuples
event_tuples = [
    (e["title"], e["date"], e["time"], e["venue"], e["city"]) for e in events
]

# Insert all events at once
execute_values(cur, insert_query, event_tuples)

# Commit and close
conn.commit()
cur.close()
conn.close()
print(f"{len(events)} events saved to PostgreSQL!")

