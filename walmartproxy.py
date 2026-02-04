from playwright.sync_api import sync_playwright

proxies = {
    "server" : "brd.superproxy.io:33335",
    "username" : "brd-customer-hl_1bc6dea9-zone-pklns_zone",
    "password" : "vf0af2y1lenm",
}

pw = sync_playwright().start()

browser = pw.firefox.launch(
    headless=False,
    slow_mo=5000,
    proxy=proxies
)

page = browser.new_page()
page.goto("http://www.geektime.co.il")

# page.locator("xpath=//input[@aria-label='Search']").fill("testing")
# page.keyboard.press('Enter')

page.screenshot(path="exmple.png")
browser.close()