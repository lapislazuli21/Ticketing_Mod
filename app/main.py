import os
from typing import Dict, Any, List, Optional
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

# Import driver classes and compile engine
from app.drivers import MockPrinterDriver, SerialPrinterDriver, Win32PrinterDriver, BLEPrinterDriver, PrinterDriver, mock_print_queue
from app.engine import TicketCompiler

app = FastAPI(title="TicketingMod Local Print Server", version="1.0.0")

# Global variables for state
compiler = TicketCompiler(line_width=32)
active_driver: Optional[PrinterDriver] = None
driver_config: Dict[str, Any] = {
    "driver": "mock",
    "port": "COM3",
    "baudrate": 9600,
    "printer_name": "POS58 Printer",
    "filepath": "debug_receipts.txt",
    "mac_address": ""
}

# --- Pydantic Data Schemas ---

class PrintBlock(BaseModel):
    type: str = Field(..., description="Block type: header, text, divider, key_value, checklist, qr_code")
    text: Optional[str] = None
    align: Optional[str] = "left"
    bold: Optional[bool] = False
    size: Optional[str] = "normal"
    style: Optional[str] = "-"
    key: Optional[str] = None
    value: Optional[str] = None
    items: Optional[List[Dict[str, Any]]] = None  # For checklist: [{"text": str, "checked": bool}]
    content: Optional[str] = None  # For QR Code

class PrintRequestRaw(BaseModel):
    blocks: List[PrintBlock]

class TaskChecklistItem(BaseModel):
    text: str
    checked: bool = False

class PrintRequestShorthand(BaseModel):
    title: str
    priority: Optional[str] = "NORMAL"  # LOW, NORMAL, HIGH, URGENT
    assignee: Optional[str] = ""
    description: Optional[str] = ""
    checklist: Optional[List[TaskChecklistItem]] = None
    qr_code: Optional[str] = None

class ConfigUpdateRequest(BaseModel):
    driver: str  # 'mock', 'serial', 'win32', or 'ble'
    port: Optional[str] = "COM3"
    baudrate: Optional[int] = 9600
    printer_name: Optional[str] = "POS-58"
    filepath: Optional[str] = "debug_receipts.txt"
    mac_address: Optional[str] = ""

# --- Helper Methods ---

def init_driver(config: Dict[str, Any]) -> bool:
    """Instantiate and connect the chosen driver."""
    global active_driver
    
    # Clean up previous connection if any
    if active_driver:
        try:
            active_driver.disconnect()
        except Exception:
            pass
            
    driver_type = config.get("driver", "mock").lower()
    
    if driver_type == "mock":
        active_driver = MockPrinterDriver()
    elif driver_type == "serial":
        active_driver = SerialPrinterDriver()
    elif driver_type == "win32":
        active_driver = Win32PrinterDriver()
    elif driver_type == "ble":
        active_driver = BLEPrinterDriver()
    else:
        raise ValueError(f"Unknown printer driver: {driver_type}")
        
    return active_driver.connect(config)

def compile_shorthand_task(task: PrintRequestShorthand) -> List[Dict[str, Any]]:
    """Converts a high-level task object into structured layout blocks."""
    blocks = []
    
    # 1. Top double-line divider
    blocks.append({"type": "divider", "style": "*"})
    
    # 2. Priority indicator & Title
    priority_label = f"[{task.priority.upper()} PRIORITY]"
    blocks.append({"type": "text", "text": priority_label, "align": "center", "bold": True})
    blocks.append({"type": "header", "text": task.title})
    blocks.append({"type": "divider", "style": "-"})
    
    # 3. Assignee and Timestamp
    import datetime
    now_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    blocks.append({"type": "key_value", "key": "Date:", "value": now_str})
    if task.assignee:
        blocks.append({"type": "key_value", "key": "Assignee:", "value": task.assignee})
        
    if task.description:
        blocks.append({"type": "divider", "style": "."})
        blocks.append({"type": "text", "text": "DESCRIPTION:", "bold": True})
        # Simple multi-line text split or wrap representation
        blocks.append({"type": "text", "text": task.description, "align": "left"})
        
    # 4. Checklist section
    if task.checklist and len(task.checklist) > 0:
        blocks.append({"type": "divider", "style": "."})
        blocks.append({"type": "text", "text": "TASKS:", "bold": True})
        checklist_items = [{"text": item.text, "checked": item.checked} for item in task.checklist]
        blocks.append({"type": "checklist", "items": checklist_items})
        
    # 5. QR Code block
    if task.qr_code:
        blocks.append({"type": "divider", "style": "-"})
        blocks.append({"type": "text", "text": "Scan to view online:", "align": "center"})
        blocks.append({"type": "qr_code", "content": task.qr_code})
        
    # 6. Footer
    blocks.append({"type": "divider", "style": "*"})
    
    return blocks

# --- Startup Lifespan ---

@app.on_event("startup")
def startup_event():
    print(f"Initializing default driver: {driver_config['driver']}")
    success = init_driver(driver_config)
    print(f"Driver initialization: {'SUCCESS' if success else 'FAILED'}")

# --- REST Endpoints ---

@app.get("/")
def read_root():
    """Redirect root access directly to our beautiful interactive Web UI."""
    return RedirectResponse(url="/static/index.html")

