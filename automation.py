# automation.py
import asyncio
from playwright.async_api import async_playwright, Page, Browser
from human_typer import HumanTyper
from config import Config
from typing import Optional, Dict, List
import base64
from datetime import datetime

class BookingAutomation:
    def __init__(self):
        self.browser: Optional[Browser] = None
        self.page: Optional[Page] = None
        self.typer = HumanTyper(
            Config.TYPING_MIN_DELAY,
            Config.TYPING_MAX_DELAY,
            Config.TYPING_ACCURACY
        )
        self.result_callback = None
        
    async def launch(self, result_callback=None):
        """Launch browser"""
        self.result_callback = result_callback
        self.playwright = await async_playwright().start()
        self.browser = await self.playwright.chromium.launch(
            headless=Config.HEADLESS,
            slow_mo=Config.SLOW_MO
        )
        context = await self.browser.new_context(
            viewport=Config.VIEWPORT,
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        )
        self.page = await context.new_page()
        self.page.set_default_timeout(Config.PAGE_LOAD_TIMEOUT)
        
    async def navigate(self, url: str):
        """Navigate to URL"""
        await self.page.goto(url, wait_until="networkidle")
        await asyncio.sleep(1)  # Human-like pause after load
        
    async def login(self, username: str, password: str):
        """Generic login flow"""
        selectors = Config.SELECTORS
        
        # Fill username with human typing
        await self.typer.type(self.page, selectors["username_field"], username)
        
        # Tab to password or click
        await self.page.keyboard.press("Tab")
        await asyncio.sleep(0.2)
        
        # Fill password (slower, more careful)
        await self.typer.type_slow(self.page, selectors["password_field"], password)
        
        # Wait before clicking login (human hesitation)
        await asyncio.sleep(random.uniform(0.5, 1.5))
        await self.typer.click_human_like(self.page, selectors["login_button"])
        
        # Wait for navigation
        await self.page.wait_for_load_state("networkidle")
        
    async def fill_journey_details(self, from_station: str, to_station: str, 
                                   journey_date: str):
        """Fill journey details"""
        selectors = Config.SELECTORS
        
        # From station
        await self.typer.type(self.page, selectors["from_station"], from_station)
        await asyncio.sleep(0.5)
        # Press down arrow to select from dropdown (if autocomplete)
        await self.page.keyboard.press("ArrowDown")
        await asyncio.sleep(0.2)
        await self.page.keyboard.press("Enter")
        
        # To station
        await self.typer.type(self.page, selectors["to_station"], to_station)
        await asyncio.sleep(0.5)
        await self.page.keyboard.press("ArrowDown")
        await asyncio.sleep(0.2)
        await self.page.keyboard.press("Enter")
        
        # Date selection
        await self.page.fill(selectors["date_field"], journey_date)
        await asyncio.sleep(0.3)
        
        # Click search
        await self.typer.click_human_like(self.page, selectors["search_button"])
        await self.page.wait_for_load_state("networkidle")
        
    async def select_train_and_book(self, train_index: int = 0):
        """Select train from results"""
        selectors = Config.SELECTORS
        
        # Wait for train list
        await self.page.wait_for_selector(selectors["train_select"], timeout=10000)
        
        # Get all trains
        trains = await self.page.query_selector_all(selectors["train_select"])
        if len(trains) > train_index:
            await self.typer.click_human_like(self.page, trains[train_index])
            await asyncio.sleep(0.5)
            
        # Click book
        await self.typer.click_human_like(self.page, selectors["book_button"])
        await self.page.wait_for_load_state("networkidle")
        
    async def fill_passenger_details(self, passengers: List[Dict]):
        """Fill passenger details"""
        selectors = Config.SELECTORS
        
        for i, pax in enumerate(passengers):
            # Name field (index-based for multiple passengers)
            name_selector = f"{selectors['passenger_name']}:nth-of-type({i+1})"
            age_selector = f"{selectors['passenger_age']}:nth-of-type({i+1})"
            
            await self.typer.type(self.page, name_selector, pax["name"])
            await asyncio.sleep(0.3)
            await self.typer.type(self.page, age_selector, str(pax["age"]))
            await asyncio.sleep(0.3)
            
            # Gender selection (if applicable)
            if "gender" in pax:
                gender_selector = f"input[value='{pax['gender']}']"
                await self.typer.click_human_like(self.page, gender_selector)
                await asyncio.sleep(0.2)
                
    async def submit_and_capture(self):
        """Submit booking and capture result"""
        selectors = Config.SELECTORS
        
        # Final hesitation before submit
        await asyncio.sleep(random.uniform(1.0, 2.0))
        await self.typer.click_human_like(self.page, selectors["submit_booking"])
        
        # Wait for confirmation
        await self.page.wait_for_load_state("networkidle")
        await asyncio.sleep(2)  # Let PNR generate
        
        # Capture PNR
        pnr = None
        try:
            pnr_element = await self.page.wait_for_selector(
                selectors["pnr_display"], timeout=10000
            )
            pnr = await pnr_element.inner_text()
        except:
            pnr = "PNR_NOT_FOUND"
            
        # Capture UPI QR screenshot (if present)
        qr_path = None
        try:
            qr_element = await self.page.wait_for_selector(selectors["upi_qr"], timeout=5000)
            qr_path = f"qr_{datetime.now().strftime('%H%M%S')}.png"
            await qr_element.screenshot(path=qr_path)
        except:
            pass
            
        # Full page screenshot
        screenshot_path = f"booking_{datetime.now().strftime('%H%M%S')}.png"
        await self.page.screenshot(path=screenshot_path, full_page=True)
        
        result = {
            "pnr": pnr,
            "screenshot": screenshot_path,
            "qr_code": qr_path,
            "timestamp": datetime.now().isoformat()
        }
        
        if self.result_callback:
            self.result_callback(result)
            
        return result
        
    async def close(self):
        """Close browser"""
        if self.browser:
            await asyncio.sleep(2)  # Let user see final state
            await self.browser.close()
        if hasattr(self, 'playwright'):
            await self.playwright.stop()