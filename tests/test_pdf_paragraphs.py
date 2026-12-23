"""The paragraphs of PDFs that are drawn here, with the letters at known places on the page."""
import pytest

from ovos_document_chunkers.files import PDFParagraphSplitter, PDFSentenceSplitter

LEFT = ["Several farmers planted young", "olive trees along the northern", "border before winter arrived."]
RIGHT = ["Fishing boats returned every", "morning carrying fresh sardines", "towards the crowded market."]


def write_pdf(path, content, as_figure=False, glyphs=""):
    """``content`` uses the font F1 (Helvetica). F2 has the characters of ``glyphs``, from code 1."""
    names = " ".join(f"/uni{ord(c):04X}" for c in glyphs)
    fonts = "/Resources<</Font<</F1 5 0 R/F2 6 0 R>>/XObject<</X1 7 0 R>>>>"
    page = "/X1 Do" if as_figure else content
    objects = ["<</Type/Catalog/Pages 2 0 R>>", "<</Type/Pages/Kids[3 0 R]/Count 1>>",
               f"<</Type/Page/Parent 2 0 R/MediaBox[0 0 612 792]/Contents 4 0 R{fonts}>>",
               f"<</Length {len(page)}>>\nstream\n{page}\nendstream",
               "<</Type/Font/Subtype/Type1/BaseFont/Helvetica/Encoding/WinAnsiEncoding>>",
               f"<</Type/Font/Subtype/Type1/BaseFont/Drawn/FirstChar 1/LastChar {len(glyphs)}"
               f"/Widths[{'500 ' * len(glyphs)}]/Encoding<</Type/Encoding/Differences[1 {names}]>>"
               "/FontDescriptor<</Type/FontDescriptor/FontName/Drawn/Flags 4/Ascent 800/Descent -200"
               "/FontBBox[0 -200 500 800]>>>>",
               f"<</Type/XObject/Subtype/Form/BBox[0 0 612 792]{fonts}/Length {len(content)}>>\n"
               f"stream\n{content}\nendstream"]
    out, offsets = b"%PDF-1.4\n", []
    for i, obj in enumerate(objects, 1):
        offsets.append(len(out))
        out += f"{i} 0 obj\n{obj}\nendobj\n".encode()
    xref = len(out)
    out += b"xref\n0 8\n0000000000 65535 f \n" + b"".join(b"%010d 00000 n \n" % o for o in offsets)
    path.write_bytes(out + b"trailer<</Size 8/Root 1 0 R>>\nstartxref\n%d\n%%%%EOF" % xref)
    return str(path)


def lines(x, y, texts):
    return "\n".join(f"BT /F1 11 Tf {x} {y - 13 * i} Td ({t}) Tj ET" for i, t in enumerate(texts))


def drawn(shown):
    """One line of glyphs, in the order in which they stand on the page from left to right."""
    glyphs = "".join(sorted(set(shown)))
    codes = "".join(f"{glyphs.index(c) + 1:02x}" for c in shown)
    return f"BT /F2 12 Tf 72 700 Td <{codes}> Tj ET", glyphs


@pytest.mark.parametrize("as_figure", [False, True])
def test_two_columns_stay_apart(tmp_path, as_figure):
    # the lines of the two columns are written in turns
    rows = [lines(x, 700 - 13 * i, [text]) for i, row in enumerate(zip(LEFT, RIGHT)) for x, text in zip((72, 320), row)]
    path = write_pdf(tmp_path / "a.pdf", "\n".join(rows), as_figure)
    assert list(PDFParagraphSplitter().chunk(path)) == ["\n".join(LEFT), "\n".join(RIGHT)]


def test_words_that_the_file_writes_later_stay_in_their_line(tmp_path):
    content = "\n".join(["BT /F1 11 Tf 72 700 Td (A careful sender ) Tj ET",
                         "BT /F1 11 Tf 202 700 Td ( generate an empty message,) Tj ET",
                         lines(72, 687, ["because several receivers reject it."]),
                         "BT /F1 9 Tf 155 700 Td (MUST NOT) Tj ET"])
    path = write_pdf(tmp_path / "a.pdf", content)
    assert list(PDFParagraphSplitter().chunk(path)) == [
        "A careful sender MUST NOT generate an empty message,\nbecause several receivers reject it."]


def test_space_between_paragraphs_splits_them(tmp_path):
    path = write_pdf(tmp_path / "a.pdf", lines(72, 700, LEFT) + "\n" + lines(72, 640, RIGHT))
    assert list(PDFParagraphSplitter().chunk(path)) == ["\n".join(LEFT), "\n".join(RIGHT)]
    assert list(PDFSentenceSplitter({"min_line_words": 0}).chunk(path)) == LEFT + RIGHT


def test_a_hyphenated_word_becomes_whole(tmp_path):
    path = write_pdf(tmp_path / "a.pdf", lines(72, 700, ["The committee discussed the agri-",
                                                         "cultural budget during the Lisbon-",
                                                         "Porto meeting in 1998-",
                                                         "1999 without agreement."]))
    assert list(PDFParagraphSplitter().chunk(path)) == [
        "The committee discussed the agricultural\nbudget during the Lisbon-\nPorto meeting in 1998-\n"
        "1999 without agreement."]


@pytest.mark.parametrize("shown, read", [
    ("2024 (abc de) םלוע םולש", "שלום עולם (abc de) 2024"),
    ("\ufee1\ufefc\ufeb3", "سلام"),
    ("the word םלוע בוט (hello)", "the word טוב עולם (hello)"),
    ("the text בוט 2024 םולש is long", "the text שלום 2024 טוב is long"),
    ("one (two) three םלוע בוט םולש רקוב", "בוקר שלום טוב עולם one (two) three"),
])
def test_right_to_left_text_is_in_reading_order(tmp_path, shown, read):
    content, glyphs = drawn(shown)
    path = write_pdf(tmp_path / "a.pdf", content, glyphs=glyphs)
    assert list(PDFParagraphSplitter({"min_words": 0}).chunk(path)) == [read]
