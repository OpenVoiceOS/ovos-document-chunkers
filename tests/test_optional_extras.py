"""The default install covers text, Markdown, HTML and docx. The rest names its extra."""
import re
import sys
import zipfile
from importlib.metadata import requires

import pytest
from packaging.requirements import Requirement

from ovos_document_chunkers import (RegexParagraphSplitter, RegexSentenceSplitter, SaTParagraphSplitter,
                                    SaTSentenceSplitter, WtPParagraphSplitter, WtPSentenceSplitter)
from ovos_document_chunkers.files import (DOCParagraphSplitter, DOCxParagraphSplitter, DOCxSentenceSplitter,
                                          HTMLParagraphSplitter, MarkdownParagraphSplitter, PDFParagraphSplitter)

SENTENCE = "The quick brown foxes jumped over several sleeping hounds yesterday."
WML = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'


@pytest.fixture
def no_extras(monkeypatch):
    """Importing any of the packages fails, as on an install without the extras."""
    for name in [m for m in sys.modules if re.match(r"(textract|wtpsplit|pdfminer|ovos_document_chunkers\.files\._pdfminer)(\.|$)", m)]:
        monkeypatch.delitem(sys.modules, name)
    monkeypatch.setitem(sys.modules, "textract", None)
    monkeypatch.setitem(sys.modules, "wtpsplit", None)
    monkeypatch.setitem(sys.modules, "pdfminer", None)


@pytest.fixture
def docx(tmp_path):
    path = tmp_path / "sample.docx"
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("word/footer1.xml", f"<w:ftr {WML}><w:p><w:r><w:t>Printed on recycled paper "
                                       "somewhere near Lisbon</w:t></w:r></w:p></w:ftr>")
        z.writestr("word/document.xml",
                   f"<w:document {WML}><w:body>"
                   "<w:p><w:r><w:t>First paragraph contains </w:t></w:r><w:r><w:t>several ordinary "
                   "words</w:t><w:br/><w:t>continued under another separate line</w:t></w:r></w:p>"
                   "<w:p><w:r><w:t>Second</w:t><w:tab/><w:t>paragraph costs twenty euros &amp; "
                   "seventy cents</w:t></w:r></w:p>"
                   "<w:p><w:r><w:t>Too short</w:t></w:r></w:p></w:body></w:document>")
        z.writestr("word/header1.xml", f"<w:hdr {WML}><w:p><w:r><w:t>Annual report about public "
                                       "libraries</w:t></w:r></w:p></w:hdr>")
    return str(path)


def make_pdf(path, text):
    stream = f"BT /F1 12 Tf 72 700 Td ({text}) Tj ET"
    objects = ["<</Type/Catalog/Pages 2 0 R>>", "<</Type/Pages/Kids[3 0 R]/Count 1>>",
               "<</Type/Page/Parent 2 0 R/MediaBox[0 0 612 792]/Contents 4 0 R"
               "/Resources<</Font<</F1 5 0 R>>>>>>",
               f"<</Length {len(stream)}>>\nstream\n{stream}\nendstream",
               "<</Type/Font/Subtype/Type1/BaseFont/Helvetica/Encoding/WinAnsiEncoding>>"]
    out, offsets = b"%PDF-1.4\n", []
    for i, obj in enumerate(objects, 1):
        offsets.append(len(out))
        out += f"{i} 0 obj\n{obj}\nendobj\n".encode()
    xref = len(out)
    out += b"xref\n0 6\n0000000000 65535 f \n" + b"".join(b"%010d 00000 n \n" % o for o in offsets)
    path.write_bytes(out + b"trailer<</Size 6/Root 1 0 R>>\nstartxref\n%d\n%%%%EOF" % xref)
    return str(path)


def test_default_requirements_leave_out_the_copyleft_trees():
    default, extras = set(), {}
    for requirement in map(Requirement, requires("ovos-document-chunkers")):
        if requirement.marker is None:
            default.add(requirement.name)
        for extra in ("pdf", "doc", "wtpsplit"):
            if requirement.marker and requirement.marker.evaluate({"extra": extra}):
                extras[extra] = requirement.name
    assert not default & {"textract-py3", "wtpsplit", "pdfminer.six"}
    assert extras == {"pdf": "pdfminer.six", "doc": "textract-py3", "wtpsplit": "wtpsplit"}


def test_formats_of_the_default_install(no_extras, docx):
    assert list(RegexSentenceSplitter().chunk("One sentence. Another sentence.")) == ["One sentence.",
                                                                                  "Another sentence."]
    assert list(RegexParagraphSplitter().chunk("One block.\n\nAnother block.")) == ["One block.", "Another block."]
    assert any(SENTENCE in c for c in MarkdownParagraphSplitter().chunk(f"# Title\n\n{SENTENCE}\n"))
    assert any(SENTENCE in c for c in HTMLParagraphSplitter().chunk(f"<html><body><p>{SENTENCE}</p></body></html>"))
    assert list(DOCxParagraphSplitter().chunk(docx)) == [
        "Annual report about public libraries",
        "First paragraph contains several ordinary words\ncontinued under another separate line",
        "Second\tparagraph costs twenty euros & seventy cents",
        "Printed on recycled paper somewhere near Lisbon",
    ]
    assert list(DOCxSentenceSplitter().chunk(docx))[1:3] == ["First paragraph contains several ordinary words",
                                                            "continued under another separate line"]


@pytest.mark.parametrize("splitter, extra", [(PDFParagraphSplitter, "pdf"), (DOCParagraphSplitter, "doc")])
def test_missing_file_extra_is_named(no_extras, splitter, extra):
    with pytest.raises(ImportError, match=re.escape(f"ovos-document-chunkers[{extra}]")):
        list(splitter().chunk(f"/any/file.{extra}"))


@pytest.mark.parametrize("splitter", [SaTSentenceSplitter, SaTParagraphSplitter, WtPSentenceSplitter,
                                      WtPParagraphSplitter])
def test_missing_wtpsplit_extra_is_named(no_extras, splitter):
    with pytest.raises(ImportError, match=re.escape("ovos-document-chunkers[wtpsplit]")):
        splitter()


@pytest.mark.parametrize("splitter", [SaTSentenceSplitter, WtPSentenceSplitter])
def test_given_model_needs_no_extra(no_extras, splitter):
    class Model:
        def split(self, data, do_paragraph_segmentation):
            return data.split("|")

    assert list(splitter(splitter=Model()).chunk("one|two")) == ["one", "two"]


def test_pdf_extra_reads_a_pdf_without_textract(tmp_path, monkeypatch):
    monkeypatch.setitem(sys.modules, "textract", None)
    path = make_pdf(tmp_path / "sample.pdf", SENTENCE)
    assert list(PDFParagraphSplitter().chunk(path)) == [SENTENCE]


def test_doc_extra_reads_a_doc_with_antiword(tmp_path, monkeypatch):
    """textract runs the ``antiword`` program, which a stand-in replaces here."""
    antiword = tmp_path / "antiword"
    antiword.write_text(f'#!/bin/sh\ntest -f "$1" && echo "{SENTENCE}"\n')
    antiword.chmod(0o755)
    monkeypatch.setenv("PATH", f"{tmp_path}:/usr/bin:/bin")
    path = tmp_path / "sample.doc"
    path.write_bytes(b"\xd0\xcf\x11\xe0")
    assert list(DOCParagraphSplitter().chunk(str(path))) == [SENTENCE]
