"""The Intel Mac and macOS 13 build: which wheels, which binaries, which capture. Offline."""

import base64
import hashlib
import runpy
import struct
import sys
import types
from pathlib import Path

import pytest

from freefall.capture import backends
from freefall.capture.errors import CaptureError

ROOT = Path(__file__).resolve().parents[1]
X86, ARM = 0x01000007, 0x0100000C


@pytest.fixture(scope="module")
def dmg():
    return runpy.run_path(str(ROOT / "scripts" / "dmg_brain.py"))


def thin(cpu: int, major: int, minor: int = 0, old_command: bool = False) -> bytes:
    version = major << 16 | minor << 8
    if old_command:  # LC_VERSION_MIN_MACOSX
        command = struct.pack("<4I", 0x24, 16, version, version)
    else:  # LC_BUILD_VERSION for macOS
        command = struct.pack("<6I", 0x32, 24, 1, version, version, 0)
    return struct.pack("<8I", 0xFEEDFACF, cpu, 0, 6, 1, len(command), 0, 0) + command


def fat(*slices: tuple[int, bytes]) -> bytes:
    head, body, at = struct.pack(">2I", 0xCAFEBABE, len(slices)), b"", 8 + 20 * len(slices)
    for cpu, data in slices:
        head += struct.pack(">5I", cpu, 0, at + len(body), len(data), 0)
        body += data
    return head + body


def test_a_binary_s_oldest_macos_is_read_per_architecture(dmg):
    read = dmg["macho_targets"]
    assert read(thin(X86, 13)) == {"x86_64": (13, 0)}
    assert read(thin(X86, 10, 13, old_command=True)) == {"x86_64": (10, 13)}
    assert read(fat((X86, thin(X86, 10, 13)), (ARM, thin(ARM, 14)))) == {"x86_64": (10, 13), "arm64": (14, 0)}


def test_a_binary_for_a_newer_macos_or_the_other_chip_fails_the_build(dmg, tmp_path):
    (tmp_path / "ok.so").write_bytes(fat((X86, thin(X86, 10, 13)), (ARM, thin(ARM, 14))))
    assert dmg["target_problems"](tmp_path, "x86_64", (13, 0)) == []
    (tmp_path / "new.so").write_bytes(thin(X86, 14))
    (tmp_path / "arm.so").write_bytes(thin(ARM, 11))
    assert dmg["target_problems"](tmp_path, "x86_64", (13, 0)) == [
        "arm.so: no x86_64 code (arm64)",
        "new.so: needs macOS 14.0",
    ]


def test_an_app_without_binaries_never_passes_the_check(dmg, tmp_path):
    assert dmg["target_problems"](tmp_path, "x86_64", (13, 0))


def test_wheels_are_chosen_for_the_oldest_macos_the_app_declares(dmg):
    import plistlib

    info = plistlib.loads((ROOT / "app/Resources/Freefall-Info.plist").read_bytes())
    oldest = ".".join(map(str, dmg["MIN_MACOS"]))
    assert info["LSMinimumSystemVersion"] == oldest
    assert f'.macOS("{oldest}")' in (ROOT / "app/Package.swift").read_text(encoding="utf-8")
    assert dmg["wheel_platform"]("x86_64") == "macosx_13_0_x86_64"


def test_the_source_built_cryptography_is_the_locked_one(dmg):
    text = dmg["LOCK"].read_text(encoding="utf-8")
    version, hashes = dmg["parse_lock"](text)["cryptography"]
    assert dmg["CRYPTOGRAPHY_SDIST"]["version"] == version
    assert dmg["CRYPTOGRAPHY_SDIST"]["sha256"] in hashes


def test_only_the_source_built_package_leaves_the_wheel_lock(dmg):
    text = dmg["LOCK"].read_text(encoding="utf-8")
    everything = dmg["parse_lock"](text)
    wheels = dmg["parse_lock"](dmg["drop_from_lock"](text, ("cryptography",)))
    assert set(everything) - set(wheels) == {"cryptography"}
    assert all(wheels[name] == everything[name] for name in wheels)
    assert dmg["drop_from_lock"](text, ()) == text


def test_the_build_folder_leaves_the_sbom_and_its_record_stays_right(dmg, tmp_path):
    info = tmp_path / "python/lib/python3.13/site-packages/x-1.dist-info"
    (info / "sboms").mkdir(parents=True)
    work = tmp_path / "work"
    work.mkdir()
    sbom = info / "sboms" / "x.cyclonedx.json"
    sbom.write_text(f'{{"ref": "path+file://{work}/x"}}', encoding="utf-8")
    (info / "RECORD").write_text(
        "x/__init__.py,sha256=a,1\nx-1.dist-info/sboms/x.cyclonedx.json,sha256=b,2\n", encoding="utf-8"
    )
    dmg["scrub_sboms"](tmp_path / "python", work)
    data = sbom.read_bytes()
    assert data == b'{"ref": "path+file:///build/x"}'
    digest = base64.urlsafe_b64encode(hashlib.sha256(data).digest()).rstrip(b"=").decode()
    assert (info / "RECORD").read_text(encoding="utf-8") == (
        f"x/__init__.py,sha256=a,1\nx-1.dist-info/sboms/x.cyclonedx.json,sha256={digest},{len(data)}\n"
    )


def test_macos_13_refuses_the_command_line_capture_instead_of_showing_password_managers(monkeypatch):
    monkeypatch.setattr(sys, "platform", "darwin")
    monkeypatch.setitem(sys.modules, "ScreenCaptureKit", types.ModuleType("ScreenCaptureKit"))
    for prefer in ("auto", "sck"):
        with pytest.raises(CaptureError, match="macOS 14"):
            backends.make_backend(prefer)
    assert isinstance(backends.make_backend("mss"), backends.MSSBackend)
