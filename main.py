import tkinter as tk
from gui import IRCTCApp

def main():
    root = tk.Tk()
    app = IRCTCApp(root)
    root.mainloop()

if __name__ == "__main__":
    main()