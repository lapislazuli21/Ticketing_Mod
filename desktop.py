import threading
import time
import uvicorn
import webview
import sys
import os

# Ensure the app module can be found
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

def start_server():
    """Run the FastAPI backend on port 8000 in a background thread."""
    # We run without auto-reload because it's a desktop app now
    uvicorn.run("app.main:app", host="127.0.0.1", port=8000, log_level="error")

if __name__ == "__main__":
    print("[TicketingMod] Starting background print server...")
    
    # Start FastAPI server in a daemon thread so it dies when the window is closed
    server_thread = threading.Thread(target=start_server, daemon=True)
    server_thread.start()
    
    # Give the server a moment to bind to the port
    time.sleep(1.5)
    
    print("[TicketingMod] Launching Desktop GUI...")
    
    # Create the native desktop window pointing to our local server
    # We use a chromeless window or standard window with dark theme to match the aesthetic
    window = webview.create_window(
        title='TicketingMod - Print Console',
        url='http://127.0.0.1:8000',
        width=1350,
        height=900,
        min_size=(1000, 700),
        background_color='#0B0E17', # Matches our sci-fi dark theme background
    )
    
    # Start the native event loop
    webview.start(
        debug=False,
        private_mode=False
    )
    
    print("[TicketingMod] Shutting down...")
