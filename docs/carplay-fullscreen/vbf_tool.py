#!/usr/bin/env python3
"""vbf_tool.py - unpack / repack VBF software parts of the old v3.0 Volvo SPA IHU (pure Python 3).

  python vbf_tool.py info   <part.vbf>
  python vbf_tool.py unpack <part.vbf> <dir>          blockN.bin (decoded), and for the OS part (32141792)
                                                      also nk.bin = the Windows CE ROM image from block 1
  python vbf_tool.py pack   <stock part.vbf> <dir> <out.vbf>
                                                      re-encode each blockN.bin that differs from the stock
                                                      block (same length), fix CRC16s and file_checksum.
                                                      For the OS part, an edited nk.bin is folded back into
                                                      block 1 first (changed LZ4 frames only).

Use this to look around or to make your own edits; patch_app.py / patch_os.py do the CarPlay edits for you.
Edits must keep every length the same (patch bytes in place, don't insert or delete).
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ihulib as L


def load(p):
    hdr, blocks = L.vbf_parse(open(p, 'rb').read())
    return hdr, blocks


def is_os_rom(part, i):
    """the block that holds nk.bin"""
    return part == '32141792' and i == 1


def info(hdr, blocks, part):
    print(f'sw_part_number {part}, data_format {L.vbf_header_field(hdr, "data_format_identifier")}, '
          f'file_checksum {L.vbf_file_checksum(hdr):#010x}')
    for i, (a, d, c) in enumerate(blocks):
        print(f'block {i}: addr {a:#010x} compressed {len(d):#x} crc16 {c:#06x}')


def unpack(blocks, part, out):
    os.makedirs(out, exist_ok=True)
    for i, (_, d, c) in enumerate(blocks):
        dec, _, _ = L.lzss_decode(d)
        if L.crc16(dec) != c: sys.exit(f'block {i}: CRC16 mismatch')
        open(os.path.join(out, f'block{i}.bin'), 'wb').write(dec)
        print(f'block{i}.bin  {len(dec):#x} bytes')
        if is_os_rom(part, i): unpack_nk(dec, out)


def unpack_nk(dec, out):
    frames, nk = L.frames_parse(dec)
    open(os.path.join(out, 'nk.bin'), 'wb').write(nk)
    print(f'nk.bin      {len(nk):#x} bytes ({len(frames)} LZ4 frames)')


def fold_nk(nkp, old, new):
    """block 1 with an edited nk.bin folded in, or `new` if nk.bin is unchanged"""
    frames, nk = L.frames_parse(old)
    nk2 = open(nkp, 'rb').read()
    if len(nk2) != len(nk): sys.exit('nk.bin length changed')
    if nk2 == bytes(nk): return new
    print('nk.bin changed: re-packing LZ4 frames')
    return L.frames_splice(old, frames, bytes(nk), nk2)


def pack_block(blk, i, part, src):
    """re-encode blk in place if its files in src differ from it"""
    comp = blk[1]
    p = os.path.join(src, f'block{i}.bin')
    nkp = os.path.join(src, 'nk.bin')
    use_nk = is_os_rom(part, i) and os.path.exists(nkp)
    if not (os.path.exists(p) or use_nk): return
    old, _, _ = L.lzss_decode(comp); old = bytes(old)
    new = open(p, 'rb').read() if os.path.exists(p) else old
    if use_nk: new = fold_nk(nkp, old, new)
    if new == old: return
    if len(new) != len(old): sys.exit(f'block{i}.bin length changed')
    print(f'block {i}: re-encoding')
    blk[1] = L.lzss_splice(comp, old, new); blk[2] = L.crc16(new)


def pack(hdr, blocks, src, outp):
    if os.path.lexists(outp): sys.exit(f'{outp} already exists: delete it or choose another name')
    part = L.vbf_header_field(hdr, 'sw_part_number')
    for i, blk in enumerate(blocks):
        pack_block(blk, i, part, src)
    out = L.vbf_build(hdr, blocks); L.vbf_parse(out)
    open(outp, 'xb').write(out); print('wrote', outp, len(out))


def main():
    if len(sys.argv) < 3: sys.exit(__doc__)
    cmd = sys.argv[1]
    hdr, blocks = load(sys.argv[2])
    part = L.vbf_header_field(hdr, 'sw_part_number')
    if cmd == 'info': info(hdr, blocks, part)
    elif cmd == 'unpack': unpack(blocks, part, sys.argv[3])
    elif cmd == 'pack': pack(hdr, blocks, sys.argv[3], sys.argv[4])
    else: sys.exit(__doc__)


if __name__ == '__main__':
    main()