@app.get("/api/status")
def get_status():
    """Retrieve print server, printer connection, and diagnostics."""
    if not active_driver:
        raise HTTPException(status_code=503, detail="Printer driver is not loaded.")
        
    return {
        "status": "online",
        "active_driver": driver_config["driver"],
        "printer_connected": active_driver.is_connected(),
        "driver_info": active_driver.get_status()
    }

@app.get("/api/config")
def get_config():
    """Get active driver configurations."""
    return driver_config

@app.post("/api/config")
def update_config(req: ConfigUpdateRequest):
    """Change the printer driver and its operational parameters dynamically."""
    global driver_config
    
    new_config = req.dict(exclude_unset=True)
    # Merge with existing configurations
    merged = {**driver_config, **new_config}
    
    try:
        success = init_driver(merged)
        if success:
            driver_config = merged
            return {
                "message": "Configuration updated successfully",
                "printer_connected": active_driver.is_connected(),
                "config": driver_config
            }
        else:
            # Re-initialize previous stable driver
            init_driver(driver_config)
            raise HTTPException(status_code=400, detail="Failed to connect to printer with new settings. Reverted.")
    except Exception as e:
        init_driver(driver_config)
        raise HTTPException(status_code=500, detail=f"Configuration update error: {str(e)}")

@app.post("/api/print")
def print_raw(req: PrintRequestRaw):
    """Print using standard explicit layout blocks."""
    if not active_driver or not active_driver.is_connected():
        raise HTTPException(status_code=503, detail="Printer is disconnected or driver is offline.")
        
    try:
        # 1. Compile blocks into ESC/POS or Raster binary stream
        raw_blocks = [b.dict() for b in req.blocks]
        if isinstance(active_driver, Win32PrinterDriver):
            from app.engine.raster_compiler import RasterCompiler
            raster_comp = RasterCompiler()
            img = raster_comp.compile_to_image(raw_blocks)
            success = active_driver.print_image(img)
            
        elif isinstance(active_driver, BLEPrinterDriver):
            from app.engine.raster_compiler import RasterCompiler
            raster_comp = RasterCompiler()
            compiled_bytes = raster_comp.compile(raw_blocks)
            success = active_driver.write(compiled_bytes)
            
        else:
            compiled_bytes = compiler.compile(raw_blocks)
            success = active_driver.write(compiled_bytes)
        
        if success:
            return {"success": True, "message": "Ticket sent to printer successfully."}
        else:
            raise HTTPException(status_code=500, detail="Failed to write bytes to print channel.")
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Printing failed: {str(e)}")

@app.post("/api/print/task")
def print_task(req: PrintRequestShorthand):
    """Print high-level shorthand task structures. Highly convenient for simple integrations."""
    if not active_driver or not active_driver.is_connected():
        raise HTTPException(status_code=503, detail="Printer is disconnected or driver is offline.")
        
    try:
        # 1. Map task properties into standard layout blocks
        blocks = compile_shorthand_task(req)
        
        # 2. Compile blocks into binary stream (ESC/POS or Raster based on driver)
        if isinstance(active_driver, Win32PrinterDriver):
            from app.engine.raster_compiler import RasterCompiler
            raster_comp = RasterCompiler()
            img = raster_comp.compile_to_image(blocks)
            success = active_driver.print_image(img)
            
        elif isinstance(active_driver, BLEPrinterDriver):
            from app.engine.raster_compiler import RasterCompiler
            raster_comp = RasterCompiler()
            compiled_bytes = raster_comp.compile(blocks)
            success = active_driver.write(compiled_bytes)
            
        else:
            # SerialPrinterDriver or MockPrinterDriver
            compiled_bytes = compiler.compile(blocks)
            success = active_driver.write(compiled_bytes)
        
        # Always generate the ASCII ESC/POS stream for the UI receipt preview
        # so the frontend "Physical Feedback" emulator always works.
        from app.drivers import mock_print_queue
        from app.engine.compiler import TicketCompiler
        ascii_bytes = compiler.compile(blocks)
        
        # We need a clean string for the UI
        try:
            # Very hacky way to strip ESC/POS binary codes and just get the text
            clean_text = ascii_bytes.decode('ascii', errors='ignore')
            # remove binary noise
            clean_text = ''.join([c for c in clean_text if ord(c) == 10 or (ord(c) >= 32 and ord(c) <= 126)])
            mock_print_queue.append(clean_text)
            if len(mock_print_queue) > 10:
                mock_print_queue.pop(0)
        except:
            pass
            
        if success:
            return {
                "success": True, 
                "message": "Task ticket printed successfully.", 
                "compiled_blocks": blocks
            }
        else:
            raise HTTPException(status_code=500, detail="Failed to write task bytes to print channel.")
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Task printing failed: {str(e)}")

@app.get("/api/mock/queue")
def get_mock_queue():
    """Retrieve the in-memory ASCII print history. Used to power the lo-fi receipt preview in UI."""
    return {"queue": mock_print_queue}

@app.post("/api/mock/clear")
def clear_mock_queue():
    """Clear the mock receipt cache."""
    mock_print_queue.clear()
    return {"success": True, "message": "Mock queue cleared."}

# Create static directory if it doesn't exist yet
os.makedirs("app/static", exist_ok=True)

# Mount our custom Lo-Fi UI frontend files
app.mount("/static", StaticFiles(directory="app/static"), name="static")
