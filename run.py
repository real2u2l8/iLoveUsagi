"""Run an ASCII scene from the collection."""

import argparse
import math

from usagi.player import play
from usagi.render import THEMES
from usagi.scenes import discover


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Usagi ASCII Collection",
        epilog="Space pauses, C changes palette, N skips a scene, Q quits.",
    )
    selection = parser.add_mutually_exclusive_group()
    selection.add_argument("scene", nargs="?", help="folder name under scenes/")
    selection.add_argument("--list", action="store_true", help="list available scenes")
    selection.add_argument("--all", action="store_true", help="play in folder name order")
    parser.add_argument("--speed", type=float, default=1)
    parser.add_argument("--once", action="store_true", help="play the selection once")
    parser.add_argument("--width", type=int, help="maximum width in columns")
    parser.add_argument("--theme", choices=THEMES, default="neon")
    parser.add_argument("--classic", action="store_true", help="original color renderer")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--ascii", action="store_true", help="with --classic, use original ASCII")
    group.add_argument("--mono", action="store_true", help="original monochrome ASCII")
    args = parser.parse_args(argv)
    if not math.isfinite(args.speed) or args.speed <= 0:
        parser.error("--speed must be positive and finite")
    if args.width is not None and args.width < 10:
        parser.error("--width must be at least 10")
    try:
        scenes = discover()
        if args.list:
            for slug, scene in scenes.items():
                status = "" if (scene.folder / "frames.rgb.zlib").is_file() else " [missing frames]"
                print(f"{slug:<22} {scene.title} | {len(scene.delays)} frames | "
                      f"{sum(scene.delays)/1000:.2f}s{status}")
            return
        available = {k: s for k, s in scenes.items() if (s.folder / "frames.rgb.zlib").is_file()}
        if not available:
            parser.error("No playable scenes. Import a GIF with tools/import_gif.py.")
        if args.all:
            playlist = list(available.values())
        else:
            default = "pajama-party" if "pajama-party" in available else next(iter(available))
            slug = args.scene or default
            if slug not in available:
                parser.error(f"Unavailable scene: {slug}. Use --list to check the collection.")
            playlist = [available[slug]]
        mode = "code"
        if args.mono:
            mode = "mono"
        elif args.classic:
            mode = "ascii" if args.ascii else "clear"
        play(playlist, mode=mode, theme=args.theme, speed=args.speed,
             width=args.width, once=args.once)
    except KeyboardInterrupt:
        pass
    except (ValueError, OSError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
