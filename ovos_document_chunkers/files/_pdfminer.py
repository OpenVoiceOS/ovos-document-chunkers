import re
import unicodedata
from typing import Iterable, Iterator, List

from pdfminer.converter import PDFPageAggregator
from pdfminer.layout import (LAParams, LTChar, LTFigure, LTLayoutContainer, LTPage, LTTextBox, LTTextLine,
                             LTTextLineHorizontal)
from pdfminer.pdfinterp import PDFPageInterpreter, PDFResourceManager
from pdfminer.pdfpage import PDFPage
from pdfminer.utils import Plane

# A line is matched as a string of classes, from left to right on the page: L left to right,
# R right to left, N digit, S sign inside a number, C sign beside a number such as a currency,
# % percent, ( and ) brackets, and a space for the rest
CLASSES = {"L": "L", "R": "R", "AL": "R", "EN": "N", "AN": "N", "CS": "S", "ES": "S", "ET": "C"}
# In Arabic a hyphen or a currency sign is not part of the number: 1939-1945 stands on the page as 1945-1939
CLASSES_OF_ARABIC = {**CLASSES, "ES": " ", "ET": " "}
CLASSES_OF_SIGNS = {"(": "(", "[": "(", "{": "(", ")": ")", "]": ")", "}": ")", "%": "%", "٪": "%", "‰": "%"}
# A run has a bracket only together with its partner
RTL_RUN = re.compile(r"R(?:(?:[RNSC% ]|\([RNSC% ]*\))*(?:R|\([RNSC% ]*\)))?")
NUMBER = "C?N(?:[NS]*N)?[C%]?"
# Digits beside a left-to-right word belong to it, as in "COVID-19". Without a word, only the number
# is a run, and a percent sign to its left comes after it in the text
LTR_RUN = re.compile(rf"(?:{NUMBER}[NSC% ]*)?L(?:(?:[LNSC% ]|\([LNSC% ]*\))*(?:[LNC%]|\([LNSC% ]*\)))?|{NUMBER}")
MIRROR = str.maketrans("()[]{}<>«»", ")(][}{><»«")
# the glyph forms of Hebrew and Arabic letters
GLYPH_FORMS = re.compile("[\ufb1d-\ufdff\ufe70-\ufefc]+")


def read_text(path: str) -> str:
    """Return the text of a PDF with an empty line between two text blocks."""
    text = "\n".join(_block_text(block) for page in _pages(path) for block in _text_blocks(page))
    # a word that is hyphenated at the end of a line becomes whole again
    return re.sub(r"(?<=[^\W\d_])-\n([^\W\d_]\S*) ?",
                  lambda m: f"{m[1]}\n" if m[1][0].islower() else m[0], text)


class _WholeLines(LTLayoutContainer):
    """pdfminer ends a line where the file writes the next words later, such as words in bold."""

    def group_objects(self, laparams: LAParams, objs: Iterable[LTChar]) -> Iterator[LTTextLine]:
        pieces = [line for line in super().group_objects(laparams, objs) if line.width > 0 and line.height > 0]
        plane = Plane(self.bbox)
        plane.extend(pieces)
        following = {}
        for piece in pieces:
            # wider than a space between words and narrower than the space between columns
            gap = piece.height / 2
            right = [p for p in plane.find((piece.x1 - gap, piece.y0, piece.x1 + gap, piece.y1))
                     if abs(p.x0 - piece.x1) < gap and p.x0 > piece.x0
                     and p.voverlap(piece) > min(p.height, piece.height) * laparams.line_overlap]
            if right:
                following[piece] = min(right, key=lambda p: p.x0)
        starts = set(pieces) - set(following.values())
        used = set()
        for piece in pieces:
            if piece not in starts:
                continue
            line = LTTextLineHorizontal(laparams.word_margin)
            while piece is not None and piece not in used:
                used.add(piece)
                for char in piece:
                    if isinstance(char, LTChar):
                        line.add(char)
                piece = following.get(piece)
            yield line


class _Page(_WholeLines, LTPage):
    pass


class _Figure(_WholeLines, LTFigure):
    pass


