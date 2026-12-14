"""Add one local GIF as a new collection scene. Requires Pillow."""

import argparse
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import zlib

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from usagi.scenes import MAX_BYTES, ROOT, SLUG, read_scene


def import_gif(source, slug, title, width, root=ROOT):
    from PIL import Image, ImageSequence

    if not SLUG.fullmatch(slug):
        raise ValueError("Use a lowercase name such as morning-dance.")
    target = root / slug
    if target.exists():
        raise FileExistsError(f"Scene already exists: {target}")
    if not 10 <= width <= 512:
        raise ValueError("Choose a width between 10 and 512.")
    raw = bytearray()
    delays = []
    with Image.open(source, formats=["GIF"]) as gif:
        # A terminal character is roughly twice as tall as it is wide.
        height = max(1, round(width * gif.height / gif.width / 2))
        if height > 1024:
            raise ValueError("This GIF is too tall. Reduce --width.")
        for frame in ImageSequence.Iterator(gif):
            if len(raw) + width * height * 3 > MAX_BYTES:
                raise ValueError("Scene exceeds 64 MiB. Reduce --width or shorten the GIF.")
            rgba = frame.convert("RGBA")
            rgb = Image.new("RGB", rgba.size, (247, 245, 229))
            rgb.paste(rgba, mask=rgba.getchannel("A"))
            raw.extend(rgb.resize((width, height), Image.Resampling.LANCZOS).tobytes())
            delays.append(frame.info.get("duration") or 100)
    info = dict(title=title, width=width, height=height, delays_ms=delays)
    # Only publish the folder after a successful round-trip through the loader.
    root.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=root) as tmp:
        folder = Path(tmp) / slug
        folder.mkdir()
        (folder / "scene.json").write_text(
            json.dumps(info, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        (folder / "frames.rgb.zlib").write_bytes(zlib.compress(raw, 9))
        read_scene(folder).load()
        folder.rename(target)
    return target


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("slug", help="folder name, e.g. morning-dance")
    parser.add_argument("--title")
    parser.add_argument("--width", type=int, default=132)
    args = parser.parse_args()
    try:
        import_gif(args.source, args.slug, args.title or args.slug, args.width)
    except ImportError:
        parser.error("Install the importer dependency with python -m pip install -r requirements-tools.txt")
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
    print(f"Added scenes/{args.slug}. Run python run.py {args.slug}")


if __name__ == "__main__":
    main()
