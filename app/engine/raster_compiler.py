import math
from typing import List, Dict, Any
from PIL import Image, ImageDraw, ImageFont

class RasterCompiler:
    """
    Compiles a structured list of JSON layout blocks into a proprietary 1-bit raster bitstream 
    for generic Chinese mini printers (Luck Jingle, iPrint, WalkPrint, Seznik MiniX).
    """
    def __init__(self, line_width: int = 384):
        # 384 pixels is standard for 58mm 200DPI printers
        self.width = line_width

    def compile_to_image(self, blocks: List[Dict[str, Any]]) -> Image.Image:
        # First, we need to calculate total height and draw everything
        # We'll use a virtual Y cursor on an infinitely tall canvas, then crop.
        y_cursor = 0
        img = Image.new("RGB", (self.width, 3000), "white")
        draw = ImageDraw.Draw(img)
        
        # Load a default font or fallback
        try:
            font_normal = ImageFont.truetype("arial.ttf", 24)
            font_bold = ImageFont.truetype("arialbd.ttf", 24)
            font_header = ImageFont.truetype("arialbd.ttf", 36)
        except:
            font_normal = ImageFont.load_default()
            font_bold = font_normal
            font_header = font_normal

        # Padding constants
        line_height_normal = 30
        line_height_header = 45

        for block in blocks:
            b_type = block.get("type", "text")
            
            if b_type == "header":
                text = block.get("text", "")
                # Center text
                try:
                    w = draw.textlength(text, font=font_header)
                except AttributeError:
                    w = font_header.getsize(text)[0]
                x = (self.width - w) / 2
                draw.text((x, y_cursor), text, fill="black", font=font_header)
                y_cursor += line_height_header + 10
                
            elif b_type == "text":
                text = block.get("text", "")
                align = block.get("align", "left")
                font = font_bold if block.get("bold", False) else font_normal
                
                import textwrap
                # Max chars for 384px width with default font is roughly 38, we'll use 32 to be safe
                wrapped = textwrap.wrap(text, width=32 if size != "double" else 16)
                for line in wrapped:
                    try:
                        w = draw.textlength(line, font=font)
                    except AttributeError:
                        w = font.getsize(line)[0]
                        
                    if align == "center":
                        x = (self.width - w) / 2
                    elif align == "right":
                        x = self.width - w - 10
                    else:
                        x = 10
                        
                    draw.text((x, y_cursor), line, fill="black", font=font)
                    y_cursor += line_height_normal
                
            elif b_type == "divider":
                draw.line([(10, y_cursor + 15), (self.width - 10, y_cursor + 15)], fill="black", width=2)
                y_cursor += line_height_normal
                
            elif b_type == "key_value":
                key = block.get("key", "")
                val = block.get("value", "")
                draw.text((10, y_cursor), key, fill="black", font=font_normal)
                
                try:
                    w = draw.textlength(val, font=font_normal)
                except AttributeError:
                    w = font_normal.getsize(val)[0]
                draw.text((self.width - w - 10, y_cursor), val, fill="black", font=font_normal)
                y_cursor += line_height_normal
                
            elif b_type == "checklist":
                import textwrap
                items = block.get("items", [])
                for item in items:
                    checked = item.get("checked", False)
                    text = item.get("text", "")
                    box = "[X] " if checked else "[ ] "
                    
                    wrapped = textwrap.wrap(text, width=32 - len(box))
                    for i, line in enumerate(wrapped):
                        if i == 0:
                            content = box + line
                        else:
                            content = (" " * len(box)) + line
                        draw.text((10, y_cursor), content, fill="black", font=font_normal)
                        y_cursor += line_height_normal
                    
            elif b_type == "qr_code":
                content = block.get("content", "")
                # Fallback text representation of QR
                draw.text((10, y_cursor), f"[QR CODE: {content}]", fill="black", font=font_bold)
                y_cursor += line_height_normal

        # Crop image to actual drawn height + some padding
        y_cursor += 40
        img = img.crop((0, 0, self.width, y_cursor))
        
        return img
        
    def compile(self, blocks: List[Dict[str, Any]]) -> List[bytes]:
        img = self.compile_to_image(blocks)
        
        # Convert to 1-bit monochrome (1 = white, 0 = black for PIL, but printer expects 1 = black)
        # So we invert it: L -> invert -> 1
        import PIL.ImageOps
        img = img.convert("L")
        img = PIL.ImageOps.invert(img)
        img = img.convert("1")
        
        # Extract pixel data into bytearray
        img_bytes = img.tobytes() # Note: tobytes on mode "1" packs 8 pixels per byte!
        
        # Build Luck Jingle Protocol Payload as a list of exact BLE packets
        packets = []
        
        # 1. Wakeup sequence (These MUST be separate packets!)
        packets.append(bytes.fromhex("10FF40"))
        packets.append(bytes.fromhex("10FFF103"))
        
        # 2. Preparation header (Exactly 128 bytes)
        prep = bytes.fromhex("10FF10000200")
        prep = prep.ljust(128, b'\x00')
        packets.append(prep)
        
        # 3. Image Header + First chunk of image
        lines = img.height
        hexlen_val = lines + 3
        fronthex = (hexlen_val & 0xFF)
        endhex = (hexlen_val >> 8) & 0xFF
        
        header = bytearray.fromhex("1D7630003000")
        header.append(fronthex)
        header.append(endhex)
        header = header.ljust(16, b'\x00')
        
        # The first packet combines the 16-byte header + 112 bytes of image data = 128 bytes
        first_payload = bytes(header) + img_bytes[0:112]
        if len(first_payload) < 128:
            first_payload = first_payload.ljust(128, b'\x00')
        packets.append(first_payload)
        
        # 4. Image Data (Exactly 128 byte chunks)
        for i in range(112, len(img_bytes), 128):
            chunk = img_bytes[i : i + 128]
            if len(chunk) < 128:
                chunk = chunk.ljust(128, b'\x00')
            packets.append(chunk)
            
        # 5. Teardown and Print
        teardown = bytes.fromhex("1B4A64")
        teardown = teardown.ljust(128, b'\x00')
        packets.append(teardown)
        packets.append(bytes.fromhex("10FFF145"))
        
        return packets
