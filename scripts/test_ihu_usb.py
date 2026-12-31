"""python3 -m unittest discover -s scripts   (needs mtools; works on image files only, never on a disk)"""
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True
import ihu_usb

USB = dict(WholeDisk=True, VirtualOrPhysical="Physical", Internal=False, RemovableMedia=True, TotalSize=16 * 10**9)


class Refusals(unittest.TestCase):
    def test_a_stick_is_allowed(self):
        self.assertIsNone(ihu_usb.refusal(USB))

    def test_refused(self):
        for change in ({"WholeDisk": False}, {"Internal": True}, {"RemovableMedia": False},
                       {"VirtualOrPhysical": "Virtual"}, {"TotalSize": 10**12}):
            with self.subTest(change=change):
                self.assertIsNotNone(ihu_usb.refusal(dict(USB, **change)))

    def test_unknown_disk_counts_as_internal(self):
        self.assertIsNotNone(ihu_usb.refusal(dict(WholeDisk=True)))


class Stick(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.vbf = os.path.join(tmp.name, "App_v1.0.0.vbf")
        with open(self.vbf, "wb") as f:
            f.write(b"vbf_version = 2.5;\r\n" + os.urandom(3 * 10**6))
        self.image = os.path.join(tmp.name, "stick.img")
        self.size = 1 << 30
        with open(self.image, "wb") as f:
            f.write(b"\xff" * 4096)                      # leftovers of an earlier use
            f.truncate(self.size)

    def test_holds_exactly_the_vbf(self):
        ihu_usb.make_stick(self.image, self.size, self.vbf)
        ihu_usb.check("%s@@%d" % (self.image, ihu_usb.START * ihu_usb.SECTOR), self.vbf)
        with open(self.image, "rb") as f:
            head = f.read(512)
        self.assertEqual(head[510:], b"\x55\xaa")
        self.assertEqual(head[450], 0x0C)


if __name__ == "__main__":
    unittest.main()
