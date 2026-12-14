"""Original color-block and monochrome modes."""

from functools import lru_cache

from .common import ESC, RESET, spans


@lru_cache(maxsize=65536)
def style(r,g,b,mode):
    light = (3*r+6*g+b)//10
    if light < 155:
        level = max(0, light-65)
        color = (48+level, 32+level, 51+level)
        symbol = '@' if light < 95 else '#'
    else:
        color = tuple(max(0,min(255,round((v*1.16-37)/6)*6)) for v in (r,g,b))
        if r>g+30 and b>g:
            symbol = '/'
        elif g>r+20 and g>b+15:
            symbol = '+'
        else:
            symbol = '*+=-:. '[min(6,(light-155)//15)]
    if mode=='mono':
        return '',symbol
    if mode=='ascii':
        ink = (255,218,153) if light<155 else tuple(int(c*.52) for c in color)
        return ESC+'38;2;%d;%d;%dm'%ink,symbol
    # Keep ASCII texture close in tone to its backing color.
    fg = tuple(int(c*.87) for c in color)
    if light<155 or symbol==' ':
        fg, symbol = color,' '
    return ESC+'48;2;%d;%d;%d;38;2;%d;%d;%dm'%(color+fg),symbol


def render(scene, raw, index, w, h, mode):
    W, H = scene.width, scene.height
    base = index*W*H*3
    xs = spans(W,w)
    lines = []
    for ys in spans(H,h):
        row = []
        prev = None
        for xx in xs:
            if len(xx)==len(ys)==1:
                off = base+3*(ys.start*W+xx.start)
                rgb = raw[off:off+3]
            else:
                pixels = [raw[k:k+3] for y in ys for x in xx
                          for k in (base+3*(y*W+x),)]
                darkest = min(pixels,key=sum)
                weight = len(pixels) if sum(darkest)<405 else 0
                rgb = tuple((sum(channel)+d*weight)//(len(pixels)+weight)
                            for channel,d in zip(zip(*pixels),darkest))
            code,ch = style(*rgb,mode)
            if code!=prev:
                row.append(code)
                prev = code
            row.append(ch)
        lines.append(''.join(row)+RESET)
    return lines
