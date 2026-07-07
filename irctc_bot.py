import asyncio
import threading
from pathlib import Path
from typing import Dict, List, Optional

from playwright.async_api import Browser, Page, async_playwright


class IRCTCBot:
    """Local educational login and train-booking flow automation."""

    def __init__(self, log_callback=None, status_callback=None, captcha_callback=None):
        self.log_callback = log_callback
        self.status_callback = status_callback
        self.captcha_callback = captcha_callback
        self.browser: Optional[Browser] = None
        self.page: Optional[Page] = None
        self.playwright = None
        self.stop_requested = False
        self.captcha_event = threading.Event()

    def log(self, message: str):
        print(message)
        if self.log_callback:
            self.log_callback(message)

    def status(self, message: str):
        print(f"STATUS: {message}")
        if self.status_callback:
            self.status_callback(message)

    async def launch(self):
        self.status("Browser launch ho raha hai...")
        self.playwright = await async_playwright().start()
        self.browser = await self.playwright.chromium.launch(headless=False)
        context = await self.browser.new_context(
            viewport={"width": 1366, "height": 900},
            locale="en-IN",
            timezone_id="Asia/Kolkata",
        )
        self.page = await context.new_page()
        self.page.set_default_timeout(15000)
        self.log("Browser launch ho gaya.")

    async def open_local_page(self, filename: str, wait_selector: str):
        page_path = Path(__file__).resolve().parent / "demo_site" / filename
        if not page_path.exists():
            raise FileNotFoundError(f"Demo page nahi mili: {page_path}")
        await self.page.goto(page_path.as_uri(), wait_until="domcontentloaded")
        await self.page.wait_for_selector(wait_selector)

    # ---------------- LOGIN FLOW ----------------
    async def open_login_demo(self):
        await self.open_local_page("login.html", "#loginForm")
        self.log("Separate login page open ho gayi.")

    async def fill_login_form(self, username: str, password: str):
        self.status("Login form auto-fill ho raha hai...")
        await self.page.fill("#loginUsername", username)
        await self.page.fill("#loginPassword", password)
        self.log("Username aur password auto-fill ho gaye.")

    async def wait_for_manual_captcha(self):
        self.captcha_event.clear()
        self.status("CAPTCHA manually fill karo...")
        self.log("CAPTCHA browser mein manually fill karo, phir GUI mein CAPTCHA FILLED click karo.")
        if self.captcha_callback:
            self.captcha_callback(True)

        while not self.captcha_event.is_set():
            if self.stop_requested:
                raise RuntimeError("User ne process stop kiya.")
            await asyncio.sleep(0.25)

        if self.stop_requested:
            raise RuntimeError("User ne process stop kiya.")
        if self.captcha_callback:
            self.captcha_callback(False)
        self.log("CAPTCHA filled signal mil gaya.")

    def signal_captcha_filled(self):
        self.captcha_event.set()

    async def submit_login(self):
        self.status("Login submit ho raha hai...")
        captcha_value = await self.page.input_value("#captchaInput")
        if not captcha_value.strip():
            raise ValueError("Browser mein CAPTCHA field empty hai.")
        await self.page.click("#signInBtn")
        await self.page.wait_for_selector("#loginSuccess:not(.hidden)")
        self.log("Login complete.")
        self.status("Login complete - ab train details auto-fill hongi...")

    async def run_login_demo(self, username: str, password: str):
        try:
            self.stop_requested = False
            await self.launch()
            await self.open_login_demo()
            await self.fill_login_form(username, password)
            await self.wait_for_manual_captcha()
            await self.submit_login()
            await self.keep_open_for_review()
        except Exception as exc:
            self.log(f"ERROR: {exc}")
            self.status(f"Error: {exc}")
        finally:
            await self.close()
            self.log("Browser band ho gaya.")

    async def run_full_flow(self, username: str, password: str, booking: Dict):
        """Run one continuous browser flow: login, train selection, then passenger autofill."""
        try:
            self.stop_requested = False
            await self.launch()

            # Step 1: login
            await self.open_login_demo()
            await self.fill_login_form(username, password)
            await self.wait_for_manual_captcha()
            await self.submit_login()

            if self.stop_requested:
                raise RuntimeError("User ne process stop kiya.")

            # Step 2: after login, fill train details in the same browser session
            self.log("Login successful. Ab train details fill hongi.")
            await self.open_booking_demo()
            await self.fill_search_form(booking)
            await self.select_train_and_book(booking)

            if self.stop_requested:
                raise RuntimeError("User ne process stop kiya.")

            # Step 3: passenger page opens and details are filled automatically
            await self.fill_passenger_form(booking)
            await self.keep_open_for_review()
        except Exception as exc:
            self.log(f"ERROR: {exc}")
            self.status(f"Error: {exc}")
        finally:
            await self.close()
            self.log("Browser band ho gaya.")

    # ---------------- BOOKING FLOW ----------------
    async def open_booking_demo(self):
        await self.open_local_page("index.html", "#searchForm")
        self.log("Separate booking form page open ho gayi.")

    async def fill_search_form(self, booking: Dict):
        self.status("Journey form auto-fill ho raha hai...")
        await self.page.fill("#originInput", booking["from_station"])
        await self.page.fill("#destinationInput", booking["to_station"])
        await self.page.fill("#journeyDate", booking["journey_date"])
        await self.page.select_option("#journeyClass", booking["journey_class"])
        await self.page.select_option("#journeyQuota", booking["journey_quota"])
        await self.page.fill("#trainNumber", booking["train_number"])
        await self.page.fill("#passengerCount", str(len(booking["passengers"])))

        self.log(
            f"Search form filled: {booking['from_station']} → {booking['to_station']} | "
            f"{booking['journey_date']} | {booking['journey_class']} | {booking['journey_quota']}"
        )
        await self.page.click("#searchTrainsBtn")
        await self.page.wait_for_selector("#trainResults:not(.hidden)")
        self.log("Train result list open ho gayi.")

    async def select_train_and_book(self, booking: Dict):
        train_number = booking["train_number"]
        journey_class = booking["journey_class"]
        self.status(f"Train {train_number} select ho rahi hai...")

        card_selector = f'.train-card[data-train-number="{train_number}"]'
        card = self.page.locator(card_selector)
        if await card.count() == 0:
            raise ValueError(f"Train number {train_number} demo result list mein nahi mili.")

        await card.scroll_into_view_if_needed()
        class_button = card.locator(f'.class-option[data-class-code="{journey_class}"]')
        if await class_button.count() == 0:
            raise ValueError(f"Train {train_number} mein class {journey_class} available nahi hai.")
        await class_button.click()
        await card.locator(".book-now").click()

        await self.page.wait_for_selector("#passengerSection:not(.hidden)")
        self.log(f"Selected train {train_number} and class {journey_class}.")
        self.log("Passenger form par move ho gaya.")

    async def fill_passenger_form(self, booking: Dict):
        self.status("Passenger details auto-fill ho rahi hain...")
        await self.page.fill("#contactMobile", booking.get("mobile", ""))
        await self.page.fill("#contactEmail", booking.get("email", ""))

        passengers: List[Dict] = booking["passengers"]
        for index, passenger in enumerate(passengers, start=1):
            await self.page.fill(f"#p_name_{index}", passenger["name"])
            await self.page.fill(f"#p_age_{index}", str(passenger["age"]))
            await self.page.select_option(f"#p_gender_{index}", passenger["gender"])
            await self.page.select_option(f"#p_berth_{index}", passenger["berth"])
            self.log(
                f"Passenger {index} filled: {passenger['name']} | {passenger['age']} | "
                f"{passenger['gender']} | {passenger['berth']}"
            )

        await self.page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
        self.status("Done - passenger form review ke liye ready hai.")
        self.log("Passenger form auto-filled. Final submit/payment nahi kiya gaya.")

    async def run_booking_demo(self, booking: Dict):
        try:
            self.stop_requested = False
            await self.launch()
            await self.open_booking_demo()
            await self.fill_search_form(booking)
            await self.select_train_and_book(booking)
            await self.fill_passenger_form(booking)
            await self.keep_open_for_review()
        except Exception as exc:
            self.log(f"ERROR: {exc}")
            self.status(f"Error: {exc}")
        finally:
            await self.close()
            self.log("Browser band ho gaya.")

    # ---------------- SHARED ----------------
    async def keep_open_for_review(self):
        self.log("Browser review ke liye open rahega. GUI se STOP click karke close karein.")
        while not self.stop_requested:
            await asyncio.sleep(0.5)

    def request_stop(self):
        self.stop_requested = True
        self.captcha_event.set()

    async def close(self):
        if self.browser:
            await self.browser.close()
            self.browser = None
        if self.playwright:
            await self.playwright.stop()
            self.playwright = None
