import random
import asyncio

class HumanTyper:
    """
    Human-like typing simulation
    Average speed: ~40-50 WPM with natural variations
    """
    def __init__(self, min_delay=0.08, max_delay=0.28, accuracy=0.97):
        self.min_delay = min_delay
        self.max_delay = max_delay
        self.accuracy = accuracy
        
    async def type(self, page, selector: str, text: str):
        """Types text into field like a real human"""
        # Focus the field
        await page.click(selector)
        await asyncio.sleep(random.uniform(0.15, 0.35))
        
        # Select all + delete (human style clearing)
        await page.keyboard.press("Control+a")
        await asyncio.sleep(random.uniform(0.05, 0.12))
        await page.keyboard.press("Delete")
        await asyncio.sleep(random.uniform(0.1, 0.25))
        
        for i, char in enumerate(text):
            # Occasional typo (3% chance for letters)
            if char.isalpha() and random.random() > self.accuracy:
                wrong_char = random.choice('abcdefghijklmnopqrstuvwxyz')
                await page.keyboard.type(wrong_char)
                await self._random_delay()
                # Realize mistake and backspace
                await page.keyboard.press("Backspace")
                await self._random_delay()
            
            # Type actual character
            await page.keyboard.type(char)
            await self._random_delay()
            
            # Occasional thinking pause (4% chance)
            if random.random() < 0.04:
                await asyncio.sleep(random.uniform(0.5, 1.2))
                
            # Slightly longer pause after space (word gap)
            if char == " ":
                await asyncio.sleep(random.uniform(0.05, 0.15))
                
    async def click_human(self, page, selector: str):
        """Click with human-like hesitation"""
        await asyncio.sleep(random.uniform(0.3, 0.8))
        await page.click(selector)
        await asyncio.sleep(random.uniform(0.1, 0.3))
        
    def _random_delay(self):
        """Random delay between keystrokes"""
        return asyncio.sleep(random.uniform(self.min_delay, self.max_delay))