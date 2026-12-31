# Backup and fallback design for the SPA IHU

2026-12-31. Design only: nothing here has been built or run on a unit.
Labels: **source** = read in the tool's code · **reported** = its authors say so · **unknown**.

## The answer in three lines

1. An app install can be rolled back (uninstall). The unit's version record stays bumped.
2. A full storage copy is possible on 3.0 and 3.2, as a safety record. **Nothing restores it.**
3. The only restore after flashing is matching stock VBFs, or a workshop. So do not flash without one.

## Layers

| Layer | Protects against | Restores? | When |
|---|---|---|---|
| L0 Records | not knowing what was there | no | before anything |
| L1 App rollback | a bad or unwanted app | yes, by uninstall (reported, 3.2) | per install |
| L2 Storage dump | losing data; having nothing to compare with | **no route** | before flashing |
| L3 Stock VBFs + flash tool | a bad firmware flash | yes, if the unit still enters programming mode (unknown) | required for flashing |
| L4 Workshop, VIDA | everything else | Volvo's software, not your copy; unknown for a dead unit | last resort |

```mermaid
flowchart TD
    L0["L0: write down generation, part numbers, versions"] --> Q{"What will change?"}
    Q -- "add an app" --> L1["L1: keep the VBF; know how to uninstall"]
    Q -- "flash firmware" --> G{"Stock VBFs and a tested flash tool?"}
    G -- no --> STOP["Do not flash"]
    G -- yes --> L2["L2: dump storage, verify on the Mac"] --> F["Flash app and OS as a pair"]
```

## L0: records (no change to the car)

One text file per unit, kept off the public repo: generation, HW and software part numbers, build week,
installed app list and versions, and a workshop's answer to "can you reload this IHU, and what does it cost".
Identify the generation with [the part number list](https://github.com/daifuku-labs/sensus-ihu-part-numbers).

## L1: rolling back an app install

What an install touches:

| Path | Content | Undone by uninstall |
|---|---|---|
| `\HDD3\Qt\0x<ID>\` | app and its `data` | yes, including `data` ([source: QtArbiter notes](https://github.com/aaayd/SPAppstore/blob/main/docs/qtarbiter.md#removing)) |
| `\SD\Qt\APPICON`, `\SD\Qt\OTAICON` | icons (deployment VBFs) | unknown |
| `\SD\PartNumber\PartNumber3.bin` | version letters of the borrowed part | **no** ([reported](https://github.com/madboydwg/vbf-usb-pack)) |

Consequences:

- A new app ID has no earlier files, so there is nothing to save. Rollback is uninstall.
- Updating an existing app overwrites it. Keep the previous VBF; reinstall it under **higher** version letters.
- A package can land in an unexpected folder (one report: `\HDD3\_Qt\`) and then not show in the app list.
  Uninstall cannot remove that.
- **Any capture stored in an app's `data` is deleted when the app is uninstalled.** Copy it to USB first.

## L2: storage dump

Do not write a new dumper first. Use an existing one and add the checking on the Mac.

| Unit | Tool | Review | Notes |
|---|---|---|---|
| 3.2 | [ihu-emmc-dump](https://github.com/elliotnash/ihu-emmc-dump), MIT | **source**: disk and flash handles are read-only, IOCTLs are allow-listed, output is refused outside `\UH*` (USB), no service | the preferred one |
| 3.0 | [sensus-capture](https://github.com/sls13n/sensus-capture), MIT | partly: its storage readers come from `sensus-dump`, which is **not public**, so they cannot be reviewed | writes about 7 GB to the unit's `\HDD3` first, replacing any earlier capture |
| 3.1 | none | | refuse; do not try a tool made for another generation |

Coverage: eMMC user area on both; on 3.0 also NOR flash (reported); on 3.2 the NOR boot window, the
backup-data shadow and its keys. Not covered on 3.2: rest of NOR, eMMC boot partitions, the hard disk.

**The bootstrap problem.** The dump tool is itself an install, so L2 cannot capture the untouched unit.
It adds one app and bumps one version record. Install it first, alone, before any other change.

Before using the 3.2 tool:

- Build it from source; do not use the VBFs committed in its repo.
- It carries an older copy of `ihu-vbf.py` with the path escape fixed here. Do not unpack unknown VBFs with it.

**Verification on the Mac** (to build, testable without a car):

1. Every part present, sizes and CRC32 match the manifest.
2. Unreadable sectors reported as **partial**, never as success. One run zeroed 16386 sectors.
3. SHA-256 of every file written to a new manifest, checked again after copying.
4. Refuse to overwrite an earlier backup.

Stick: exFAT or FAT32 as the tool requires, with about 7 GB free.

## L3: stock VBFs

- The restore the repo describes: reflash `32141790` and `32141792` (3.0 numbers) together.
- **Where to get them is unsolved.** The repo names no source. They are Volvo's: never commit or share them.
- Rebuilding a VBF from an L2 dump is a **hypothesis**. The containers are similar (frame tables), but headers,
  addresses and any signature check are unknown. Not something to rely on.
- Whether a 3.2 accepts reflashed parts at all is unknown.

No eMMC or NOR write path is part of this design.

## Privacy

A dump holds phone pairings, profiles, locations and Volvo firmware. Keep it on an encrypted disk, outside any
repository. Ignore `*.vbf` and dump folders in git, because the fork is public.

## Gates before flashing

All must be true:

1. Generation identified, and it is one the patch supports (3.0 for CarPlay).
2. Matching stock VBFs for this car in hand, checksums verified.
3. A flash tool that has flashed this generation.
4. A workshop has confirmed it can reload the unit, or you accept losing it.
5. L2 dump taken and verified.
6. Stable power on the car.

## What a simulator can prove

| Simulator | Runs | Proves | Does not prove |
|---|---|---|---|
| `sdk/samples/*/tests/emulate.py` (Unicorn) | the built `.exe` | program logic against stand-ins | anything about the unit's drivers |
| [ihu-sim](https://github.com/elliotnash/ihu-emmc-dump/tree/main/test/sim) (Unicorn, window) | native apps, clickable | UI and file flow | storage access |
| [aoihu CE7 VM](https://github.com/venraij/aoihu/tree/main/emulation) | apps on a real CE kernel | loader and OS behaviour | the IHU's storage, HMI; needs a CE7 product key and an x86 build VM |
| `sdk/emu` | needs the unpublished kit and your firmware | | |

None proves that a dump reads real storage, or that anything can be restored.

## Next steps, in order

1. Mac-side dump verifier (no car needed).
2. L0 record for a real car, once there is one.
3. Answer the two unknowns that decide whether flashing is ever safe: a source of stock VBFs, and whether a
   workshop can revive a unit that fails to boot.
