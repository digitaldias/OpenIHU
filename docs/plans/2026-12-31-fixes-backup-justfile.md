# Plan: host fixes, backup design, justfile

One branch each, all from `main`, local until asked to push.

- [x] `fix/unpack-path-escape`: `sdk/tools/ihu-vbf.py unpack` refuses unsafe block names before writing anything.
      Check: tests for `../`, absolute, backslash, symlink, bad zip member, normal round trip.
- [x] `fix/no-overwrite`: `vbf_tool.py pack`, `patch_app.py`, `patch_os.py` refuse an output that is an input file
      (also by symlink, hard link or different letter case). Check: tests with made-up VBF files.
- [x] `docs/backup-design`: backup and restore design, from the dump tools' sources. Document only.
- [x] `build/mac-justfile`: build and test the samples on macOS; make a USB stick that holds only the VBF.
      Check: every recipe run, or listed as not run. No real disk is erased.

Rules: no Volvo files or unit data in the repo. The two new-path samples' emulator tests are the simulator for now.

## Results, 2026-12-31

- Tests: 5 + 5 + 4 pass, also with all four branches merged in a throwaway copy.
- `dim-custom-image`: builds, all emulator stories pass.
- `internet-requests`: builds, 15 of 19 stories pass. The 4 that call the public test server get a Cloudflare 403.
- USB recipe: tested on image files and an attached virtual disk. **Not run on a physical stick**, so `sudo` and
  macOS auto-mount on real hardware are untested.
