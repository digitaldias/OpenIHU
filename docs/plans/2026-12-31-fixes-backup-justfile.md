# Plan: host fixes, backup design, justfile

One branch each, all from `main`, local until asked to push.

- [ ] `fix/unpack-path-escape`: `sdk/tools/ihu-vbf.py unpack` refuses unsafe block names before writing anything.
      Check: tests for `../`, absolute, backslash, symlink, bad zip member, normal round trip.
- [ ] `fix/no-overwrite`: `vbf_tool.py pack`, `patch_app.py`, `patch_os.py` refuse an output that is an input file
      (also by symlink, hard link or different letter case). Check: tests with made-up VBF files.
- [ ] `docs/backup-design`: backup and restore design, from the dump tools' sources. Document only.
- [ ] `build/mac-justfile`: build and test the samples on macOS; make a USB stick that holds only the VBF.
      Check: every recipe run, or listed as not run. No real disk is erased.

Rules: no Volvo files or unit data in the repo. The two new-path samples' emulator tests are the simulator for now.
