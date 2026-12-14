import hashlib
import io
import json
from pathlib import Path
import re
import tempfile
import unittest
from unittest.mock import patch
import zlib

from usagi import player, render
from usagi.scenes import discover, read_scene


def sample(root, slug):
    folder = root / slug
    folder.mkdir()
    info = {"width": 12, "height": 3, "title": slug, "delays_ms": [30, 70]}
    (folder / "scene.json").write_text(json.dumps(info), encoding="utf-8")
    (folder / "frames.rgb.zlib").write_bytes(zlib.compress(bytes(range(216))))
    return read_scene(folder)


class CollectionTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.scene = sample(self.root, "second")

    def test_discovery(self):
        sample(self.root, "first")
        (self.root / "unrelated").mkdir()
        self.assertEqual(list(discover(self.root)), ["first", "second"])

    def test_corrupt_frame_data(self):
        path = self.scene.folder / "frames.rgb.zlib"
        for data in (b"bad", zlib.compress(bytes(215)), zlib.compress(bytes(217))):
            path.write_bytes(data)
            with self.assertRaises(ValueError):
                self.scene.load()

    def test_invalid_timing(self):
        path = self.scene.folder / "scene.json"
        info = json.loads(path.read_text(encoding="utf-8"))
        info["delays_ms"] = [0]
        path.write_text(json.dumps(info), encoding="utf-8")
        with self.assertRaises(ValueError):
            read_scene(self.scene.folder)

    def test_renderers(self):
        for mode in ("code", "ascii", "clear", "mono"):
            for theme in render.THEMES:
                frame = player.draw(self.scene, self.scene.load(), 0, (13, 3), None, mode, theme)
                visible = re.sub(r"\x1b\[[0-9;]*[mH]", "", frame)
                self.assertTrue(visible.isascii())
                self.assertEqual(len(visible), 36)

    def test_playlist_and_terminal_cleanup(self):
        other = sample(self.root, "other")
        with patch("sys.stdin", io.StringIO()), patch("sys.stdout", io.StringIO()) as output, \
                patch.object(player, "draw", wraps=player.draw) as draw:
            player.play([self.scene, other], once=True, speed=1000)
        order = [(c.args[0].slug, c.args[2]) for c in draw.call_args_list]
        self.assertEqual(order, [("second", 0), ("second", 1), ("other", 0), ("other", 1)])
        self.assertTrue(output.getvalue().endswith("\x1b[?25h\x1b[?1049l"))

    def test_pajama_party(self):
        scene = discover()["pajama-party"]
        self.assertEqual((len(scene.delays), sum(scene.delays)), (131, 8740))
        self.assertEqual(hashlib.sha256(bytes(scene.delays)).hexdigest(),
                         "d22670e30b83f8d93da2603d43dfccdea5f8192ca38eb9a91550a6c272c467b0")
        if (scene.folder / "frames.rgb.zlib").exists():
            self.assertEqual(hashlib.sha256(scene.load()).hexdigest(),
                             "1dfbd59b6e27122a443d73abf9c67b22d57d8218d334312dd44a8eb2cc4e373c")

    def test_import_gif(self):
        try:
            from PIL import Image
        except ImportError:
            self.skipTest("Optional Pillow dependency is not installed")
        from tools.import_gif import import_gif
        path = self.root / "sample.gif"
        red = Image.new("RGB", (32, 16), "red")
        blue = Image.new("RGB", (32, 16), "blue")
        red.save(path, save_all=True, append_images=[blue], duration=[70, 90])
        folder = import_gif(path, "extra", "Extra", 32, self.root)
        scene = read_scene(folder)
        self.assertEqual((scene.width, scene.height, scene.delays), (32, 8, (70, 90)))
        self.assertEqual(scene.load()[:3], b"\xff\x00\x00")
        with self.assertRaises(FileExistsError):
            import_gif(path, "extra", "Extra", 32, self.root)
        with self.assertRaises(ValueError):
            import_gif(path, "../extra", "Extra", 32, self.root)
