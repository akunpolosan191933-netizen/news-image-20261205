#!/usr/bin/env python3
import os
import struct
import zlib
import binascii

# 5x7 Bitmap font supporting A-Z, 0-9, space and . , ' - : %
FONT_5X7 = {
    'A': ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    'B': ["11110", "10001", "10001", "11110", "10001", "10001", "11110"],
    'C': ["01110", "10001", "10000", "10000", "10000", "10001", "01110"],
    'D': ["11100", "10010", "10001", "10001", "10001", "10010", "11100"],
    'E': ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    'F': ["11111", "10000", "10000", "11110", "10000", "10000", "10000"],
    'G': ["01110", "10001", "10000", "10111", "10001", "10001", "01110"],
    'H': ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    'I': ["01110", "00100", "00100", "00100", "00100", "00100", "01110"],
    'J': ["00111", "00010", "00010", "00010", "10010", "10010", "01100"],
    'K': ["10001", "10010", "10100", "11000", "10100", "10010", "10001"],
    'L': ["10000", "10000", "10000", "10000", "10000", "10000", "11111"],
    'M': ["10001", "11011", "10101", "10001", "10001", "10001", "10001"],
    'N': ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    'O': ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    'P': ["11110", "10001", "10001", "11110", "10000", "10000", "10000"],
    'Q': ["01110", "10001", "10001", "10001", "10101", "10010", "01101"],
    'R': ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    'S': ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    'T': ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    'U': ["10001", "10001", "10001", "10001", "10001", "10001", "01110"],
    'V': ["10001", "10001", "10001", "10001", "10001", "01010", "00100"],
    'W': ["10001", "10001", "10001", "10101", "10101", "11011", "10001"],
    'X': ["10001", "10001", "01010", "00100", "01010", "10001", "10001"],
    'Y': ["10001", "10001", "01010", "00100", "00100", "00100", "00100"],
    'Z': ["11111", "00001", "00010", "00100", "01000", "10000", "11111"],
    '0': ["01110", "10001", "10011", "10101", "11001", "10001", "01110"],
    '1': ["00100", "01100", "00100", "00100", "00100", "00100", "11111"],
    '2': ["01110", "10001", "00001", "00110", "01000", "10000", "11111"],
    '3': ["11110", "00001", "00001", "01110", "00001", "00001", "11110"],
    '4': ["10001", "10001", "10001", "11111", "00001", "00001", "00001"],
    '5': ["11111", "10000", "11110", "00001", "00001", "10001", "01110"],
    '6': ["01110", "10000", "10000", "11110", "10001", "10001", "01110"],
    '7': ["11111", "00001", "00010", "00100", "01000", "01000", "01000"],
    '8': ["01110", "10001", "10001", "01110", "10001", "10001", "01110"],
    '9': ["01110", "10001", "10001", "01111", "00001", "00001", "01110"],
    ' ': ["00000", "00000", "00000", "00000", "00000", "00000", "00000"],
    '.': ["00000", "00000", "00000", "00000", "00000", "01100", "01100"],
    ',': ["00000", "00000", "00000", "00000", "01100", "01100", "00100"],
    '\'': ["01000", "01000", "00100", "00000", "00000", "00000", "00000"],
    '-': ["00000", "00000", "00000", "11111", "00000", "00000", "00000"],
    ':': ["00000", "01100", "01100", "00000", "01100", "01100", "00000"],
    '%': ["11001", "11010", "00100", "01000", "10011", "11001", "00000"]
}

def clean_text(s):
    res = []
    for ch in s.upper():
        if ch in FONT_5X7:
            res.append(ch)
        else:
            res.append(' ')
    return "".join(res)

def text_width(s, scale):
    return len(s) * 6 * scale

def wrap(s, max_w, scale):
    s = clean_text(s)
    words = s.split()
    if not words:
        return [""]
    lines = []
    current_line = []
    for word in words:
        test_line = " ".join(current_line + [word])
        if text_width(test_line, scale) <= max_w:
            current_line.append(word)
        else:
            if current_line:
                lines.append(" ".join(current_line))
                current_line = [word]
            else:
                lines.append(word)
                current_line = []
    if current_line:
        lines.append(" ".join(current_line))
    return lines

def fill_rect(pixels, img_w, img_h, x, y, w, h, color):
    x0 = max(0, x)
    y0 = max(0, y)
    x1 = min(img_w, x + w)
    y1 = min(img_h, y + h)
    r, g, b = color
    for py in range(y0, y1):
        row_offset = py * img_w * 3
        for px in range(x0, x1):
            idx = row_offset + px * 3
            pixels[idx] = r
            pixels[idx+1] = g
            pixels[idx+2] = b

