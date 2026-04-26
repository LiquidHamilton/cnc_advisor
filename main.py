import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def main():
    try:
        import tkinter
    except ImportError:
        print("ERROR: tkinter not found.\n"
              "Linux: sudo apt-get install python3-tk\n"
              "macOS/Windows: bundled with Python.")
        sys.exit(1)

    from database import initialize_db
    initialize_db()

    from app import CNCAdvisorApp
    CNCAdvisorApp().mainloop()

if __name__ == "__main__":
    main()
