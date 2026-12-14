"""Map RGB cells to ASCII characters, palettes and falling bits."""

from functools import lru_cache

from .common import ESC, RESET, spans

# Each output cell uses one printable ASCII glyph. Keep the pattern anchored
# to the screen so compression noise doesn't sparkle across flat areas.
BG = 0x060D1B
THEMES = ('neon', 'matrix', 'amber')
PINK = 0xFF689F
SKY, GROUND, ROSE = 0x174568, 0x284867, 0x783768
BITS = '01'


@lru_cache(maxsize=1024)
def tint(color, theme):
    if theme == 'neon':
        return color
    r, g, b = color >> 16, color >> 8 & 255, color & 255
    v = (r*3 + g*5 + b*2)//10
    if theme == 'matrix':
        return (max(0, 2*v-255)<<16) + (min(255, v*5//4)<<8) + v*2//3
    return (min(255, v*5//4)<<16) + (v*3//4<<8) + v//3


@lru_cache(maxsize=65536)
def material(r, g, b, close, focus, crowd):
    light = (r + 2*g + b)//4
    # The cut to pink has a much larger area of negative space.
    if close and b > g+24 and r > 205:
        return '   .:  .  +   ', ROSE
    if crowd and b > r+17 and g > r+12:
        return '01%#', 0x53CFFF
    if crowd and g > r+15:
        return '=1+0', 0x39CE9B
    if crowd and light < 155:
        return '#@', 0x9EC9F9
    if r > g+28 and b > g-7 and light > 106 and (focus or r > 184):
        return ('/#/' if focus else '01+/'), PINK
    if light < 129:
        if focus:
            return ('@' if light < 96 else '#'), 0xFFFCDE
        return '#%', 0x719EBF
    if light < 166 and focus and r >= g:
        return '+*', 0xEE9A4B
    if r > b+60 and r >= g and g > b+22:
        return (BITS if r > 227 else '=+*'), 0xFFC042
    if r > b+29 and r > g+5 and g > b+12 and focus:
        return ('  .   :  ' if light > 212 else '=*+'), (0xC29673 if light > 212 else 0xE48A53)
    if g > r+9 and g > b+7:
        return ('01=+' if g < 205 else ':;/1'), (0x237363 if g < 205 else 0x175257)
    if b > r+17 and g > r+12:
        return ('. : .  ' if light > 196 else '=x01'), (SKY if light > 196 else 0x504C82)
    if b > r+4 and b >= g:
        return '+=-10', 0x494F79
    if light >= 243 and b > 235:
        return ':-=/~', 0x386589
    if light > 229 and r-g < 13:
        return '           .    ', GROUND
    if light > 205:
        return '.--: ', 0x394063
    return 'x10=+', 0x685481


def suit_bounds(raw, index, W, H):
    # The yellow pajamas delimit the subject, even in the two-dancer shots.
    edges = []
    for y in range(H):
        k = (index*H+y)*W*3
        line = raw[k:k+W*3]
        suit = [x for x,(r,g,b) in enumerate(zip(line[::3],line[1::3],line[2::3]))
                if r > 164 and r >= g and r-b > 53 and g-b > 24]
        edges.append((suit[0]-2,suit[-1]+2) if suit else (W,-1))
    bounds = []
    for y in range(H):
        nearby = edges[max(0,y-1):y+2]
        bounds.append((min(a for a,b in nearby), max(b for a,b in nearby)))
    return bounds


def code_frame(scene, raw, index, w, h, theme):
    W, H = scene.width, scene.height
    start, top, left, right = scene.audience
    base = index*W*H*3
    close = scene.close_up[0] <= index < scene.close_up[1]
    bounds = suit_bounds(raw, index, W, H)
    result = []
    columns = spans(W,w)
    for y, ys in enumerate(spans(H,h)):
        row = []
        for x, xs in enumerate(columns):
            sx, sy = xs.start, ys.start
            focus = bounds[sy][0] <= sx <= bounds[sy][1]
            crowd = index >= start and sy >= top and left <= sx < right
            k = base + 3*(sy*W+sx)
            rgb = raw[k:k+3]
            if len(xs)*len(ys) > 1:
                # Thin strokes such as eyes and paws must survive downsampling.
                pixels = [raw[o:o+3] for yy in ys for xx in xs
                          for o in (base+3*(yy*W+xx),)]
                darkest = min(pixels, key=sum)
                if sum(darkest) < 387:
                    rgb = darkest
                else:
                    rgb = tuple(sum(c)//len(pixels) for c in zip(*pixels))
            chars, color = material(*rgb, close, focus, crowd)
            seed = (x*337 + y*139 + (x*y*17)%97) % 509
            ch = chars[seed % len(chars)]
            if chars == BITS:
                ch = BITS[(seed+index//4)%2]
            if not focus and color in (SKY, GROUND, ROSE) and (x*43%101) < 21:
                tail = (index//2 + (x*73)%53 - y) % (h+17)
                if tail < 6:
                    ch = '01'[(seed+index//7)%2]
                    color = (0x5FD5D4 if tail == 0 else 0x236C78) if not close else (
                        0xED95D9 if tail == 0 else 0x9C518F)
            row.append((ch, tint(color,theme)))
        result.append(row)
    return result


@lru_cache(maxsize=256)
def foreground(color):
    return ESC + '38;2;%d;%d;%dm' % (color >> 16, (color >> 8) & 255, color & 255)


def render(scene, raw, index, width, height, theme):
    background = ESC + '48;2;%d;%d;%dm' % (BG >> 16, (BG >> 8) & 255, BG & 255)
    for row in code_frame(scene, raw, index, width, height, theme):
        parts = [background]
        previous = None
        for char, color in row:
            if char != ' ' and color != previous:
                parts.append(foreground(color))
                previous = color
            parts.append(char)
        parts.append(RESET)
        yield ''.join(parts)
