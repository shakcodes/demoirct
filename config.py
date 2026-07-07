# config.py
# Educational: Generic automation configuration
# NOTE: These are placeholder selectors for learning purposes only

class Config:
    # Browser Settings
    HEADLESS = False           # False = visible browser (learning ke liye)
    SLOW_MO = 50               # 50ms slow motion
    VIEWPORT = {"width": 1366, "height": 768}
    
    # Human Typing Settings
    TYPING_MIN_DELAY = 0.05    # 50ms min between keys
    TYPING_MAX_DELAY = 0.35    # 350ms max between keys
    TYPING_ACCURACY = 0.95     # 95% accuracy (occasional typo & backspace)
    
    # Timing
    PAGE_LOAD_TIMEOUT = 30000  # 30 seconds
    IMPLICIT_WAIT = 5000       # 5 seconds
    
    # Generic Selectors (Educational placeholders)
    # Real sites mein inspect element karke actual selectors nikaalne hain
    SELECTORS = {
        "username_field": "input[name='username']",
        "password_field": "input[name='password']",
        "login_button": "button[type='submit']",
        "from_station": "input[placeholder='From']",
        "to_station": "input[placeholder='To']",
        "date_field": "input[type='date']",
        "search_button": "button#searchBtn",
        "train_select": "input.trainRadio",
        "book_button": "button.bookTicket",
        "passenger_name": "input.paxName",
        "passenger_age": "input.paxAge",
        "submit_booking": "button#submitBooking",
        "pnr_display": ".pnrNumber",
        "upi_qr": "img.qrCode"
    }