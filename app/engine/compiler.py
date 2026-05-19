from typing import List, Dict, Any

class TicketCompiler:
    """
    Compiles a structured list of JSON layout blocks into raw ESC/POS binary byte streams.
    Ensures text is padded and aligned correctly for 58mm thermal paper rolls (32 columns).
    """
    def __init__(self, line_width: int = 32):
        self.line_width = line_width

    def compile(self, blocks: List[Dict[str, Any]]) -> bytes:
        out = bytearray()
        
        # Initialize printer (ESC @)
        out.extend(b'\x1B\x40')
        
        for block in blocks:
            b_type = block.get("type", "text")
            
            if b_type == "header":
                # Giant centered bold title block
                text = block.get("text", "")
                out.extend(b'\x1B\x61\x01')  # Center align (ESC a 1)
                out.extend(b'\x1D\x21\x11')  # Double height & width (GS ! 0x11)
                out.extend(b'\x1B\x45\x01')  # Bold On (ESC E 1)
                out.extend(text.encode('ascii', errors='ignore'))
                out.extend(b'\x0A')          # Newline (LF)
                
                # Reset styles immediately
                out.extend(b'\x1D\x21\x00')  # Normal font size (GS ! 0x00)
                out.extend(b'\x1B\x45\x00')  # Bold Off (ESC E 0)
                out.extend(b'\x1B\x61\x00')  # Left align (ESC a 0)
                out.extend(b'\x0A')          # Add standard newline spacer
                
            elif b_type == "text":
                text = block.get("text", "")
                align = block.get("align", "left")
                bold = block.get("bold", False)
                size = block.get("size", "normal")
                
                # Set alignment
                if align == "center":
                    out.extend(b'\x1B\x61\x01')
                elif align == "right":
                    out.extend(b'\x1B\x61\x02')
                else:
                    out.extend(b'\x1B\x61\x00')
                    
                # Set size
                if size == "double":
                    out.extend(b'\x1D\x21\x11')
                else:
                    out.extend(b'\x1D\x21\x00')
                    
                # Set bold
                if bold:
                    out.extend(b'\x1B\x45\x01')
                else:
                    out.extend(b'\x1B\x45\x00')
                    
                import textwrap
                # If double size, the physical line width is halved!
                effective_width = self.line_width // 2 if size == "double" else self.line_width
                wrapped_lines = textwrap.wrap(text, width=effective_width)
                for w_line in wrapped_lines:
                    out.extend(w_line.encode('ascii', errors='ignore'))
                    out.extend(b'\x0A')
                
                # Reset styles
                out.extend(b'\x1B\x61\x00')
                out.extend(b'\x1D\x21\x00')
                out.extend(b'\x1B\x45\x00')
                
            elif b_type == "divider":
                style = block.get("style", "-")
                div_char = "-" if style == "-" else ("*" if style == "*" else ".")
                divider_line = div_char * self.line_width
                out.extend(divider_line.encode('ascii'))
                out.extend(b'\x0A')
                
            elif b_type == "key_value":
                key = block.get("key", "")
                val = block.get("value", "")
                
                # Calculate required padding spaces
                # Total length must fit within self.line_width (32)
                k_len = len(key)
                v_len = len(val)
                space_len = self.line_width - k_len - v_len
                
                if space_len < 1:
                    # Truncate key if too long to maintain at least one space
                    max_k_len = self.line_width - v_len - 1
                    key = key[:max_k_len]
                    space_len = 1
                    
                line = key + (" " * space_len) + val
                out.extend(line.encode('ascii', errors='ignore'))
                out.extend(b'\x0A')
                
            elif b_type == "checklist":
                import textwrap
                items = block.get("items", [])
                for item in items:
                    checked = item.get("checked", False)
                    text = item.get("text", "")
                    box = "[X] " if checked else "[ ] "
                    
                    # Wrap checklist item, indenting subsequent lines to align past the checkbox
                    wrapped_lines = textwrap.wrap(text, width=self.line_width - len(box))
                    for i, w_line in enumerate(wrapped_lines):
                        if i == 0:
                            line = box + w_line
                        else:
                            line = (" " * len(box)) + w_line
                            
                        out.extend(line.encode('ascii', errors='ignore'))
                        out.extend(b'\x0A')
                    
            elif b_type == "qr_code":
                # ESC/POS standard Model 2 QR Code printing
                content = block.get("content", "")
                content_bytes = content.encode('ascii', errors='ignore')
                store_len = len(content_bytes) + 3
                
                pl = store_len & 0xFF
                ph = (store_len >> 8) & 0xFF
                
                # 1. Set QR Code Model (Model 2)
                out.extend(b'\x1D\x28\x6B\x04\x00\x31\x41\x32\x00')
                # 2. Set QR Code size (6 dots per module)
                out.extend(b'\x1D\x28\x6B\x03\x00\x31\x43\x06')
                # 3. Set QR Code error correction level (Level M - 15%)
                out.extend(b'\x1D\x28\x6B\x03\x00\x31\x44\x31')
                # 4. Store QR data in printer buffer
                out.extend(b'\x1D\x28\x6B' + bytes([pl, ph]) + b'\x31\x50\x30' + content_bytes)
                # 5. Print the stored QR code
                out.extend(b'\x1D\x28\x6B\x03\x00\x31\x51\x30')
                
                # ASCII visual fallback for mock printing
                out.extend(b'\x1B\x61\x01')  # Center align
                out.extend(f"[QR CODE: {content}]".encode('ascii'))
                out.extend(b'\x0A\x1B\x61\x00')

        # Add feeding lines at the end to clear the physical receipt tear bar
        # Feed 3 lines (ESC d 3)
        out.extend(b'\x1B\x64\x03')
        
        return bytes(out)
