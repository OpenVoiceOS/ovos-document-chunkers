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


def drawn(*shown):
    """Lines of glyphs, each in the order in which they stand on the page from left to right."""
    glyphs = "".join(sorted(set("".join(shown))))
    codes = ["".join(f"{glyphs.index(c) + 1:02x}" for c in line) for line in shown]
    return "\n".join(f"BT /F2 12 Tf 72 {700 - 13 * i} Td <{line}> Tj ET" for i, line in enumerate(codes)), glyphs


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
    # The page order of these is the one of the Unicode Bidirectional Algorithm
    ("לארשיל העיגה COVID-19 תפגמ", "מגפת COVID-19 הגיעה לישראל"),
    ("לארשיל העיגה MP3 תפגמ", "מגפת MP3 הגיעה לישראל"),
    ("לארשיל העיגה Windows 10 תפגמ", "מגפת Windows 10 הגיעה לישראל"),
    ("לארשיל העיגה SIMATIC S7-1500 תפגמ", "מגפת SIMATIC S7-1500 הגיעה לישראל"),
    ("לארשיל העיגה 25% תפגמ", "מגפת 25% הגיעה לישראל"),
    ("לארשיל העיגה $25 תפגמ", "מגפת $25 הגיעה לישראל"),
    ("לארשיל העיגה 1939-1945 תפגמ", "מגפת 1939-1945 הגיעה לישראל"),
    ("לארשיל העיגה (Smith et al., 2019) תפגמ", "מגפת (Smith et al., 2019) הגיעה לישראל"),
    ("ةنيدملا ىلا COVID-19 لصو", "وصل COVID-19 الى المدينة"),
    ("ةنيدملا ىلا MP3 لصو", "وصل MP3 الى المدينة"),
    ("ةنيدملا ىلا %25 لصو", "وصل 25% الى المدينة"),
    ("ةنيدملا ىلا 25$ لصو", "وصل $25 الى المدينة"),
    ("ةنيدملا ىلا 1945-1939 لصو", "وصل 1939-1945 الى المدينة"),
    ("ةنيدملا ىلا (Smith et al., 2019) لصو", "وصل (Smith et al., 2019) الى المدينة"),
    # From BidiCharacterTest-17.0.0.txt, "Examples from UAX #9", direction 1. © 2025 Unicode, Inc.,
    # Unicode License v3, https://www.unicode.org/terms_of_use.html
    ("גבא (جبا def) abc", "abc (def ابج) אבג"),
    ("abc (جبا def) גבא", "אבג (def ابج) abc"),
    ("גבא (def جبا) abc", "abc (ابج def) אבג"),
    ("abc (def جبا) גבא", "אבג (ابج def) abc"),
])
def test_right_to_left_text_is_in_reading_order(tmp_path, shown, read):
    content, glyphs = drawn(shown)
    path = write_pdf(tmp_path / "a.pdf", content, glyphs=glyphs)
    assert list(PDFParagraphSplitter({"min_words": 0}).chunk(path)) == [read]


@pytest.mark.parametrize("shown, read", [
    # one line with more Latin letters than Hebrew letters
    ([".iOS 17-ב לעופ iPhone 15 Pro לש V8 עונמה"], "המנוע V8 של iPhone 15 Pro פועל ב-iOS 17."),
    # more Latin words than Hebrew words in the first line, but not in the block
    (["Android Studio Koala לש השדחה הסרגה", "םיבשחמה לכב תדבוע"],
     "הגרסה החדשה של Android Studio Koala\nעובדת בכל המחשבים"),
    (["Google Chrome Beta Android םע", ".דבלב םישדח םיבשחמב תדבוע הנכותה"],
     "עם Google Chrome Beta Android\nהתוכנה עובדת במחשבים חדשים בלבד."),
    # lines without a right-to-left letter
    (["ماع يف ةنيدملا ىلا لصو", ".2025"], "وصل الى المدينة في عام\n2025."),
    (["םע בטיה דבוע עונמה", ".(iPhone 15)"], "המנוע עובד היטב עם\n(iPhone 15)."),
    # left-to-right blocks
    (["The word םולש means peace.", "It is used (daily) since 2024."],
     "The word שלום means peace.\nIt is used (daily) since 2024."),
    (["He wrote it in 1939-1945 (abroad).", "2025."], "He wrote it in 1939-1945 (abroad).\n2025."),
])
def test_the_text_block_gives_the_direction(tmp_path, shown, read):
    content, glyphs = drawn(*shown)
    path = write_pdf(tmp_path / "a.pdf", content, glyphs=glyphs)
    assert list(PDFParagraphSplitter({"min_words": 0}).chunk(path)) == [read]


def test_a_latin_quotation_on_a_right_to_left_page(tmp_path):
    content, glyphs = drawn(".ןושארה קרפב בתכ רבחמה", "", "",
                            "To be, or not to be: that", "is (still) the question.", "", "",
                            "הז טפשמ םיריכמ םלוכ")
    path = write_pdf(tmp_path / "a.pdf", content, glyphs=glyphs)
    assert list(PDFParagraphSplitter({"min_words": 0}).chunk(path)) == [
        "המחבר כתב בפרק הראשון.", "To be, or not to be: that\nis (still) the question.", "כולם מכירים משפט זה"]


def test_a_latin_sentence_in_a_right_to_left_block(tmp_path):
    content, glyphs = drawn(".ןושארה קרפב הזה טפשמה תא בתכ רבחמה", "That is (still) the question.")
    path = write_pdf(tmp_path / "a.pdf", content, glyphs=glyphs)
    assert list(PDFParagraphSplitter({"min_words": 0}).chunk(path)) == [
        "המחבר כתב את המשפט הזה בפרק הראשון.\nThat is (still) the question."]


def test_a_glyph_without_a_unicode_value_is_left_out(tmp_path):
    path = write_pdf(tmp_path / "a.pdf", "BT /F2 12 Tf 72 700 Td <0102ff0103> Tj ET", glyphs="abc")
    assert list(PDFParagraphSplitter({"min_words": 0}).chunk(path)) == ["abac"]
