import asyncio
import threading
import concurrent.futures
from typing import Dict, Any, Optional
from bleak import BleakClient, BleakScanner

from app.drivers.base import PrinterDriver

class BLEPrinterDriver(PrinterDriver):
    """
    Physical BLE printer driver using bleak.
    Connects natively to a BLE printer without requiring OS-level pairing.
    Maintains a persistent connection lane to hold the printer light solid blue.
    """
    def __init__(self):
        self.client: Optional[BleakClient] = None
        self.device_name = ""
        self.mac_address = ""
        self.write_char_uuid = ""
        self.write_with_response = False
        self._connected = False
        
        # Background event loop for bleak async operations
        self._loop = asyncio.new_event_loop()
        self._loop_thread = threading.Thread(target=self._run_loop, daemon=True)
        self._loop_thread.start()

    def _run_loop(self):
        asyncio.set_event_loop(self._loop)
        self._loop.run_forever()

    def _run_coroutine(self, coro):
        future = concurrent.futures.Future()
        async def wrapped():
            try:
                result = await coro
                future.set_result(result)
            except Exception as e:
                future.set_exception(e)
        asyncio.run_coroutine_threadsafe(wrapped(), self._loop)
        return future.result()

    async def _scan_and_connect(self, config: Dict[str, Any]) -> bool:
        self.device_name = config.get("printer_name", "")
        self.mac_address = config.get("mac_address", "")
        
        target_device = None
        
        print(f"[BLEPrinterDriver] Scanning for BLE devices...")
        # Increase timeout if discovery takes longer on some OS
        devices = await BleakScanner.discover(timeout=5.0)
        
        for d in devices:
            # Match by MAC if provided, else by name
            if self.mac_address and d.address and self.mac_address.upper() == d.address.upper():
                target_device = d
                break
            elif self.device_name and d.name and self.device_name.lower() in d.name.lower():
                target_device = d
                break
                
        if not target_device:
            print(f"[BLEPrinterDriver] Could not find BLE device matching name '{self.device_name}' or MAC '{self.mac_address}'.")
            return False
            
        print(f"[BLEPrinterDriver] Found device: {target_device.name} ({target_device.address})")
        self.mac_address = target_device.address
        self.device_name = target_device.name or self.device_name
        
        try:
            self.client = BleakClient(target_device)
            await self.client.connect()
            self._connected = True
            
            # Discover writable characteristic
            for service in self.client.services:
                # Skip standard Bluetooth SIG services (Generic Access, Device Info, etc.)
                # These often falsely advertise write properties but throw Access Denied.
                if service.uuid.startswith("000018"):
                    continue
                    
                for char in service.characteristics:
                    if "write" in char.properties:
                        self.write_char_uuid = char.uuid
                        self.write_with_response = True
                        print(f"[BLEPrinterDriver] Found writable characteristic (With Response): {self.write_char_uuid} in service {service.uuid}")
                        break
                    elif "write-without-response" in char.properties:
                        self.write_char_uuid = char.uuid
                        self.write_with_response = False
                        print(f"[BLEPrinterDriver] Found writable characteristic (No Response): {self.write_char_uuid} in service {service.uuid}")
                        break
                if self.write_char_uuid:
                    break
                    
            if not self.write_char_uuid:
                print("[BLEPrinterDriver] Connected, but no writable characteristic found.")
                await self.client.disconnect()
                self._connected = False
                return False
                
            return True
        except Exception as e:
            print(f"[BLEPrinterDriver] Connection failed: {e}")
            self._connected = False
            return False

    async def _disconnect(self):
        if self.client and self.client.is_connected:
            await self.client.disconnect()
        self._connected = False

    async def _write(self, data) -> bool:
        if not self.client or not self.client.is_connected or not self.write_char_uuid:
            return False
            
        try:
            # If data is a list of pre-framed packets (like from RasterCompiler), 
            # flatten it into a single bytearray. The BLE module doesn't care about 
            # application-layer boundaries, it only cares about not overflowing the UART!
            if isinstance(data, list):
                flat_data = bytearray()
                for packet in data:
                    flat_data.extend(packet)
                data = bytes(flat_data)
                
            # Use strict 20-byte chunking for all continuous data.
            # 20 bytes is the physical BLE 4.0 MTU limit. If we send more, Windows
            # blasts it in a rapid burst of 20-byte fragments, crashing the printer's UART.
            chunk_size = 20
            for i in range(0, len(data), chunk_size):
                chunk = data[i:i+chunk_size]
                await self.client.write_gatt_char(self.write_char_uuid, chunk, response=self.write_with_response)
                
                # Manually pace the data stream to prevent printer firmware crash.
                await asyncio.sleep(0.02)
                    
            return True
        except Exception as e:
            print(f"[BLEPrinterDriver] Write failed: {e}")
            self._connected = False
            return False

    def connect(self, config: Dict[str, Any]) -> bool:
        self.disconnect()
        try:
            return self._run_coroutine(self._scan_and_connect(config))
        except Exception as e:
            print(f"[BLEPrinterDriver] Connect error: {e}")
            return False

    def disconnect(self) -> None:
        try:
            self._run_coroutine(self._disconnect())
        except Exception:
            pass

    def is_connected(self) -> bool:
        if self.client:
            return self.client.is_connected and self._connected
        return False

    def get_status(self) -> Dict[str, Any]:
        return {
            "driver": "BLEPrinterDriver",
            "connected": self.is_connected(),
            "device_name": self.device_name,
            "mac_address": self.mac_address,
            "write_char": self.write_char_uuid
        }

    def write(self, data) -> bool:
        if not self.is_connected():
            raise ConnectionError("BLE connection to printer is closed.")
            
        try:
            return self._run_coroutine(self._write(data))
        except Exception as e:
            print(f"[BLEPrinterDriver] Write exception: {e}")
            return False
