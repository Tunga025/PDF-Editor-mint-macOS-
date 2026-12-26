"""Build the macOS disk image on a Mac: python3 packaging/build.py OUTPUT.dmg

One app for Intel and Apple silicon. Needs the universal2 Python from python.org and
    pip install pyinstaller==6.22.3 delocate==0.13.0 dmgbuild==2.0.0
The parts are older than on Windows on purpose: these are the last ones that still
run on Intel Macs and on macOS 12.

macOS warns about the app until Apple has checked it. With a paid Apple Developer account that happens here:
    MAC_SIGN_NAME   the certificate in the keychain, "Developer ID Application: NAME (TEAM)"
    MAC_NOTARY_KEY, MAC_NOTARY_KEY_ID, MAC_NOTARY_ISSUER   an App Store Connect API key (path of the .p8 file, two ids)
"""
import plistlib
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

from dmgbuild import build_dmg
from dmgbuild.core import DMGError

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
PROGRAM = ROOT / "program"  # the code shared with Windows, a submodule
sys.path.insert(0, str(PROGRAM))
from signing import choose_signer, program_files, run  # noqa: E402
from pdfthai import LABEL, NAME, VERSION  # noqa: E402

WORK = ROOT / "build" / "mac"
APP = WORK / "dist" / f"{NAME}.app"
MACOS = "12.0"
WHEELS = ["PySide6-Essentials==6.9.3", "shiboken6==6.9.3", "uharfbuzz==0.57.0", "fonttools==4.69.1"]
BOTH_CHIPS = [part for system in ("10_9", "10_13", "12_0") for part in ("--platform", f"macosx_{system}_universal2")]
PYMUPDF = "pymupdf==1.28.2"  # has no single wheel for both chips, so the two are joined


def install():
    wheels = WORK / "wheels"
    pip = (sys.executable, "-m", "pip")
    for tag in ("macosx_10_15_x86_64", "macosx_11_0_arm64"):
        run(*pip, "download", "-q", "-d", wheels, "--platform", tag, "--only-binary=:all:", "--no-deps", PYMUPDF)
    intel, = wheels.glob("*x86_64.whl")
    arm, = wheels.glob("*arm64.whl")
    run("delocate-merge", intel, arm, "-w", wheels / "both")
    # Asked by name, because pip on an Intel Mac would pick the Intel-only copies.
    run(*pip, "download", "-q", "-d", wheels / "both", *BOTH_CHIPS, "--only-binary=:all:", "--no-deps", *WHEELS)
    run(*pip, "install", "-q", "--force-reinstall", "--no-deps", *(wheels / "both").glob("*.whl"))


def make_icon():
    folder = WORK / "icon.iconset"
    folder.mkdir()
    for size in (16, 32, 128, 256, 512):
        for scale, mark in ((1, ""), (2, "@2x")):
            run("sips", "-z", size * scale, size * scale, HERE / "icon.png", "--out",
                folder / f"icon_{size}x{size}{mark}.png", stdout=subprocess.DEVNULL)
    run("iconutil", "-c", "icns", folder, "-o", WORK / "icon.icns")


def make_app():
    run(sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", "--distpath", WORK / "dist",
        "--workpath", WORK / "work", HERE / "app.spec")
    (WORK / "dist" / "PDFThai.app").rename(APP)
    plist = APP / "Contents" / "Info.plist"
    info = plistlib.loads(plist.read_bytes())
    info.update({
        "CFBundleName": NAME, "CFBundleDisplayName": NAME,
        "CFBundleShortVersionString": VERSION, "CFBundleVersion": VERSION,
        "CFBundleDevelopmentRegion": "th", "CFBundleLocalizations": ["th", "en"],
        "LSMinimumSystemVersion": MACOS, "LSApplicationCategoryType": "public.app-category.productivity",
        "NSHighResolutionCapable": True, "NSRequiresAquaSystemAppearance": True,
        "CFBundleDocumentTypes": [{
            "CFBundleTypeName": "PDF", "CFBundleTypeRole": "Editor", "LSHandlerRank": "Alternate",
            "LSItemContentTypes": ["com.adobe.pdf"]}],
    })
    plist.write_bytes(plistlib.dumps(info))


def problems(program):
    """Why this file would not run on every Mac we promise; an empty list when it would."""
    chips = read_output("lipo", "-archs", program).split()
    if not {"x86_64", "arm64"} <= set(chips):
        return [f"{program.name}: only {chips}"]
    needs = re.findall(r"(?:minos|LC_VERSION_MIN_MACOSX\n\s+cmdsize \d+\n\s+version) (\S+)",
                       read_output("otool", "-arch", "all", "-l", program))
    return [f"{program.name}: needs macOS {need}" for need in needs if version_key(need) > version_key(MACOS)]


def read_output(*command):
    return subprocess.run([str(part) for part in command], capture_output=True, text=True, check=True).stdout


def version_key(version):
    return [int(number) for number in version.split(".")]


def check():
    run("codesign", "--verify", "--deep", "--strict", APP)
    programs = list(program_files(APP))
    if not programs:
        sys.exit("no program files found in the app")
    found = [f"{path}: a link to nothing" for path in APP.rglob("*") if path.is_symlink() and not path.exists()]
    for program in programs:
        found += problems(program)
    if found:
        sys.exit("not usable on every Mac:\n" + "\n".join(found))
    print(f"{len(programs)} program files, all for Intel and Apple silicon, macOS {MACOS} or later")


def pack(settings, out, tries=6):
    """macOS scans new files, and until it is done making the image can fail with "Resource busy"."""
    for left in reversed(range(tries)):
        out.unlink(missing_ok=True)
        try:
            return build_dmg(str(out), f"{NAME} {LABEL}", settings=settings | {"format": "ULMO", "filesystem": "HFS+"})
        except DMGError as error:
            if not left:
                raise
            print("trying again:", error, flush=True)
            time.sleep(20)


def make_image(out, needs_permission):
    from pdfthai.messages import MAKER  # these two use Qt, which install() has only now put in place
    from window import InstallerWindow, layout
    picture = WORK / "window.png"
    InstallerWindow(PROGRAM / "fonts", NAME, LABEL, MAKER, needs_permission).save(picture)
    pack(layout(APP, picture), out)
    if out.stat().st_size >= 100_000_000:
        sys.exit("GitHub takes no file of 100 MB or more")


def main(out):
    shutil.rmtree(WORK, ignore_errors=True)
    WORK.mkdir(parents=True)
    install()
    make_icon()
    make_app()
    signer = choose_signer()
    signer.sign_app(APP)
    check()
    image = Path(out).resolve()
    make_image(image, signer.macos_will_warn)
    signer.approve_image(image)


if __name__ == "__main__":
    main(sys.argv[1])
