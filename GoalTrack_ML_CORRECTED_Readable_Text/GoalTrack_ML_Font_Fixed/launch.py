"""Start the GoalTrack research interface on port 8011 and open a local browser."""
from threading import Timer
import webbrowser
import uvicorn

PORT = 8011

def open_browser():
    webbrowser.open(f"http://127.0.0.1:{PORT}/")

if __name__ == '__main__':
    print(f"GoalTrack ML (FONT FIX) at http://127.0.0.1:{PORT}/")
    print("Do not close this terminal while using the application.")
    Timer(2.0, open_browser).start()
    uvicorn.run("server:app", host="127.0.0.1", port=PORT, log_level="warning")
