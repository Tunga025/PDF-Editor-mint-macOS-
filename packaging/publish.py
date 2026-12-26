"""Put a tested disk image on the download branch: python3 packaging/publish.py ARTIFACTS_FOLDER

GitHub Actions runs this after every test has passed.
"""
import json
import shutil
import subprocess
import sys
from hashlib import sha256
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "program"))
from pdfthai import LABEL, NAME, VERSION  # noqa: E402

BRANCH = "download"
SITE = ROOT / "build" / "site"
NEWS = ROOT / "packaging" / "news.json"  # a line or two in each language, which the notice of a new version shows
AUTHOR = ("-c", "user.name=github-actions[bot]",
          "-c", "user.email=41898282+github-actions[bot]@users.noreply.github.com")
ADDRESS = "https://github.com/Tunga025/PDF-Editor-mint-macOS-/raw/download/"
PAGE = """# {name} สำหรับ macOS

[ดาวน์โหลด {label} (.dmg)]({address}{file})

มีอะไรใหม่: {news}

{manual}วิธีติดตั้งอยู่ที่[หน้าแรก](https://github.com/Tunga025/PDF-Editor-mint-macOS-#readme)

SHA-256: `{checksum}`
"""


def git(*command, folder=SITE, check=True):
    return subprocess.run(["git", *map(str, command)], cwd=folder, check=check).returncode == 0


def open_site():
    """Check the download branch out beside the source; start it when there is none yet."""
    known = git("fetch", "--depth=1", "origin", f"{BRANCH}:refs/remotes/origin/{BRANCH}", folder=ROOT, check=False)
    start = ("-B", BRANCH, SITE, f"origin/{BRANCH}") if known else ("--orphan", "-b", BRANCH, SITE)
    git("worktree", "add", *start, folder=ROOT)


def copy_pictures(got):
    shutil.rmtree(SITE / "pictures", ignore_errors=True)
    (SITE / "pictures").mkdir()
    for folder in got.glob("pictures-*"):
        for picture in folder.glob("*.png"):
            shutil.copy(picture, SITE / "pictures" / f"{folder.name.removeprefix('pictures-')}-{picture.name}")


def manual_link():
    """The newest manual lies on the download branch already; it is made apart from the program."""
    def version(manual):
        return [int(part) for part in manual.name.split("-")[4].split(".")]

    manuals = sorted(SITE.glob("PDF-Editor-Mint-Manual-*-Mac-TH.pdf"), key=version)
    if not manuals:
        return ""
    number = ".".join(map(str, version(manuals[-1])))
    return f"[คู่มือใช้งาน .pdf]({ADDRESS}{manuals[-1].name}) ของรุ่น {number} พร้อมภาพประกอบ\n\n"


def main(got):
    image, = (got / "dmg").glob("*.dmg")
    name = f"{NAME}-macOS-{LABEL}.dmg".lower().replace(" ", "-")
    open_site()
    shutil.copy(image, SITE / name)
    copy_pictures(got)
    checksum = sha256(image.read_bytes()).hexdigest()
    news = json.loads(NEWS.read_text("utf-8"))
    (SITE / "README.md").write_text(
        PAGE.format(name=NAME, address=ADDRESS, label=LABEL, file=name, news=news["th"], manual=manual_link(),
                    checksum=checksum), "utf-8")
    # The program itself reads this to learn about a newer version.
    release = {"version": VERSION, "url": ADDRESS + name, "sha256": checksum, "size": image.stat().st_size,
               "news": news}
    (SITE / "latest.json").write_text(json.dumps(release, ensure_ascii=False, indent=1) + "\n", "utf-8")
    git("add", "-A")
    git(*AUTHOR, "commit", "-m", f"{NAME} {LABEL} for macOS")
    git("push", "origin", BRANCH)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
