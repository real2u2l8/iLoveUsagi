"""Discover data-only scene folders and load RGB frames on demand."""

import json
import re
import zlib
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "scenes"
SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
MAX_BYTES = 64 * 1024 * 1024


@dataclass(frozen=True)
class Scene:
    folder: Path
    title: str
    width: int
    height: int
    delays: tuple[int, ...]
    close_up: tuple[int, int] = (0, 0)
    audience: tuple[int, int, int, int] = (0, 0, 0, 0)

    @property
    def slug(self):
        return self.folder.name

    @property
    def size(self):
        return self.width * self.height * len(self.delays) * 3

    def load(self):
        path = self.folder / "frames.rgb.zlib"
        if path.stat().st_size > MAX_BYTES + 65536:
            raise ValueError(f"{path} exceeds the scene limit")
        decoder = zlib.decompressobj()
        try:
            frames = decoder.decompress(path.read_bytes(), self.size + 1)
        except zlib.error as exc:
            raise ValueError(f"{path} is not valid zlib data") from exc
        if len(frames) != self.size or not decoder.eof or decoder.unused_data:
            raise ValueError(f"{path} does not match scene.json")
        return frames


def read_scene(folder):
    path = folder / "scene.json"
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(data, dict) or not SLUG.fullmatch(folder.name):
        raise ValueError(f"Invalid scene folder or manifest: {path}")
    title = data.get("title")
    w, h = data.get("width"), data.get("height")
    delays = data.get("delays_ms")
    close = data.get("close_up", [0, 0])
    audience = data.get("audience", [0, 0, 0, 0])
    if not isinstance(title, str) or not title.strip() or not title.isprintable():
        raise ValueError(f"Invalid title in {path}")
    if not all(type(n) is int and 1 <= n <= 1024 for n in (w, h)):
        raise ValueError(f"Invalid dimensions in {path}")
    if not (isinstance(delays, list) and delays and
            all(type(ms) is int and 1 <= ms <= 60000 for ms in delays)):
        raise ValueError(f"Invalid delays_ms in {path}")
    for values, count in ((close, 2), (audience, 4)):
        if not (isinstance(values, list) and len(values) == count
                and all(type(n) is int for n in values)):
            raise ValueError(f"Invalid color hints in {path}")
    start, y, left, right = audience
    if not (0 <= close[0] <= close[1] <= len(delays) and 0 <= start <= len(delays)
            and 0 <= y <= h and 0 <= left <= right <= w):
        raise ValueError(f"Color hints out of range in {path}")
    scene = Scene(folder, title, w, h, tuple(delays), tuple(close), tuple(audience))
    if scene.size > MAX_BYTES:
        raise ValueError(f"{path} exceeds 64 MiB of RGB data")
    return scene


def discover(root=ROOT):
    return {p.parent.name: read_scene(p.parent) for p in sorted(root.glob("*/scene.json"))}
