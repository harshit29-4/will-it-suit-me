"""Make the Canva PDF export clickable.

Canva's API cannot link text to another page of the deck, so after each
export run this on the PDF. It adds:
  - the bottom nav bar on every slide: each section label jumps to its slide
  - slide 5 (Validation): each P1 to P6 column opens that interview note
  - slide 6 (Problem): each row of the first-buy table opens that interview note

usage: python add_pdf_links.py <canva_export.pdf> <output.pdf>
Coordinates are slide pixels at 1920x1080, taken from the Canva design.
"""
import sys
from pypdf import PdfReader, PdfWriter
from pypdf.annotations import Link

NAV_LEFTS = [67, 257, 447, 638, 828, 1018, 1208, 1399, 1589, 1779]
# Interview notes: Google Docs in the shared "NL Blinkit interviews" Drive folder (view-only by link),
# so the deck's links carry no GitHub account name.
NOTE_IDS = {
    1: "1HkVGSM7u-lWupuxFiHuZPmpyHSvaP4E8NZrInaGsd0Y",
    2: "14xsyOcnjqdFOV1R0yivCdOSDZh-IKMjeldz_H1U2RKc",
    3: "1KfkvoaQh22R5LUz0wk8NmwRe7_2V6GiPAF2cr5enXj0",
    4: "1oB1i_TYfaysmqojSdQPJ686IBMLK75F4wZksP2KmyNs",
    5: "1HeUZVRFNdsd_34ozs0WboMiF7a4YDTjwsNVdvgn8T9g",
    6: "1Iu32nTgAL1X4rigBW4cBJ41s_iB81dpVlmSAvKeDYic",
}


def note_url(p):
    return f"https://docs.google.com/document/d/{NOTE_IDS[p]}/edit"

# slide 5: hypothesis table, one column per interview
VALIDATION_COLS = {1: 620, 2: 668, 3: 715, 4: 763, 5: 810, 6: 857}
# slide 6: first-buy table rows (centre y, participant)
PROBLEM_ROWS = [(305, 1), (344, 1), (382, 2), (421, 3), (459, 4), (498, 5), (536, 5), (574, 6)]


def main(src, dst):
    reader = PdfReader(src)
    writer = PdfWriter(clone_from=reader)
    box = reader.pages[0].mediabox
    s = float(box.width) / 1920
    top = float(box.top)

    def rect(x0, y0, x1, y1):
        return (x0 * s, top - y1 * s, x1 * s, top - y0 * s)

    count = 0
    for i in range(len(writer.pages)):
        for k, left in enumerate(NAV_LEFTS):
            if k == i:
                continue
            right = 1920 if k == 9 else left + 136
            writer.add_annotation(i, Link(rect=rect(left - 54, 1014, right, 1078),
                                          target_page_index=k, border=[0, 0, 0]))
            count += 1

    for p, cx in VALIDATION_COLS.items():
        writer.add_annotation(4, Link(rect=rect(cx - 22, 250, cx + 22, 662),
                                      url=note_url(p), border=[0, 0, 0]))
        count += 1
    for cy, p in PROBLEM_ROWS:
        writer.add_annotation(5, Link(rect=rect(51, cy - 18, 290, cy + 18),
                                      url=note_url(p), border=[0, 0, 0]))
        count += 1

    # The brief forbids the fellow's name anywhere in the deck, and Canva writes the account name
    # into /Author (plus design ids into /Keywords): drop both, keep the rest.
    meta = {k: v for k, v in dict(reader.metadata or {}).items() if k not in ("/Author", "/Keywords")}
    writer.metadata = meta  # replaces the cloned info dict (add_metadata would only add to it)
    # Canva also writes the name into the XMP stream (dc:creator); drop that stream and any orphan copy.
    writer.root_object.pop("/Metadata", None)
    writer.compress_identical_objects()  # defaults also drop unreferenced objects
    with open(dst, "wb") as f:
        writer.write(f)
    print(f"added {count} links to {dst}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
