import os
import re
from typing import Dict, Any, List
from app.drivers.base import PrinterDriver

# Shared in-memory list to store printed mock receipts for the UI to fetch
mock_print_queue: List[str] = []

class MockPrinterDriver(PrinterDriver):
    """
    Mock printer driver that emulates a 58mm thermal printer (32-character line width).
    It parses ESC/POS byte sequences and outputs clean, styled ASCII text.
    """
    def __init__(self):
        self._connected = False
        self.output_filepath = "debug_receipts.txt"
        self.line_width = 32  # 58mm thermal printers are typically 32 chars wide in Font A
        
    def connect(self, config: Dict[str, Any]) -> bool:
        self.output_filepath = config.get("filepath", "debug_receipts.txt")
        self._connected = True
        return True

    def disconnect(self) -> None:
        self._connected = False

    def is_connected(self) -> bool:
        return self._connected

    def get_status(self) -> Dict[str, Any]:
        return {
            "driver": "MockPrinterDriver",
            "connected": self._connected,
            "output_file": os.path.abspath(self.output_filepath),
            "line_width": self.line_width,
            "queue_size": len(mock_print_queue)
        }

    def write(self, data: bytes) -> bool:
        if not self._connected:
            raise ConnectionError("Printer is not connected. Call connect() first.")

        # Parse raw ESC/POS binary data into structured ASCII text representation
        parsed_receipt = self._parse_escpos(data)
        
        # Append to the in-memory queue
        mock_print_queue.append(parsed_receipt)
        if len(mock_print_queue) > 20:  # Keep last 20 receipts in memory
            mock_print_queue.pop(0)

        # Write to the debug file
        try:
            with open(self.output_filepath, "a", encoding="utf-8") as f:
                f.write(f"\n--- [MOCK PRINT JOB: {len(mock_print_queue)}] ---\n")
                f.write(parsed_receipt)
                f.write("-" * 36 + "\n")
            return True
        except Exception as e:
            print(f"Error writing to mock receipt file: {e}")
            return False

    def _parse_escpos(self, data: bytes) -> str:
        """
        Translates binary ESC/POS bytecode into formatted human-readable ASCII.
        Handles alignments, bold, and double size.
        """
        lines: List[str] = []
        current_line = ""
        
        # Formatting State
        align = 0  # 0 = Left, 1 = Center, 2 = Right
        bold = False
        double_size = False
        
        # Index reader
        i = 0
        n = len(data)
        
        while i < n:
            b = data[i]
            
            # ESC (0x1B) commands
            if b == 0x1B and i + 1 < n:
                cmd = data[i+1]
                if cmd == 0x40:  # ESC @ (Initialize)
                    align = 0
                    bold = False
                    double_size = False
                    i += 2
                    continue
                elif cmd == 0x61 and i + 2 < n:  # ESC a n (Alignment)
                    align = data[i+2]
                    i += 3
                    continue
                elif cmd == 0x45 and i + 2 < n:  # ESC E n (Bold)
                    bold = data[i+2] > 0
                    i += 3
                    continue
                elif cmd == 0x64 and i + 2 < n:  # ESC d n (Print and feed n lines)
                    lines.append(self._format_line(current_line, align, bold, double_size))
                    current_line = ""
                    feed_lines = data[i+2]
                    for _ in range(feed_lines):
                        lines.append("")
                    i += 3
                    continue
                
            # GS (0x1D) commands
            elif b == 0x1D and i + 1 < n:
                cmd = data[i+1]
                if cmd == 0x21 and i + 2 < n:  # GS ! n (Font size)
                    size_byte = data[i+2]
                    # If high nibble (width) or low nibble (height) are greater than 0, mark as double_size
                    double_size = (size_byte & 0x70) > 0 or (size_byte & 0x07) > 0
                    i += 3
                    continue
            
            # LF (0x0A) - Line Feed
            elif b == 0x0A:
                lines.append(self._format_line(current_line, align, bold, double_size))
                current_line = ""
                i += 1
                continue
                
            # Printable characters
            elif b >= 32 or b == 9:  # ASCII printable and Tabs
                current_line += chr(b)
                i += 1
            else:
                # Ignore other control characters
                i += 1
                
        # If there's leftover text
        if current_line:
            lines.append(self._format_line(current_line, align, bold, double_size))
            
        # Clean trailing empty lines but keep format integrity
        formatted_receipt = "║ " + " ║\n║ ".join([line.ljust(self.line_width) for line in lines]) + " ║\n"
        
        # Add visual ticket borders (making it look like physical paper!)
        border_top = "╔" + "═" * (self.line_width + 2) + "╗\n"
        border_bottom = "╚" + "═" * (self.line_width + 2) + "╝\n"
        
        return border_top + formatted_receipt + border_bottom

    def _format_line(self, text: str, align: int, bold: bool, double_size: bool) -> str:
        """Helper to style and align a single line within the 32-character boundary."""
        # Clean up any non-printable artifacts
        text = re.sub(r'[\x00-\x1F\x7F]', '', text)
        
        # Effective width changes if double size is used
        effective_width = self.line_width // 2 if double_size else self.line_width
        
        # Trim text to fit line
        if len(text) > effective_width:
            text = text[:effective_width]
            
        # Format text capitalization or styling markers for the ASCII logs
        styled_text = text
        if bold:
            # Wrap in markers for mock readability
            styled_text = f"**{styled_text}**"
            # Adjust padding accounting for markers (which take 4 extra chars but represent bold in logs)
            extra_chars = 4
        else:
            extra_chars = 0
            
        # Align
        if align == 1:  # Center
            padded = styled_text.center(effective_width + extra_chars)
        elif align == 2:  # Right
            padded = styled_text.rjust(effective_width + extra_chars)
        else:  # Left
            padded = styled_text.ljust(effective_width + extra_chars)
            
        # If double size, visually emulate it by double spacing the letters or adding brackets
        if double_size:
            # Convert "TEXT" to "[ T E X T ]" for visual double-width feedback
            expanded = " ".join(list(text))
            if align == 1:
                padded = f"[{expanded}]".center(self.line_width)
            elif align == 2:
                padded = f"[{expanded}]".rjust(self.line_width)
            else:
                padded = f"[{expanded}]".ljust(self.line_width)
                
        return padded
