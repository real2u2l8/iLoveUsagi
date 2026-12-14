"""ANSI formatting and shared pixel sampling."""

from functools import lru_cache

ESC = '\033['
RESET = ESC+'0m'


@lru_cache(maxsize=16)
def spans(n, size):
    return [range(i*n//size, max(i*n//size+1, (i+1)*n//size))
            for i in range(size)]
