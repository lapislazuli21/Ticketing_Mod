import sys
from typing import Dict, Any
from app.drivers.base import PrinterDriver

# Conditional import to prevent crashes on non-Windows platforms (e.g. if run elsewhere)
try:
    import win32print
except ImportError:
    win32print = None

class Win32PrinterDriver(PrinterDriver):
    """
    Windows Spooler printer driver. 
    Uses win32print to send raw ESC/POS bytes directly to the Windows Spooler Queue.
    Ideal if you have installed a generic 'POS-58' / 'XP-58' USB/Bluetooth driver on Windows.
    """
    def __init__(self):
        self.printer_name = "POS-58"
        self._connected = False
        
    def connect(self, config: Dict[str, Any]) -> bool:
        if win32print is None:
            print("[Win32PrinterDriver] pywin32 is not installed or this is not a Windows platform.")
            self._connected = False
            return False
            
        self.printer_name = config.get("printer_name", "POS-58")
        try:
            # Test-open the printer to verify it is available
            h_printer = win32print.OpenPrinter(self.printer_name)
            win32print.ClosePrinter(h_printer)
            self._connected = True
            return True
        except Exception as e:
            print(f"[Win32PrinterDriver] Failed to open Windows printer '{self.printer_name}': {e}")
            self._connected = False
            return False

    def disconnect(self) -> None:
        self._connected = False

    def is_connected(self) -> bool:
        return self._connected

    def get_status(self) -> Dict[str, Any]:
        available_printers = []
        if win32print:
            try:
                # Enumerate local and connected printers
                printers = win32print.EnumPrinters(win32print.PRINTER_ENUM_LOCAL | win32print.PRINTER_ENUM_CONNECTIONS)
                available_printers = [p[2] for p in printers]
            except Exception:
                pass
                
        return {
            "driver": "Win32PrinterDriver",
            "connected": self._connected,
            "printer_name": self.printer_name,
            "pywin32_loaded": win32print is not None,
            "system_printer_list": available_printers
        }

    def write(self, data: bytes) -> bool:
        if not self.is_connected():
            raise ConnectionError(f"Windows printer spooler '{self.printer_name}' is not opened.")
        if win32print is None:
            return False
            
        try:
            h_printer = win32print.OpenPrinter(self.printer_name)
            try:
                # Start a print job. The third parameter is (JobName, OutputFile, DataType).
                # DataType must be "RAW" to let us write ESC/POS bytes directly instead of GDI drawing.
                job_id = win32print.StartDocPrinter(h_printer, 1, ("TicketingMod Job", None, "RAW"))
                try:
                    win32print.StartPagePrinter(h_printer)
                    win32print.WritePrinter(h_printer, data)
                    win32print.EndPagePrinter(h_printer)
                finally:
                    win32print.EndDocPrinter(h_printer)
                return True
            finally:
                win32print.ClosePrinter(h_printer)
        except Exception as e:
            print(f"[Win32PrinterDriver] Windows Spooler writing failed: {e}")
            return False

    def print_image(self, img) -> bool:
        """Prints a PIL Image directly to the Windows Spooler using GDI."""
        if not self.is_connected():
            raise ConnectionError(f"Windows printer spooler '{self.printer_name}' is not opened.")
            
        try:
            import win32ui
            from PIL import ImageWin
            
            # Create a device context for the printer
            hDC = win32ui.CreateDC()
            hDC.CreatePrinterDC(self.printer_name)
            
            hDC.StartDoc("TicketingMod Image Job")
            hDC.StartPage()
            
            # Convert to Dib and draw it
            dib = ImageWin.Dib(img)
            # The coordinates are (left, top, right, bottom)
            # Standard 58mm printer width maps nicely 1:1 for 203 DPI, but we can scale if needed.
            # We'll just draw it 1:1.
            dib.draw(hDC.GetHandleOutput(), (0, 0, img.size[0], img.size[1]))
            
            hDC.EndPage()
            hDC.EndDoc()
            hDC.DeleteDC()
            return True
        except Exception as e:
            print(f"[Win32PrinterDriver] Windows Spooler GDI image print failed: {e}")
            return False