def draw_line(pixels, img_w, img_h, x0, y0, x1, y1, color):
    dx = abs(x1 - x0)
    dy = abs(y1 - y0)
    sx = 1 if x0 < x1 else -1
    sy = 1 if y0 < y1 else -1
    err = dx - dy
    r, g, b = color
    while True:
        if 0 <= x0 < img_w and 0 <= y0 < img_h:
            idx = (y0 * img_w + x0) * 3
            pixels[idx] = r
            pixels[idx+1] = g
            pixels[idx+2] = b
        if x0 == x1 and y0 == y1:
            break
        e2 = 2 * err
        if e2 > -dy:
            err -= dy
            x0 += sx
        if e2 < dx:
            err += dx
            y0 += sy

def draw_circle(pixels, img_w, img_h, cx, cy, radius, color):
    x = radius
    y = 0
    err = 0
    r, g, b = color
    while x >= y:
        for (px, py) in [
            (cx + x, cy + y), (cx + y, cy + x), (cx - y, cy + x), (cx - x, cy + y),
            (cx - x, cy - y), (cx - y, cy - x), (cx + y, cy - x), (cx + x, cy - y)
        ]:
            if 0 <= px < img_w and 0 <= py < img_h:
                idx = (py * img_w + px) * 3
                pixels[idx] = r
                pixels[idx+1] = g
                pixels[idx+2] = b
        y += 1
        err += 1 + 2 * (y - 1)
        if 2 * (err - x) + 1 > 0:
            x -= 1
            err += 1 - 2 * x

def draw_text(pixels, img_w, img_h, x, y, s, scale, color):
    s = clean_text(s)
    r, g, b = color
    curr_x = x
    for ch in s:
        if ch not in FONT_5X7:
            ch = ' '
        glyph = FONT_5X7[ch]
        for row_idx, row_str in enumerate(glyph):
            for col_idx, bit in enumerate(row_str):
                if bit == '1':
                    for sy_off in range(scale):
                        for sx_off in range(scale):
                            px = curr_x + col_idx * scale + sx_off
                            py = y + row_idx * scale + sy_off
                            if 0 <= px < img_w and 0 <= py < img_h:
                                idx = (py * img_w + px) * 3
                                pixels[idx] = r
                                pixels[idx+1] = g
                                pixels[idx+2] = b
        curr_x += 6 * scale

def create_png(width, height, rgb_data):
    signature = b'\x89PNG\r\n\x1a\n'
    ihdr_data = struct.pack('>IIBBBBB', width, height, 8, 2, 0, 0, 0)
    ihdr_chunk = create_chunk(b'IHDR', ihdr_data)
    
    scanline_len = width * 3
    filtered_data = bytearray()
    for y in range(height):
        filtered_data.append(0)
        start = y * scanline_len
        filtered_data.extend(rgb_data[start:start + scanline_len])
        
    compressed = zlib.compress(bytes(filtered_data), level=9)
    idat_chunk = create_chunk(b'IDAT', compressed)
    iend_chunk = create_chunk(b'IEND', b'')
    return signature + ihdr_chunk + idat_chunk + iend_chunk

def create_chunk(chunk_type, data):
    length = struct.pack('>I', len(data))
    crc = struct.pack('>I', binascii.crc32(chunk_type + data) & 0xFFFFFFFF)
    return length + chunk_type + data + crc

