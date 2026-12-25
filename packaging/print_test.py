"""Print through the program's own code on a Mac and look at what macOS was given.

Usage: python packaging/print_test.py PRINTER PICTURES_FOLDER    (after test_printer.sh PRINTER)
"""
import re
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "program"))
import pymupdf  # noqa: E402
from PySide6.QtGui import QPageSize  # noqa: E402
from pdfthai.document import Document  # noqa: E402
from pdfthai.fonts import Catalogue  # noqa: E402
from pdfthai.printing import PrintJob  # noqa: E402
from pdfthai.printing.device import Device  # noqa: E402
from pdfthai.printing.layout import Booklet, OnePage  # noqa: E402
from pdfthai.printing.options import LONG, NONE, SHORT  # noqa: E402
from pdfthai.printing.pictures import PagePictures  # noqa: E402
from pdfthai.printing.plan import Plan  # noqa: E402
from pdfthai.system import SYSTEM  # noqa: E402

SPOOL = "/private/var/spool/cups"
TALL, WIDE = (595, 842), (842, 595)
A4 = QPageSize(QPageSize.PageSizeId.A4)


def make_file(path, sizes):
    """Pages with a red bar at the top and their number, so that a picture shows which way they lie."""
    with pymupdf.open() as file:
        for number, (width, height) in enumerate(sizes, 1):
            page = file.new_page(width=width, height=height)
            page.draw_rect(pymupdf.Rect(40, 40, width - 40, 90), color=(1, 0, 0), fill=(1, 0, 0))
            page.insert_text((width / 2 - 60, height / 2 + 60), str(number), fontsize=200)
        file.save(path)


def spooled():
    return subprocess.run(["sudo", "ls", SPOOL], capture_output=True, text=True, check=True).stdout.split()


def newest_job():
    return max((name for name in spooled() if name.startswith("d")), default=None)


def read(name):
    return subprocess.run(["sudo", "cat", f"{SPOOL}/{name}"], capture_output=True, check=True).stdout


def ticket(job):
    """The readable words of the job's settings that matter here. macOS writes them down about half a minute late."""
    name = "c" + job[1:6]
    for _ in range(45):
        if name in spooled():
            break
        time.sleep(2)
    else:
        return ["no settings were written"]
    words = re.findall(rb"[\x20-\x7e]{3,}", read(name))
    wanted = re.compile(rb"sides|two-|one-|duplex|tumble|media|page-?size|copies|collate|orientation|color", re.IGNORECASE)
    return [word.decode() for word in words if wanted.search(word)][:60]


def print_and_look(title, device, document, layout, folder, sides=NONE, **choices):
    printer = device.printer(A4)
    printer.setDuplex(sides)
    printer.setDocName(title)
    pictures = PagePictures(document)
    plan = Plan(layout(device.paper(A4)), range(document.page_count), pictures.sizes, both_sides=sides != NONE)
    job = PrintJob(printer, pictures, plan, **choices)
    before = newest_job()
    job.run()
    print(f"--- {title}: asked {sides.name}, printer says {printer.duplex().name}, sides {job.side_count}, "
          f"copies {printer.copyCount()}")
    made = newest_job()
    if made == before:
        print("NOTHING WAS PRINTED")
        return False
    data = read(made)
    print("  ", data[:8], len(data) // 1024, "KB;", ticket(made))
    if not data.startswith(b"%PDF"):
        return False
    with pymupdf.open(stream=data) as sent:
        for number, page in enumerate(sent, 1):
            picture = page.get_pixmap(dpi=40)
            picture.save(folder / f"{title}-{number}.png")
            print("   side", number, "paper", [round(x) for x in page.rect[2:]], "turned", page.rotation)
        return len(sent) == job.side_count


def main(name, folder):
    folder.mkdir(parents=True, exist_ok=True)
    application = SYSTEM.create_application(sys.argv[:1])
    device = Device(name)
    print("both sides:", device.prints_both_sides, "colour:", device.prints_color, "sizes:", len(device.sizes),
          "usual:", device.usual_size.name(), "edges:", device.paper(A4))
    make_file(folder / "mixed.pdf", [TALL, WIDE, TALL])
    make_file(folder / "eight.pdf", [TALL] * 8)
    fonts = Catalogue()
    mixed, eight = Document(fonts, str(folder / "mixed.pdf")), Document(fonts, str(folder / "eight.pdf"))
    fine = [
        print_and_look("mixed", device, mixed, OnePage, folder),
        print_and_look("long-edge", device, mixed, OnePage, folder, LONG),
        print_and_look("short-edge", device, mixed, OnePage, folder, SHORT),
        print_and_look("booklet", device, eight, Booklet, folder, SHORT),
        print_and_look("two-sets-gray", device, mixed, OnePage, folder, sets=2, set_by_set=True, gray=True),
    ]
    application.quit()
    if not all(fine):
        sys.exit(f"not every job was printed as planned: {fine}")
    print("print test passed")


if __name__ == "__main__":
    main(sys.argv[1], Path(sys.argv[2]))
