# captcha_handler.py
# Educational: Shows how to detect CAPTCHA presence
# NOTE: Solving CAPTCHA programmatically without permission is against ToS

from playwright.async_api import Page
import asyncio

class CaptchaHandler:
    """
    Educational: Detects common CAPTCHA types
    Solving requires human intervention or authorized APIs
    """
    
    CAPTCHA_INDICATORS = [
        "captcha",
        "recaptcha",
        "g-recaptcha",
        "data-sitekey",
        ".captcha",
        "#captcha",
        "img[alt*='captcha' i]",
        "iframe[src*='recaptcha']"
    ]
    
    @staticmethod
    async def detect_captcha(page: Page) -> dict:
        """Detect if page has CAPTCHA"""
        result = {
            "has_captcha": False,
            "type": None,
            "selector": None
        }
        
        for indicator in CaptchaHandler.CAPTCHA_INDICATORS:
            try:
                element = await page.query_selector(indicator)
                if element:
                    result["has_captcha"] = True
                    result["selector"] = indicator
                    if "recaptcha" in indicator.lower():
                        result["type"] = "reCAPTCHA"
                    else:
                        result["type"] = "Generic CAPTCHA"
                    break
            except:
                continue
                
        return result
    
    @staticmethod
    async def alert_user_for_manual_solve(page: Page, timeout: int = 120):
        """
        Educational: Pauses automation and alerts user to solve CAPTCHA manually
        """
        print("⚠️  CAPTCHA detected! Please solve it manually in the browser...")
        print(f"    Waiting {timeout} seconds for manual intervention...")
        
        # Wait for user to solve
        await asyncio.sleep(timeout)
        
        return True