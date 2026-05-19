# 🌌 TicketingMod: Modular Bluetooth Printer Server & Desktop App

A lightweight, fully modular **native Windows Desktop application** and **background print microservice** designed for **58mm ESC/POS thermal printers** and **Proprietary Mini Graphic Printers** (such as the **Seznik MiniX_E1F3 / WalkPrint / LuckJingle**).

By running this application on your Windows machine, you get a beautiful standalone desktop interface to manually compose tickets, AND it exposes a background API so you can print task tickets, kitchen orders, or memo slips from **any other project** (built in React, Node, Python, PHP, or Go) simply by making standard HTTP `POST` requests to `http://localhost:8000/api/print`.

---

## ✨ Features

- 🔌 **Dynamic Hardware Adaptability**:
  - **Windows Spooler Driver (`pywin32`)**: Leverages native Windows print queues to bypass hardware limitations and flawlessly print high-fidelity raster graphics to cheap mini printers over USB.
  - **Serial/Bluetooth COM Driver (`pyserial`)**: Communicates directly over virtual COM ports.
  - **BLE Driver (`bleak`)**: Connects directly to Bluetooth Low Energy hardware.
  - **Mock Emulation Driver**: Emulates thermal hardware by parsing bytes and printing gorgeous ASCII receipt grids to a local text file and reactive UI preview.
- ⚙️ **Dual-Engine Compiler**: 
  - **ESC/POS Engine**: Compiles standard JSON blocks to lightning-fast ASCII ESC/POS text.
  - **Raster Graphics Engine**: Mathematically draws your ticket as a pixel-perfect 1-bit monochrome image (via `Pillow`) to bypass the limitations of "dumb" graphical printers (like Seznik/LuckJingle). Features smart text-wrapping to prevent words from falling off the 58mm canvas!
- 🎨 **Standalone Native Desktop UI**:
  - Powered by **PyWebView** for a chromeless, native desktop window running our glassmorphic HTML/CSS design.
  - Interactive manual ticket composer with dynamic checklist item management.
  - **Virtual Printer Mouth**: Receipts visually emerge from a CSS-drawn feed slot with realistic animations when printed.
  - **Synthesized Acoustics**: Motor whirrs and paper-ripping sounds generated mathematically by the Web Audio API.

---

## 🚀 Getting Started on Windows

1. **Pair your Printer**:
   - Turn on your thermal printer (e.g., Seznik MiniX).
   - Open Windows **Settings > Bluetooth & devices > Printers & scanners** and add/pair the printer.
2. **Launch the Desktop Application**:
   - Double-click the [`run.bat`](file:///d:/Projects/Personal/Ticketing_Mod/run.bat) file in this workspace root.
   - This automatically initializes a Python virtual environment, installs dependencies, starts the FastAPI server in the background, and opens the **Native Desktop Window**.
3. **Configure Hardware**:
   - In the app, under the **Connection & Hardware** card, choose your active driver:
     - **Windows Spooler (Win32)**: Type the name of the Windows printer queue exactly as it appears in Windows (e.g., `POS58 Printer`) and apply. This is the **most stable** method for generic and mini printers.
     - **Mock Mode**: Output prints to a virtual queue for testing.

---

## 🔌 API Integration Snippets (Add to Any Project!)

You can plug printing capabilities into any external tool (restaurant ordering system, todo tracker, Jira/Linear task sync tool) by triggering HTTP requests.

### 1. JavaScript (React / Node / Vanilla JS)
```javascript
const printTask = async () => {
    const payload = {
        title: "KITCHEN ORDER #112",
        priority: "HIGH",
        assignee: "Chef Sarah",
        description: "1x Double Truffle Burger\n- No onions\n- Well done fries",
        checklist: [
            { text: "Flame grill patties", checked: false },
            { text: "Season waffle fries", checked: false },
            { text: "Toast brioche bun", checked: false }
        ],
        qr_code: "https://my-kitchen-pos.local/order/112"
    };

    try {
        const response = await fetch("http://localhost:8000/api/print/task", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(payload)
        });
        const result = await response.json();
        console.log("Ticket dispatched:", result);
    } catch (error) {
        console.error("Print spool failed:", error);
    }
};
```

### 2. Python (Django / Flask / Scripting)
```python
import requests

payload = {
    "title": "SERVER CRASH ALARM",
    "priority": "URGENT",
    "assignee": "DevOps OnCall",
    "description": "Database replica-B has disconnected unexpectedly.\nLatency spiked > 5000ms.",
    "checklist": [
        {"text": "Ping replica host", "checked": False},
        {"text": "Check AWS VPC route", "checked": False},
        {"text": "Restart replica service", "checked": False}
    ],
    "qr_code": "https://monitor.company.com/alerts/9012"
}

try:
    response = requests.post("http://localhost:8000/api/print/task", json=payload)
    if response.status_code == 200:
        print("Urgent alert ticket printed successfully!")
except Exception as e:
    print(f"Failed to alert printer: {e}")
```

### 3. Bash Shell / cURL (Webhooks / Automations)
```bash
curl -X POST http://localhost:8000/api/print/task \
  -H "Content-Type: application/json" \
  -d '{
    "title": "DEPLOYMENT SUCCESSFUL",
    "priority": "LOW",
    "assignee": "CI Pipeline",
    "description": "Release v2.4.1 deployed to production cluster successfully.",
    "qr_code": "https://github.com/company/repo/releases/tag/v2.4.1"
  }'
```

---

## 🛠️ Folder Hierarchy

```
Ticketing_Mod/
├── app/
│   ├── drivers/             # Modular Hardware Adapters
│   │   ├── __init__.py      
│   │   ├── base.py          
│   │   ├── mock.py          # Emulated thermal ASCII receipt log engine
│   │   ├── ble.py           # Bluetooth Low Energy driver
│   │   ├── serial.py        # pySerial COM port communicator
│   │   └── win32.py         # Native Windows print queue raw spooler (GDI integration)
│   ├── engine/              # Dynamic Layout Translators
│   │   ├── __init__.py      
│   │   ├── compiler.py      # Core block to ESC/POS ASCII translator
│   │   └── raster_compiler.py # High-res Pixel Graphic engine for LuckJingle/Seznik
│   ├── static/              # Beautiful Lo-Fi CRT Web App UI
│   │   ├── app.js           
│   │   ├── index.html       
│   │   └── styles.css       
│   └── main.py              # FastAPI Webserver API Controller
├── desktop.py               # PyWebView Native Desktop App Entry Point
├── requirements.txt         # Core dependencies index (Pillow, bleak, pywebview, etc)
└── run.bat                  # Double-click Windows activator script
```

---

---

## 🎨 Block Schema Reference (Advanced Printing)

If you require precise formatting controls (instead of standard task formats), call `POST /api/print` with a custom `blocks` list:

```json
{
  "blocks": [
    { "type": "divider", "style": "*" },
    { "type": "header", "text": "CUSTOM RECEIPT" },
    { "type": "divider", "style": "-" },
    { "type": "text", "text": "Aligned Right Text", "align": "right", "bold": true },
    { "type": "key_value", "key": "Double espresso", "value": "$4.50" },
    { "type": "checklist", "items": [{"text": "Serve hot", "checked": true}] },
    { "type": "qr_code", "content": "https://google.com" },
    { "type": "divider", "style": "*" }
  ]
}
```

Enjoy writing physical task ticket receipts from your digital pipelines! 🖨️