class _Reader(PDFPageAggregator):
    def begin_page(self, page, ctm):
        super().begin_page(page, ctm)
        self.cur_item = _Page(self.cur_item.pageid, self.cur_item.bbox)

    def begin_figure(self, name, bbox, matrix):
        super().begin_figure(name, bbox, matrix)
        self.cur_item = _Figure(name, bbox, self.cur_item.matrix)

    def handle_undefined_char(self, font, cid):
        return ""  # not "(cid:100)" for a letter that has no Unicode value


def _pages(path: str) -> Iterator[LTPage]:
    resources = PDFResourceManager()
    # all_texts: some files hold each page as one figure
    reader = _Reader(resources, laparams=LAParams(all_texts=True))
    interpreter = PDFPageInterpreter(resources, reader)
    with open(path, "rb") as file:
        for page in PDFPage.get_pages(file):
            interpreter.process_page(page)
            yield reader.get_result()


def _text_blocks(container: LTLayoutContainer) -> Iterator[LTTextBox]:
    for item in container:
        if isinstance(item, LTTextBox):
            yield item
        elif isinstance(item, LTFigure):
            yield from _text_blocks(item)


def _block_text(block: LTTextBox) -> str:
    """Return the lines of a text block in reading order.

    pdfminer returns the letters from left to right, which turns Arabic and Hebrew around.
    """
    text = block.get_text()
    types = [unicodedata.bidirectional(c) for c in text]
    if not {"R", "AL"} & set(types):
        return text
    # words and not letters, because Hebrew and Arabic words are shorter: they have no letters for short vowels
    words = re.findall("L+|R+", "".join(CLASSES.get(t, " ") for t in types if t != "NSM"))
    rtl = 2 * sum(word[0] == "R" for word in words) >= len(words)
    return "".join(_line_text(line, rtl, "AL" in types) for line in block)


def _line_text(line: LTTextLine, rtl_block: bool, arabic_block: bool) -> str:
    text = line.get_text()
    types = {unicodedata.bidirectional(c) for c in text}
    if types & {"R", "AL"}:
        rtl, arabic = rtl_block or "L" not in types, "AL" in types
    else:
        # a full stop at the right end only shows a left-to-right line, such as a quotation
        rtl, arabic = rtl_block and not re.fullmatch(r"[^.,:;!?].*[.,:;!?]\s*", text), arabic_block
        if not rtl:
            return text
    letters = _letters(line)
    of_types = CLASSES_OF_ARABIC if arabic else CLASSES
    classes = "".join(CLASSES_OF_SIGNS.get(c) or of_types.get(unicodedata.bidirectional(c[0]), " ")
                      for c in letters)
    if rtl:
        letters = _turned(letters, classes)
    else:
        for run in RTL_RUN.finditer(classes):
            letters[run.start():run.end()] = _turned(letters[run.start():run.end()], run.group())
    return GLYPH_FORMS.sub(lambda m: unicodedata.normalize("NFKC", m[0]), "".join(letters)).strip() + "\n"


def _turned(letters: List[str], classes: str) -> List[str]:
    """Turn letters around, but keep the order of numbers and of left-to-right words."""
    out, end = [], len(letters)
    for run in reversed(list(LTR_RUN.finditer(classes))):
        out += [c.translate(MIRROR) for c in reversed(letters[run.end():end])]
        out += letters[run.start():run.end()]
        end = run.start()
    return out + [c.translate(MIRROR) for c in reversed(letters[:end])]


def _letters(line: LTTextLine) -> List[str]:
    """Return the letters from left to right, each with its combining marks, and the spaces between words."""
    chars = sorted((c for c in line if isinstance(c, LTChar) and c.get_text()), key=lambda c: c.x0 + c.x1)
    letters = [[c, c.get_text()] for c in chars if not unicodedata.combining(c.get_text()[0])]
    for mark in chars:
        if letters and unicodedata.combining(mark.get_text()[0]):
            nearest = min(letters, key=lambda n: abs(n[0].x0 + n[0].x1 - mark.x0 - mark.x1))
            nearest[1] += mark.get_text()
    out, end = [], None
    for char, text in letters:
        gap = end is not None and char.x0 - end > line.word_margin * max(char.width, char.height)
        if gap and not text.isspace() and not out[-1].isspace():
            out.append(" ")
        out.append(text)
        end = char.x1
    return out
