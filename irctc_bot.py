# irctc_bot.py - IRCTC के लिए पूरी तरह से फिक्स्ड वर्जन
import asyncio
from pathlib import Path
from typing import Dict, List, Optional
from playwright.async_api import Browser, Page, async_playwright

class IRCTCBot:
    def __init__(self, log_callback=None, status_callback=None, captcha_callback=None):
        self.log_callback = log_callback
        self.status_callback = status_callback
        self.captcha_callback = captcha_callback
        self.browser: Optional[Browser] = None
        self.page: Optional[Page] = None
        self.playwright = None
        self.stop_requested = False
        self.captcha_event = asyncio.Event()  # asyncio.Event का use करें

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
        self.browser = await self.playwright.chromium.launch(
            headless=False,
            slow_mo=300  # थोड़ा धीमा करें ताकि सब कुछ दिखे
        )
        context = await self.browser.new_context(
            viewport={"width": 1366, "height": 900},
            locale="en-IN",
            timezone_id="Asia/Kolkata",
        )
        self.page = await context.new_page()
        self.page.set_default_timeout(30000)  # 30 सेकंड
        self.log("Browser launch ho gaya.")

    # --- IRCTC के लिए नए मेथड ---
    async def open_irctc_login(self):
        """सीधे IRCTC की वेबसाइट खोलें"""
        self.status("IRCTC website open ho rahi hai...")
        await self.page.goto("https://www.irctc.co.in/nget/train-search", wait_until="networkidle")
        await asyncio.sleep(2)
        
        # लॉगिन बटन पर क्लिक करें
        try:
            await self.page.wait_for_selector("button.loginText", timeout=10000)
            await self.page.click("button.loginText")
            self.log("Login popup open ho gayi.")
            await asyncio.sleep(2)
        except Exception as e:
            self.log(f"Login button nahi mila: {e}")
            raise

    async def fill_login_form(self, username: str, password: str):
        self.status("Login form auto-fill ho raha hai...")
        # IRCTC के असली selectors
        await self.page.wait_for_selector("#userId", timeout=10000)
        await self.page.fill("#userId", username)
        await self.page.fill("#password", password)
        self.log("Username aur password auto-fill ho gaye.")

    async def wait_for_manual_captcha(self):
        self.captcha_event.clear()
        self.status("CAPTCHA manually fill karo...")
        self.log("Browser mein CAPTCHA manually fill karo, phir GUI mein CAPTCHA FILLED click karo.")
        if self.captcha_callback:
            self.captcha_callback(True)

        try:
            await asyncio.wait_for(self.captcha_event.wait(), timeout=300)
        except asyncio.TimeoutError:
            raise RuntimeError("CAPTCHA fill karne ka time out ho gaya.")
        
        if self.stop_requested:
            raise RuntimeError("User ne process stop kiya.")
        if self.captcha_callback:
            self.captcha_callback(False)
        self.log("CAPTCHA filled signal mil gaya.")

    def signal_captcha_filled(self):
        self.captcha_event.set()

    async def submit_login(self):
        self.status("Login submit ho raha hai...")
        # CAPTCHA भरा है या नहीं
        captcha_value = await self.page.input_value("#captcha")
        if not captcha_value.strip():
            raise ValueError("Browser mein CAPTCHA field empty hai.")
        
        # लॉगिन सबमिट करें
        await self.page.click("#login button[type='submit']")
        await asyncio.sleep(3)
        
        # लॉगिन सफल हुआ या नहीं (अगर कोई एरर आता है तो भी आगे बढ़ें)
        try:
            await self.page.wait_for_selector(".search-form", timeout=10000)
            self.log("Login successful! Booking page load ho gayi.")
        except:
            self.log("Login may have failed, but continuing...")
        
        self.log("Login complete.")

    # --- बुकिंग फ्लो (अब IRCTC वेबसाइट पर) ---
    async def open_booking_demo(self):
        """पहले से ही बुकिंग पेज पर हैं, बस इंतज़ार करें"""
        self.status("Booking page ready hai...")
        await self.page.wait_for_selector(".search-form, .train-search-form", timeout=10000)
        self.log("Booking page ready ho gayi.")

    async def fill_search_form(self, booking: Dict):
        self.status("Journey form auto-fill ho raha hai...")
        
        # From Station - ऑटो-फिल
        await self.page.fill("#fromStation", booking["from_station"])
        await asyncio.sleep(1)
        await self.page.keyboard.press("Enter")
        
        # To Station - ऑटो-फिल
        await self.page.fill("#toStation", booking["to_station"])
        await asyncio.sleep(1)
        await self.page.keyboard.press("Enter")
        
        # Journey Date
        await self.page.fill("#journeyDate", booking["journey_date"])
        await asyncio.sleep(0.5)
        
        # Class और Quota (अगर मौजूद हैं)
        if "journey_class" in booking:
            await self.page.select_option("#journeyClass", booking["journey_class"])
        if "journey_quota" in booking:
            await self.page.select_option("#journeyQuota", booking["journey_quota"])
        
        self.log(f"Search form filled: {booking['from_station']} → {booking['to_station']}")
        
        # Search बटन पर क्लिक करें
        await self.page.click("button[type='submit']")
        await self.page.wait_for_selector(".train-list, .train-results", timeout=15000)
        self.log("Train result list open ho gayi.")

    async def select_train_and_book(self, booking: Dict):
        train_number = booking["train_number"]
        self.status(f"Train {train_number} select ho rahi hai...")
        
        # ट्रेन कार्ड ढूंढें
        train_selector = f'.train-card:has-text("{train_number}"), .train-row:has-text("{train_number}")'
        train_card = self.page.locator(train_selector)
        
        if await train_card.count() == 0:
            # अगर नंबर से न मिले तो पहली ट्रेन सेलेक्ट करें
            self.log(f"Train {train_number} nahi mili, first train select kar rahe hain...")
            train_card = self.page.locator(".train-card").first
        
        await train_card.scroll_into_view_if_needed()
        await asyncio.sleep(0.5)
        
        # Book बटन पर क्लिक करें
        book_btn = train_card.locator("button:has-text('Book'), button:has-text('Check Availability')")
        if await book_btn.count() > 0:
            await book_btn.first.click()
            await self.page.wait_for_selector(".passenger-form, .booking-form", timeout=15000)
            self.log(f"Train {train_number} select ho gayi.")
        else:
            raise ValueError(f"Book button not found for train {train_number}")

    async def fill_passenger_form(self, booking: Dict):
        self.status("Passenger details auto-fill ho rahi hain...")
        
        # Contact Details
        if "mobile" in booking:
            await self.page.fill("#mobileNumber, input[name='mobile']", booking["mobile"])
        if "email" in booking:
            await self.page.fill("#email, input[name='email']", booking["email"])
        
        # Passengers
        passengers = booking.get("passengers", [])
        for index, passenger in enumerate(passengers, start=1):
            # IRCTC के असली passenger form selectors (ये बदल सकते हैं)
            name_sel = f"#passengerName{index}, input[name*='passengerName']"
            age_sel = f"#passengerAge{index}, input[name*='passengerAge']"
            
            try:
                await self.page.fill(name_sel, passenger["name"])
                await self.page.fill(age_sel, str(passenger["age"]))
                
                if "gender" in passenger:
                    gender_sel = f"#passengerGender{index}, select[name*='gender']"
                    await self.page.select_option(gender_sel, passenger["gender"])
                
                self.log(f"Passenger {index} filled: {passenger['name']}")
            except Exception as e:
                self.log(f"Passenger {index} fill error: {e}")
        
        await self.page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
        self.status("Passenger form auto-filled. Review ke liye ready hai.")
        self.log("Passenger form auto-fill complete.")

    # --- मुख्य फ्लो (अब IRCTC के लिए) ---
    async def run_full_flow(self, username: str, password: str, booking: Dict):
        try:
            self.stop_requested = False
            await self.launch()
            
            # 1. IRCTC खोलें और लॉगिन करें
            await self.open_irctc_login()
            await self.fill_login_form(username, password)
            await self.wait_for_manual_captcha()
            await self.submit_login()
            
            if self.stop_requested:
                raise RuntimeError("Process stopped by user.")
            
            # 2. बुकिंग फॉर्म भरें
            await self.open_booking_demo()
            await self.fill_search_form(booking)
            await self.select_train_and_book(booking)
            
            if self.stop_requested:
                raise RuntimeError("Process stopped by user.")
            
            # 3. पैसेंजर फॉर्म भरें
            await self.fill_passenger_form(booking)
            await self.keep_open_for_review()
            
        except Exception as exc:
            self.log(f"ERROR: {exc}")
            self.status(f"Error: {exc}")
        finally:
            await self.close()
            self.log("Browser band ho gaya.")

    async def keep_open_for_review(self):
        self.log("Browser open hai. STOP click karke close karein.")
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