def main():
    width = 1024
    height = 1024
    pixels = bytearray(width * height * 3)
    
    # 1. Background dark navy #0f1e3a full canvas
    fill_rect(pixels, width, height, 0, 0, width, height, (15, 30, 58))
    
    # 2. Masthead: red band #b91c1c, y 0-110
    fill_rect(pixels, width, height, 0, 0, width, 110, (185, 28, 28))
    masthead_text = "WORLD NEWS - SATURDAY 5 DECEMBER 2026"
    m_w = text_width(masthead_text, 3)
    draw_text(pixels, width, height, (width - m_w) // 2, 44, masthead_text, 3, (255, 255, 255))
    
    # 3. Lead block y 130-430
    fill_rect(pixels, width, height, 40, 130, 944, 300, (20, 38, 72))
    lead_headline = "RUSSIAN STRIKES KILL 12 IN UKRAINE"
    lead_summary = "OFFICIALS SAY MISSILES HIT KYIV AND KANIV DAM"
    
    # Draw lead headline (scale 3, wrapped to width 580)
    h_lines = wrap(lead_headline, 580, 3)
    ly = 155
    for hl in h_lines[:2]:
        draw_text(pixels, width, height, 60, ly, hl, 3, (255, 255, 255))
        ly += 26
        
    # Draw lead summary (scale 2, wrapped to width 580)
    sum_lines = wrap(lead_summary, 580, 2)
    sy = ly + 12
    for line in sum_lines[:2]:
        draw_text(pixels, width, height, 60, sy, line, 2, (200, 215, 240))
        sy += 20
        
    # Lead graphic vector illustration on right side (x: 680 to 950, y: 150 to 410)
    fill_rect(pixels, width, height, 680, 150, 270, 260, (12, 24, 46))
    # Dam structure & water
    fill_rect(pixels, width, height, 700, 340, 230, 40, (80, 100, 130))
    draw_line(pixels, width, height, 700, 340, 930, 340, (150, 180, 220))
    fill_rect(pixels, width, height, 700, 380, 230, 20, (30, 70, 120))
    # Draw spillway gates / pillars
    for gx_pos in [740, 800, 860]:
        fill_rect(pixels, width, height, gx_pos, 300, 24, 40, (100, 125, 155))
    # Missile trajectories & explosion bursts
    draw_line(pixels, width, height, 710, 160, 800, 300, (230, 80, 80))
    draw_line(pixels, width, height, 820, 160, 860, 300, (230, 80, 80))
    draw_line(pixels, width, height, 760, 160, 760, 300, (230, 80, 80))
    draw_circle(pixels, width, height, 800, 300, 12, (255, 200, 50))
    draw_circle(pixels, width, height, 860, 300, 10, (255, 150, 50))
    draw_circle(pixels, width, height, 760, 300, 8, (255, 100, 50))
    
    # 4. Story grid y 450-950
    stories = [
        {
            "color": (232, 168, 56), # #e8a838
            "headline": "FORT HOOD SHOOTER EXECUTED BY ARMY",
            "summary": "FIRST US MILITARY EXECUTION IN SIX DECADES"
        },
        {
            "color": (122, 156, 198), # #7a9cc6
            "headline": "MINE SIEGE ENDS, 8 HOSTAGES DEAD",
            "summary": "PAKISTAN SAYS ALL 7 GUNMEN KILLED IN RESCUE"
        },
        {
            "color": (201, 111, 74), # #c96f4a
            "headline": "CHINA SAMPLES ASTEROID IN SPACE",
            "summary": "CNSA SAYS TIANWEN-2 GRABBED ROCK FROM ASTEROID"
        },
        {
            "color": (46, 139, 106), # #2e8b6a
            "headline": "BITCOIN DOWN 13.8% TO 41,399",
            "summary": "REUTERS REPORTS SLIDE TO 41,399 ON SATURDAY"
        },
        {
            "color": (142, 107, 191), # #8e6bbf
            "headline": "F-16 DOWN NEAR HORMUZ, PILOT SAFE",
            "summary": "PILOT RESCUED AFTER CRASH NEAR STRAIT OF HORMUZ"
        }
    ]
    
    grid_coords = [
        (40, 450, 452, 150),
        (532, 450, 452, 150),
        (40, 615, 452, 150),
        (532, 615, 452, 150),
        (40, 780, 944, 170)
    ]
    
    for i, story in enumerate(stories):
        gx, gy, gw, gh = grid_coords[i]
        fill_rect(pixels, width, height, gx, gy, gw, gh, (20, 38, 72))
        
        # Marker square 24x24 at left
        fill_rect(pixels, width, height, gx + 14, gy + 16, 24, 24, story["color"])
        
        text_x = gx + 48
        max_w = gw - 58
        
        if i == 4:
            # Bottom wide story (F-16)
            h_lines = wrap(story["headline"], max_w, 2)
            ty = gy + 24
            for hl in h_lines[:2]:
                draw_text(pixels, width, height, text_x, ty, hl, 2, (255, 255, 255))
                ty += 20
            ty += 8
            s_lines = wrap(story["summary"], max_w, 2)
            for sl in s_lines[:2]:
                draw_text(pixels, width, height, text_x, ty, sl, 2, (180, 200, 230))
                ty += 20
        else:
            # 2x2 grid stories
            h_lines = wrap(story["headline"], max_w, 2)
            ty = gy + 16
            for hl in h_lines[:2]:
                draw_text(pixels, width, height, text_x, ty, hl, 2, (255, 255, 255))
                ty += 18
            ty += 8
            s_lines = wrap(story["summary"], max_w, 2)
            for sl in s_lines[:2]:
                draw_text(pixels, width, height, text_x, ty, sl, 2, (180, 200, 230))
                ty += 18

    # 5. Footer strip y 960-1024
    fill_rect(pixels, width, height, 0, 960, width, 64, (12, 24, 46))
    draw_line(pixels, width, height, 0, 960, width, 960, (100, 120, 160))
    footer_text = "SATURDAY 5 DECEMBER 2026 - WORLD NEWS IN ONE IMAGE"
    f_w = text_width(footer_text, 2)
    draw_text(pixels, width, height, (width - f_w) // 2, 982, footer_text, 2, (200, 210, 230))

    # Output directory
    outdir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(outdir, exist_ok=True)
    out_path = os.path.join(outdir, "entry.png")
    
    png_bytes = create_png(width, height, pixels)
    with open(out_path, "wb") as f:
        f.write(png_bytes)
    print(f"Successfully generated {out_path} ({len(png_bytes)} bytes)")

    # Output directory
    outdir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(outdir, exist_ok=True)
    out_path = os.path.join(outdir, "entry.png")
    
    png_bytes = create_png(width, height, pixels)
    with open(out_path, "wb") as f:
        f.write(png_bytes)
    print(f"Successfully generated {out_path} ({len(png_bytes)} bytes)")

if __name__ == "__main__":
    main()
