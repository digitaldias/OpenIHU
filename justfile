# Build, test and put IHU apps on a USB stick, on a Mac. `just` lists the recipes.
venv := justfile_directory() / ".venv"
py := venv / "bin/python"
samples := "dim-custom-image internet-requests"

_default:
    @just --list

# Python environment with the compiler (zig) and the test packages, and mtools for the USB stick
setup:
    test -x "{{py}}" || python3 -m venv "{{venv}}"
    "{{venv}}/bin/pip" install --quiet ziglang "unicorn>=2" PySide6-Essentials pillow numpy
    command -v mcopy >/dev/null || HOMEBREW_NO_AUTO_UPDATE=1 brew install mtools

# build a sample's app folder (dim-custom-image or internet-requests)
build sample:
    cd "sdk/samples/{{sample}}" && "{{py}}" build.py package

# run a sample in the ARM emulator. internet-requests also calls the public jsonplaceholder.typicode.com
test sample: (build sample)
    cd "sdk/samples/{{sample}}" && "{{py}}" tests/emulate.py

# tests of the USB script (image files only)
test-usb:
    "{{py}}" -m unittest discover -s scripts

# make the car file. letters: two capitals the car has not seen for part 31667039, never AA or AB
vbf sample letters: (build sample)
    cd "sdk/samples/{{sample}}" && "{{py}}" build.py car {{letters}} && ls -l build/car/*.vbf

# external disks that can be made into a stick
usb-list:
    "{{py}}" scripts/ihu_usb.py list

# ERASE diskN and put only this VBF on it (asks for confirmation, needs sudo)
usb file disk:
    sudo "{{py}}" scripts/ihu_usb.py write "{{file}}" "{{disk}}"

# remove build output
clean:
    for s in {{samples}}; do rm -rf "sdk/samples/$s/build"; done
