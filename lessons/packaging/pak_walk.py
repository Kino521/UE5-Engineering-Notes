"""第 125–129 课的教学模型。只使用内存，不解析 UE Pak。运行 python pak_walk.py"""
from io import BytesIO
import json
import unittest


def build(files):
    body = bytearray()
    table = {}
    for name, data in files.items():
        table[name] = [len(body), len(data)]
        body.extend(data)
    index = json.dumps(table, separators=(",", ":")).encode("ascii")
    return bytes(body) + index + len(index).to_bytes(4, "little")


def parse(blob):
    if len(blob) < 4:
        raise ValueError("missing footer")
    pos = len(blob) - 4 - int.from_bytes(blob[-4:], "little")
    if pos < 0:
        raise ValueError("index outside file")
    index = json.loads(blob[pos:-4])
    for offset, size in index.values():
        if not (0 <= offset <= pos and 0 <= size <= pos - offset):
            raise ValueError("entry outside body")
    return index


class View:
    def __init__(self):
        self.sources = []

    def mount(self, blob, root, order):
        index = parse(blob)  # 先解析，失败时不发布
        self.sources.append((order, root, index, blob))
        self.sources.sort(key=lambda row: row[0], reverse=True)

    def open(self, path):
        for order, root, index, blob in self.sources:
            if path.startswith(root) and path[len(root):] in index:
                start, size = index[path[len(root):]]
                # 为教学复制一段，真实引擎不能为每次打开复制整个大文件。
                return BytesIO(blob[start:start + size])
        raise FileNotFoundError(path)


def blocks(offset, size, block=64 * 1024):
    if offset < 0 or size < 0 or block <= 0:
        raise ValueError("bad range")
    return 0 if size == 0 else (offset + size - 1) // block - offset // block + 1


class Lab(unittest.TestCase):
    def setUp(self):
        self.base = build({"Hero.bin": b"ABCDEF", "UI/Version.txt": b"Version=1",
                           "Login.bin": b"BEEP"})
        self.patch = build({"UI/Version.txt": b"Version=2"})
        self.path = "Content/UI/Version.txt"
        self.view = View()
        self.view.mount(self.base, "Content/", 10)

    def test_125_cursors(self):
        first = self.view.open(self.path)
        second = self.view.open(self.path)
        first.seek(8)
        self.assertEqual((first.read(2), second.read(1)), (b"1", b"V"))

    def test_126_find(self):
        self.assertEqual(parse(self.base)["UI/Version.txt"], [6, 9])

    def test_127_partial(self):
        with self.assertRaises(ValueError):
            self.view.mount(b"ABCDEFVersion=2BEEP", "Content/", 100)
        self.assertEqual(len(self.view.sources), 1)

    def test_128_path(self):
        self.view.mount(self.patch, "Content/UI/", 100)
        self.assertEqual(self.view.open(self.path).read(), b"Version=1")

    def test_128_order_and_134_lifetime(self):
        old = self.view.open(self.path)
        self.view.mount(self.patch, "Content/", 100)
        self.assertEqual(self.view.open(self.path).read(), b"Version=2")
        self.assertEqual(old.read(), b"Version=1")

    def test_129_boundary(self):
        self.assertEqual([blocks(k*1024, 4096) for k in (60, 61)], [1, 2])
        self.assertEqual(blocks(65536, 0), 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
