"""Play one scene or a playlist without changing the stored frame timing."""

import os
import shutil
import sys
import time
from contextlib import contextmanager

from . import classic, render
from .common import ESC, RESET


@contextmanager
def terminal():
    restore = None
    if os.name == "nt":
        import ctypes as ct

        kernel = ct.windll.kernel32
        kernel.GetStdHandle.restype = ct.c_void_p
        handle = ct.c_void_p(kernel.GetStdHandle(-11))
        old = ct.c_ulong()
        if kernel.GetConsoleMode(handle, ct.byref(old)):
            if kernel.SetConsoleMode(handle, old.value | 4):
                restore = lambda: kernel.SetConsoleMode(handle, old.value)
    elif sys.stdin and sys.stdin.isatty():
        import termios
        import tty

        fd = sys.stdin.fileno()
        state = termios.tcgetattr(fd)
        tty.setcbreak(fd)
        restore = lambda: termios.tcsetattr(fd, termios.TCSADRAIN, state)
    try:
        sys.stdout.write(ESC + "?1049h" + ESC + "?25l")
        yield
    finally:
        try:
            sys.stdout.write(RESET + ESC + "?25h" + ESC + "?1049l")
            sys.stdout.flush()
        finally:
            if restore:
                restore()


def read_key():
    if not sys.stdin or not sys.stdin.isatty():
        return ""
    if os.name == "nt":
        import msvcrt

        if not msvcrt.kbhit():
            return ""
        key = msvcrt.getwch()
        if key in ("\0", "\xe0"):
            msvcrt.getwch()
            return ""
        return key.lower()
    import select

    if select.select([sys.stdin], [], [], 0)[0]:
        return os.read(sys.stdin.fileno(), 1).decode("ascii", errors="ignore").lower()
    return ""


def draw(scene, raw, index, size, width, mode, theme):
    cols, rows = size
    ratio = scene.width / scene.height
    w = max(1, min(width or scene.width, cols - 1, round(rows * ratio)))
    h = max(1, min(rows, round(w / ratio)))
    left, top = (cols - w) // 2 + 1, (rows - h) // 2 + 1
    if mode == "code":
        lines = render.render(scene, raw, index, w, h, theme)
    else:
        lines = classic.render(scene, raw, index, w, h, mode)
    return "".join(f"{ESC}{top+y};{left}H{line}" for y, line in enumerate(lines))


def play(playlist, *, mode="code", theme="neon", speed=1, width=None, once=False):
    position = index = 0
    scene = playlist[position]
    raw = scene.load()
    cache = {}
    size = None
    paused = False
    with terminal():
        deadline = time.perf_counter()
        while True:
            # Only cache the current scene and terminal dimensions.
            current = shutil.get_terminal_size((100, 32))
            if size != current:
                size = current
                cache.clear()
                sys.stdout.write(RESET + ESC + "2J")
            if index not in cache:
                cache[index] = draw(scene, raw, index, size, width, mode, theme)
            sys.stdout.write(cache[index])
            sys.stdout.flush()
            deadline += scene.delays[index] / 1000 / speed
            while True:
                key = read_key()
                if key in ("q", "\x03"):
                    return
                if key == " ":
                    paused = not paused
                    deadline = time.perf_counter()
                if key == "c" and mode == "code":
                    themes = render.THEMES
                    theme = themes[(themes.index(theme) + 1) % len(themes)]
                    cache.clear()
                    if paused:
                        break
                if key == "n":
                    paused = False
                    index = len(scene.delays) - 1
                    deadline = time.perf_counter()
                    break
                if paused:
                    if size != shutil.get_terminal_size((100, 32)):
                        break
                    time.sleep(0.04)
                    continue
                remaining = deadline - time.perf_counter()
                if remaining <= 0:
                    break
                time.sleep(min(0.04, remaining))
            if paused:
                continue
            index += 1
            if index == len(scene.delays):
                index = 0
                position = (position + 1) % len(playlist)
                if once and position == 0:
                    return
                if len(playlist) > 1:
                    scene = playlist[position]
                    raw = scene.load()
                    size = None
            deadline = max(deadline, time.perf_counter() - 0.005)
