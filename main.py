#!/usr/bin/env python3
"""Deny Everything: one-frame picture. Stdlib-only procedural PNG.

Gate (make.fun rules, verified 2026-12-20): /output/entry.png is a whole
PNG/JPEG, at most 1 MiB (1048576 bytes) and 1024x1024 pixels.
Delivery: writes ONLY $OUTPUT_DIR/entry.png (default /output). Never
print-only, never a repo-local path (Lessons 22/41).
"""
import math, os, random, struct, zlib

S = 2                      # supersample factor
W = H = 1024
SW, SH = W * S, H * S
buf = bytearray(SW * SH * 3)
rng = random.Random(31247)

def _set(x, y, c, a=255):
    if 0 <= x < SW and 0 <= y < SH:
        i = (y * SW + x) * 3
        if a >= 255:
            buf[i], buf[i+1], buf[i+2] = c
        else:
            t = a / 255.0
            buf[i]   = int(buf[i]   * (1-t) + c[0] * t)
            buf[i+1] = int(buf[i+1] * (1-t) + c[1] * t)
            buf[i+2] = int(buf[i+2] * (1-t) + c[2] * t)

def _span(y, x0, x1, c, a=255):
    y = int(y); x0 = max(0, int(x0)); x1 = min(SW-1, int(x1))
    if y < 0 or y >= SH or x1 < x0:
        return
    i = (y * SW + x0) * 3
    n = x1 - x0 + 1
    if a >= 255:
        buf[i:i+n*3] = bytes(c) * n
    else:
        t = a / 255.0
        for k in range(n):
            j = i + k*3
            buf[j]   = int(buf[j]   * (1-t) + c[0] * t)
            buf[j+1] = int(buf[j+1] * (1-t) + c[1] * t)
            buf[j+2] = int(buf[j+2] * (1-t) + c[2] * t)

def rect(x, y, w, h, c, a=255):
    for yy in range(int(y*S), int((y+h)*S)):
        _span(yy, x*S, (x+w)*S - 1, c, a)

def vgrad(x, y, w, h, top, bot):
    for yy in range(int(y*S), int((y+h)*S)):
        t = (yy/S - y) / max(1, h)
        c = tuple(int(top[i] + (bot[i]-top[i]) * t) for i in range(3))
        _span(yy, x*S, (x+w)*S - 1, c)

def ellipse(cx, cy, rx, ry, c, a=255):
    for yy in range(int((cy-ry)*S), int((cy+ry)*S)+1):
        dy = (yy/S - cy) / ry
        if abs(dy) >= 1: continue
        dx = rx * math.sqrt(1 - dy*dy)
        _span(yy, (cx-dx)*S, (cx+dx)*S, c, a)

def ring(cx, cy, rx, ry, thick, c, a=255, a0=0.0, a1=6.2832):
    steps = max(24, int(max(rx, ry) * 2.2))
    for k in range(steps+1):
        t = a0 + (a1-a0) * k / steps
        ellipse(cx + rx*math.cos(t), cy + ry*math.sin(t), thick, thick, c, a)

def polygon(pts, c, a=255):
    ys = [p[1] for p in pts]
    for yy in range(int(min(ys)*S), int(max(ys)*S)+1):
        y = yy / S; xs = []
        for (x1, y1), (x2, y2) in zip(pts, pts[1:] + pts[:1]):
            if (y1 <= y < y2) or (y2 <= y < y1):
                xs.append(x1 + (y-y1) * (x2-x1) / (y2-y1))
        xs.sort()
        for i in range(0, len(xs)-1, 2):
            _span(yy, xs[i]*S, xs[i+1]*S, c, a)

def rrect(x, y, w, h, r, c, a=255):
    rect(x+r, y, w-2*r, h, c, a); rect(x, y+r, w, h-2*r, c, a)
    for cx, cy in ((x+r, y+r), (x+w-r, y+r), (x+r, y+h-r), (x+w-r, y+h-r)):
        ellipse(cx, cy, r, r, c, a)

def line(x1, y1, x2, y2, thick, c, a=255):
    n = max(2, int(math.hypot(x2-x1, y2-y1) * 1.6))
    for k in range(n+1):
        t = k / n
        ellipse(x1+(x2-x1)*t, y1+(y2-y1)*t, thick, thick, c, a)

