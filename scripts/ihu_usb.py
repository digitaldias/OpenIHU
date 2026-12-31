#!/usr/bin/env python3
"""Make a USB stick on a Mac that holds one VBF and nothing else.

  python3 scripts/ihu_usb.py list
  sudo python3 scripts/ihu_usb.py write <file.vbf> <diskN>

macOS writes hidden files (._*, .fseventsd) to every volume it mounts, and they can make the car refuse the
stick. So the stick is never mounted: the FAT32 file system is made and filled with mtools on the unmounted
device, and the partition table is written last, so that there is nothing to mount before the stick is done.
Needs `brew install mtools`. ERASES THE WHOLE DISK."""
import argparse
import hashlib
import os
import plistlib
import struct
import subprocess
import sys
import tempfile

SECTOR = 512
START = 2048                      # first sector of the partition (1 MiB)
END_SPARE = 2048                  # left free at the end: a leftover GPT backup there is wiped
MAX_BYTES = 128 * 10**9           # larger is more likely a backup drive than a stick
ENV = dict(os.environ, MTOOLS_SKIP_CHECK="1", LC_ALL="en_US.UTF-8")


def run(*cmd):
    return subprocess.run(cmd, check=True, capture_output=True, env=ENV).stdout


def disk_info(disk):
    return plistlib.loads(run("diskutil", "info", "-plist", disk))


def refusal(info, max_bytes=MAX_BYTES, allow_image=False):
    """why this disk must not be erased, or None"""
    virtual = info.get("VirtualOrPhysical") == "Virtual"
    if not info.get("WholeDisk"):
        return "not a whole disk (use diskN, not diskNsM)"
    if virtual and not allow_image:
        return "a disk image or synthesized disk"
    why = None if virtual else physical_refusal(info)
    if why:
        return why
    if info.get("TotalSize", 0) > max_bytes:
        return "larger than %d GB (see --max-gb)" % (max_bytes // 10**9)
    return None


def physical_refusal(info):
    if info.get("Internal", True):
        return "an internal disk"
    if not (info.get("RemovableMedia") or info.get("Ejectable")):
        return "not removable or ejectable"
    return None


def volumes(disk):
    listed = plistlib.loads(run("diskutil", "list", "-plist", disk))["AllDisksAndPartitions"]
    parts = [p for d in listed for p in d.get("Partitions", []) + d.get("APFSVolumes", [])]
    return ", ".join(p.get("VolumeName") or p.get("Content", "?") for p in parts) or "no volumes"


def describe(info):
    disk = info["DeviceIdentifier"]
    return "%-7s %7.1f GB  %-28s %s" % (disk, info["TotalSize"] / 1e9, info.get("MediaName", "?"), volumes(disk))


def mbr(sectors):
    entry = struct.pack("<B3sB3sII", 0, b"\xfe\xff\xff", 0x0C, b"\xfe\xff\xff", START, sectors)
    return b"\0" * 446 + entry + b"\0" * 48 + b"\x55\xaa"


def put(device, at, data):
    with open(device, "r+b", buffering=0) as f:
        f.seek(at)
        f.write(data)
        os.fsync(f.fileno())


def make_stick(device, size, vbf):
    """device: a block device or an image file of `size` bytes"""
    sectors = size // SECTOR - START - END_SPARE
    volume = "%s@@%d" % (device, START * SECTOR)
    name = os.path.basename(vbf)
    put(device, 0, b"\0" * START * SECTOR)                                  # no partition table while working
    put(device, (size // SECTOR - END_SPARE) * SECTOR, b"\0" * END_SPARE * SECTOR)
    run("mformat", "-i", volume, "-F", "-T", str(sectors), "-h", "255", "-s", "63", "-H", str(START), "::")
    run("mcopy", "-i", volume, vbf, "::/" + name)
    check(volume, vbf)
    put(device, 0, mbr(sectors))


def check(volume, vbf):
    """the volume holds exactly this file"""
    found = run("mdir", "-a", "-b", "-i", volume, "::/").decode().split()
    if found != ["::/" + os.path.basename(vbf)]:
        sys.exit("unexpected files on the stick: %s" % found)
    with tempfile.TemporaryDirectory() as tmp:
        back = os.path.join(tmp, "back")
        run("mcopy", "-i", volume, found[0], back)
        if digest(back) != digest(vbf):
            sys.exit("the file on the stick differs from " + vbf)


def digest(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def hidden_or_spaced(name):
    return name.startswith(".") or " " in name


def check_vbf(path):
    name = os.path.basename(path)
    if not name.lower().endswith(".vbf") or hidden_or_spaced(name):
        sys.exit("expected a .vbf file without spaces in its name, not " + name)
    with open(path, "rb") as f:
        if not f.read(11) == b"vbf_version":
            sys.exit(path + " does not start like a VBF file")


def cmd_list(_):
    found = plistlib.loads(run("diskutil", "list", "-plist", "external", "physical"))["WholeDisks"]
    for disk in found:
        info = disk_info(disk)
        why = refusal(info)
        print(describe(info) + ("   [refused: %s]" % why if why else ""))
    if not found:
        print("no external disks")


def cmd_write(o):
    check_vbf(o.vbf)
    info = disk_info(o.disk)
    disk = info["DeviceIdentifier"]
    why = refusal(info, o.max_gb * 10**9, o.allow_image)
    if why:
        sys.exit("refusing %s: %s" % (disk, why))
    device = "/dev/" + disk
    if not os.access(device, os.W_OK):
        sys.exit("no write access to %s: run with sudo" % device)
    print(describe(info))
    if input("EVERYTHING on it will be erased. Type %s to continue: " % disk).strip() != disk:
        sys.exit("nothing was changed")
    run("diskutil", "unmountDisk", disk)
    make_stick(device, info["TotalSize"], o.vbf)
    subprocess.run(["diskutil", "eject", disk], check=True)
    print("done: %s holds only %s  (sha256 %s). Unplug it without opening it on the Mac." %
          (disk, os.path.basename(o.vbf), digest(o.vbf)))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(required=True)
    sub.add_parser("list", help="external disks").set_defaults(run=cmd_list)
    w = sub.add_parser("write", help="erase a stick and put one VBF on it")
    w.add_argument("vbf")
    w.add_argument("disk")
    w.add_argument("--max-gb", type=int, default=MAX_BYTES // 10**9)
    w.add_argument("--allow-image", action="store_true", help="for tests: allow an attached disk image")
    w.set_defaults(run=cmd_write)
    o = ap.parse_args()
    o.run(o)


if __name__ == "__main__":
    main()
