import serial
from typing import Dict, Any
from app.drivers.base import PrinterDriver

class SerialPrinterDriver(PrinterDriver):
    """
    Physical Serial / Bluetooth printer driver using pySerial.
    This connects to the virtual COM port mapped to your paired Bluetooth printer (e.g. COM3).
    """
    def __init__(self):
        self.connection = None
        self.port = "COM3"
        self.baudrate = 9600
        
    def connect(self, config: Dict[str, Any]) -> bool:
        self.disconnect()  # Ensure prior connections are closed
        self.port = config.get("port", "COM3")
        self.baudrate = int(config.get("baudrate", 9600))
        
        try:
            # Open serial port
            # Thermal printers usually communicate at 9600 or 115200 baudrate.
            # 8 data bits, no parity, 1 stop bit (8N1) is standard.
            self.connection = serial.Serial(
                port=self.port,
                baudrate=self.baudrate,
                bytesize=serial.EIGHTBITS,
                parity=serial.PARITY_NONE,
                stopbits=serial.STOPBITS_ONE,
                timeout=3,
                write_timeout=3
            )
            return True
        except Exception as e:
            print(f"[SerialPrinterDriver] Connection failed on {self.port}: {e}")
            self.connection = None
            return False

    def disconnect(self) -> None:
        if self.connection:
            try:
                if self.connection.is_open:
                    self.connection.close()
            except Exception as e:
                print(f"[SerialPrinterDriver] Error closing port: {e}")
            finally:
                self.connection = None

    def is_connected(self) -> bool:
        return self.connection is not None and self.connection.is_open

    def get_status(self) -> Dict[str, Any]:
        return {
            "driver": "SerialPrinterDriver",
            "connected": self.is_connected(),
            "port": self.port,
            "baudrate": self.baudrate
        }

    def write(self, data: bytes) -> bool:
        if not self.is_connected():
            raise ConnectionError(f"Serial connection to printer at {self.port} is closed.")
        
        try:
            self.connection.write(data)
            self.connection.flush()  # Force flushing the buffer to physical printer
            return True
        except Exception as e:
            print(f"[SerialPrinterDriver] Error writing bytes to port {self.port}: {e}")
            # Try to heal/close the connection if write fails
            self.disconnect()
            return False