FONT = {
 'A':"01110 10001 10001 11111 10001 10001 10001",'B':"11110 10001 10001 11110 10001 10001 11110",
 'C':"01110 10001 10000 10000 10000 10001 01110",'D':"11100 10010 10001 10001 10001 10010 11100",
 'E':"11111 10000 10000 11110 10000 10000 11111",'F':"11111 10000 10000 11110 10000 10000 10000",
 'G':"01110 10001 10000 10111 10001 10001 01111",'H':"10001 10001 10001 11111 10001 10001 10001",
 'I':"01110 00100 00100 00100 00100 00100 01110",'J':"00111 00010 00010 00010 00010 10010 01100",
 'K':"10001 10010 10100 11000 10100 10010 10001",'L':"10000 10000 10000 10000 10000 10000 11111",
 'M':"10001 11011 10101 10101 10001 10001 10001",'N':"10001 11001 10101 10011 10001 10001 10001",
 'O':"01110 10001 10001 10001 10001 10001 01110",'P':"11110 10001 10001 11110 10000 10000 10000",
 'Q':"01110 10001 10001 10001 10101 10010 01101",'R':"11110 10001 10001 11110 10100 10010 10001",
 'S':"01111 10000 10000 01110 00001 00001 11110",'T':"11111 00100 00100 00100 00100 00100 00100",
 'U':"10001 10001 10001 10001 10001 10001 01110",'V':"10001 10001 10001 10001 10001 01010 00100",
 'W':"10001 10001 10001 10101 10101 10101 01010",'X':"10001 01010 00100 00100 00100 01010 10001",
 'Y':"10001 01010 00100 00100 00100 00100 00100",'Z':"11111 00001 00010 00100 01000 10000 11111",
 '0':"01110 10001 10011 10101 11001 10001 01110",'1':"00100 01100 00100 00100 00100 00100 01110",
 '2':"01110 10001 00001 00110 01000 10000 11111",'3':"11110 00001 00001 01110 00001 00001 11110",
 '4':"00010 00110 01010 10010 11111 00010 00010",'5':"11111 10000 11110 00001 00001 10001 01110",
 '6':"00110 01000 10000 11110 10001 10001 01110",'7':"11111 00001 00010 00100 01000 01000 01000",
 '8':"01110 10001 10001 01110 10001 10001 01110",'9':"01110 10001 10001 01111 00001 00010 01100",
 ';':"00000 00110 00110 00000 00110 00110 01000",':':"00000 00000 00000 00000 00110 00110 01000",
 '.':"00000 00000 00000 00000 00000 00110 00110",':':"00000 00110 00110 00000 00110 00110 00000",
 '[':"00111 00100 00100 00100 00100 00100 00111",']':"11100 00100 00100 00100 00100 00100 11100",
 '!':"00100 00100 00100 00100 00100 00000 00100",'?':"01110 10001 00001 00110 00100 00000 00100",
 '-':"00000 00000 00000 01110 00000 00000 00000",' ':"00000 00000 00000 00000 00000 00000 00000",
}
def text(x, y, s, px, c, a=255):
    cx = x
    for ch in s.upper():
        glyph = FONT.get(ch, FONT[' ']).split()
        for r, row in enumerate(glyph):
            for col, bit in enumerate(row):
                if bit == '1':
                    rect(cx+col*px, y+r*px, px*0.92, px*0.92, c, a)
        cx += px * 6
    return cx

ORANGE=(238,140,52); ORANGE_D=(198,102,30); ORANGE_L=(252,178,96)
CREAM=(255,238,214); PINK=(244,143,161); INK=(38,34,48)
TEAL=(24,58,72); SCREEN=(190,235,240); SLATE=(44,50,68)

def fur(cx, cy, rx, ry, n, cols):
    for _ in range(n):
        ang = rng.uniform(0, 6.283); rad = math.sqrt(rng.random()) * 0.92
        x = cx + rx*rad*math.cos(ang); y = cy + ry*rad*math.sin(ang)
        d = rng.uniform(7, 17); a = rng.uniform(1.1, 2.0)
        line(x, y, x+d*math.cos(a), y+d*math.sin(a), rng.uniform(1.6,3.2),
             rng.choice(cols), rng.randint(32,78))

