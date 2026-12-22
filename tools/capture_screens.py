"""Driver that reproduces a cashier session and captures the report figures.

Run while the Flask app is listening on 127.0.0.1:5000:
    python3 tools/capture_screens.py
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:5000"
OUT = Path(__file__).resolve().parent.parent / "docs" / "screenshots"
OUT.mkdir(parents=True, exist_ok=True)

CHROME = "/usr/local/bin/chromium"


def shot(page, name: str) -> None:
    page.wait_for_timeout(350)
    page.screenshot(path=str(OUT / f"{name}.png"), full_page=False)
    print("saved", name)


def main() -> int:
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=CHROME, args=["--no-sandbox"])
        page = browser.new_page(viewport={"width": 1480, "height": 950}, device_scale_factor=2)
        page.goto(BASE)

        # --- Process Sale: scan three products -------------------------------
        for barcode, qty in [("6921168509256", 2), ("6902083891319", 1), ("6923450656181", 3)]:
            page.fill("input[name=barcode]", barcode)
            page.fill("input[name=quantity]", str(qty))
            page.click("form.scanbar button")
        page.wait_for_load_state()
        shot(page, "01_register")

        # --- Payment screen ---------------------------------------------------
        page.click("a.btn.checkout")
        page.wait_for_load_state()
        page.fill("input[name=tendered]", "50.00")
        shot(page, "02_payment")

        # --- Receipt ----------------------------------------------------------
        page.click("button[type=submit]:has-text('Complete payment')")
        page.wait_for_load_state()
        shot(page, "03_receipt")

        # --- Handle Returns ---------------------------------------------------
        page.goto(BASE + "/returns")
        page.fill("input[name=receipt_id]", "1")
        page.click("form.scanbar button")
        page.wait_for_load_state()
        shot(page, "04_returns_lookup")

        # return one bottle of Coke
        page.fill("form[action='/returns/add'] input[name=quantity]", "1")
        page.click("form[action='/returns/add'] button")
        page.wait_for_load_state()
        shot(page, "05_returns_basket")

        page.click("form[action='/returns/commit'] button")
        page.wait_for_load_state()
        shot(page, "06_refund")

        # --- Back office ------------------------------------------------------
        page.goto(BASE + "/inventory")
        page.wait_for_load_state()
        shot(page, "07_inventory")

        page.goto(BASE + "/sales")
        page.wait_for_load_state()
        shot(page, "08_sales_log")

        browser.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