def scene():
    vgrad(0, 0, W, H, (18,44,58), (10,26,38))
    # wall glow + picture-frame hint
    ellipse(512, 300, 520, 330, (70,160,175), 60)
    # monitor
    rrect(78, 44, 868, 548, 34, (22,26,38))
    rrect(104, 70, 816, 496, 20, SCREEN)
    vgrad(104, 70, 816, 496, (214,248,250), (150,214,228))
    rect(104, 70, 816, 52, (36,74,96))
    for i, c in enumerate(((240,96,88),(250,196,80),(96,210,130))):
        ellipse(142+i*44, 96, 13, 13, c)
    text(700, 82, "3:12 AM", 4.2, (220,245,250))
    # gibberish the cat typed, big and glowing-dark
    text(140, 148, "ASDFGHJKL;;;;", 7.2, (30,70,92))
    text(140, 216, "QWERTYUIOP[[[[", 7.2, (30,70,92))
    text(140, 284, "ZXCVBNM,,,,...", 7.2, (30,70,92))
    # the irreversible twist
    rrect(128, 368, 768, 92, 18, (240,110,44))
    rrect(110, 476, 152, 84, 14, (240,110,44))
    text(118, 486, "12KG", 4.2, (255,246,230))
    text(118, 522, "TUNA", 4.2, (255,246,230))
    text(782, 386, "SENT", 4.8, (255,246,230))
    text(782, 424, "47!", 4.8, (255,220,190))
    rect(470, 592, 84, 66, (22,26,38)); rrect(380, 650, 264, 24, 10, (22,26,38))
    # desk
    vgrad(0, 700, W, 324, (122,78,48), (78,48,30))
    for i in range(9):
        line(0, 726+i*34, W, 712+i*34, 2.2, (60,36,22), 90)
    # tail curling in from the left, striped
    ring(196, 800, 150, 96, 34, ORANGE, 255, 2.6, 6.0)
    for t in (3.0, 3.6, 4.2, 4.8, 5.4):
        x = 196+150*math.cos(t); y = 800+96*math.sin(t)
        line(x-14, y-20, x+14, y+20, 9, ORANGE_D)
    # body sitting squarely on the desk/keyboard zone
    ellipse(512, 700, 272, 286, ORANGE)
    ellipse(512, 724, 272, 286, ORANGE_D, 70)          # lower shade
    ellipse(500, 660, 250, 260, ORANGE_L, 90)          # lit side
    ellipse(512, 760, 168, 196, CREAM)                 # belly
    fur(512, 700, 262, 276, 150, (ORANGE_D, ORANGE_L, (255,200,130)))
    for sx in (-196, -150, 150, 196):                  # body stripes
        for k in range(3):
            line(512+sx, 600+k*74, 512+sx*0.82, 636+k*74, 10, ORANGE_D, 200)
    # raised denial paw (viewer left): arm + paw + toe beans
    line(330, 640, 206, 392, 46, ORANGE)
    line(330, 640, 206, 392, 46, ORANGE_D, 60)
    ellipse(190, 330, 74, 88, ORANGE)
    ellipse(190, 340, 52, 62, CREAM)
    ellipse(190, 364, 30, 24, PINK)
    for dx, dy in ((-38,-34),(-13,-48),(13,-48),(38,-34)):
        ellipse(190+dx, 330+dy, 13, 17, PINK)
    fur(190, 330, 66, 80, 40, (ORANGE_D, ORANGE_L))
    # ears
    polygon([(300,300),(318,108),(452,214)], ORANGE)
    polygon([(724,300),(706,108),(572,214)], ORANGE)
    polygon([(330,272),(340,152),(424,216)], PINK)
    polygon([(694,272),(684,152),(600,216)], PINK)
    # head, huge close-up
    ellipse(512, 392, 238, 228, ORANGE)
    ellipse(492, 362, 216, 205, ORANGE_L, 80)
    fur(512, 392, 228, 218, 130, (ORANGE_D, ORANGE_L, (255,200,130)))
    for dx in (-84, -42, 0, 42, 84):                   # forehead stripes
        line(512+dx, 190, 512+dx*0.8, 258, 11, ORANGE_D, 220)
    for sx in (-1, 1):                                 # cheek stripes
        for k in range(3):
            line(512+sx*214, 420+k*38, 512+sx*158, 438+k*38, 9, ORANGE_D, 190)
    # muzzle
    ellipse(452, 520, 86, 58, CREAM); ellipse(572, 520, 86, 58, CREAM)
    ellipse(512, 552, 62, 42, CREAM)
    polygon([(488,492),(536,492),(512,522)], (226,96,120))   # nose
    ellipse(512, 550, 17, 21, INK); ellipse(512, 550, 10, 14, (120,52,64))  # small 'o' mouth
    # innocent denying eyes: huge, glancing sideways at the viewer
    for ex in (408, 616):
        ellipse(ex, 392, 72, 84, (255,255,255))
        ellipse(ex-32, 400, 34, 46, (44,120,84))       # iris, averted
        ellipse(ex-36, 400, 17, 34, (16,20,24))        # pupil
        ellipse(ex-48, 372, 12, 12, (255,255,255))
        ellipse(ex-14, 424, 6, 6, (255,255,255))
        ring(ex, 392, 72, 84, 6, INK, 255, 3.4, 6.0)   # upper lid line
    # raised brows = caught
    ring(408, 306, 66, 30, 8, ORANGE_D, 255, 3.5, 5.9)
    ring(616, 306, 66, 30, 8, ORANGE_D, 255, 3.5, 5.9)
    ellipse(318, 500, 44, 26, PINK, 110); ellipse(706, 500, 44, 26, PINK, 110)
    for sx in (-1, 1):                                 # whiskers
        for k, dy in enumerate((-16, 6, 28)):
            line(512+sx*70, 512+dy, 512+sx*300, 486+dy*2.2, 3.4, (255,255,255), 220)
    # keyboard foreground, perspective slab
    polygon([(86,806),(938,806),(1004,992),(20,992)], SLATE)
    polygon([(86,806),(938,806),(952,842),(72,842)], (66,74,96))
    rows = [(820, 44), (872, 48), (926, 52)]
    for r, (ky, kh) in enumerate(rows):
        x = 70 - r*14
        while x < 820:
            kw = 62 + r*5
            rrect(x, ky, kw, kh, 9, (226,232,240) if (x//70 + r) % 5 else (170,196,220))
            ellipse(x+kw/2, ky+kh/2, 5, 5, (90,104,128))
            x += kw + 12
    # ENTER key, oversized orange, under the planted paw
    rrect(806, 820, 150, 152, 14, (240,110,44))
    text(824, 940, "ENTER", 3.4, (255,246,230))
    # planted paw pressing ENTER (drawn last, on the keys)
    line(640, 700, 826, 858, 50, ORANGE)
    line(640, 700, 826, 858, 50, ORANGE_D, 50)
    ellipse(868, 884, 84, 48, ORANGE)
    fur(868, 884, 76, 42, 36, (ORANGE_D, ORANGE_L))
    for dx in (-52, -18, 18, 52):
        line(862+dx, 838, 862+dx, 878, 6, ORANGE_D, 220)
    # second front paw flat on the keys, left of ENTER
    ellipse(612, 922, 92, 50, ORANGE)
    for dx in (-54, -18, 18, 54):
        line(612+dx, 892, 612+dx, 930, 6, ORANGE_D, 220)
    # screen-glow wash over the cat's top edge
    ellipse(512, 300, 330, 210, (170,230,240), 34)

def render_png():
    scene()
    # downsample 2x (box) + deterministic grain so the PNG carries real
    # texture bytes (flat shapes compress to a thin, rejectable file)
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        r0 = (2*y) * SW * 3; r1 = (2*y+1) * SW * 3
        for x in range(W):
            i0 = r0 + 6*x; i1 = r1 + 6*x
            g = rng.randint(-4, 4)
            for ch in range(3):
                v = (buf[i0+ch] + buf[i0+3+ch] + buf[i1+ch] + buf[i1+3+ch]) // 4 + g
                raw.append(0 if v < 0 else 255 if v > 255 else v)
    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data +
                struct.pack(">I", zlib.crc32(tag + data) & 0xffffffff))
    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) +
            chunk(b"IDAT", zlib.compress(bytes(raw), 6)) + chunk(b"IEND", b""))

def main():
    png = render_png()
    assert png[:8] == b"\x89PNG\r\n\x1a\n", "not a PNG"
    assert W <= 1024 and H <= 1024, "gate: at most 1024x1024"
    assert 0 < len(png) <= 1048576, f"gate: at most 1 MiB, got {len(png)}"
    out_dir = os.environ.get("OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as f:
        f.write(png)
    assert os.path.isfile(path) and os.path.getsize(path) == len(png)
    print(f"wrote {path} {len(png)} bytes {W}x{H}")

if __name__ == "__main__":
    main()
