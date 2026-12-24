"""The PDF, doc and docx splitters read a document from a URL, here from a server on this machine."""
import sys
import tempfile
import threading
import time
import zipfile
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

import pytest
import requests
from test_optional_extras import SENTENCE, WML, make_pdf

from ovos_document_chunkers.files import DOCParagraphSplitter, DOCxParagraphSplitter, PDFParagraphSplitter

# starts like a real .doc and is not valid UTF-8
DOC = b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1" + bytes(range(256)) * 4


class Handler(SimpleHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/slow.docx":
            time.sleep(1)
        super().do_GET()

    def log_message(self, *args):
        pass


@pytest.fixture
def site(tmp_path, monkeypatch):
    """The URL of a server with one document of each type. Nothing can stay behind in the temporary folder."""
    www, scratch = tmp_path / "www", tmp_path / "scratch"
    www.mkdir()
    scratch.mkdir()
    make_pdf(www / "sample.pdf", SENTENCE)
    (www / "sample.doc").write_bytes(DOC)
    with zipfile.ZipFile(www / "sample.docx", "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("word/document.xml", f"<w:document {WML}><w:body><w:p><w:r><w:t>{SENTENCE}</w:t></w:r></w:p>"
                                        "</w:body></w:document>")
    monkeypatch.setattr(tempfile, "tempdir", str(scratch))
    monkeypatch.setenv("NO_PROXY", "127.0.0.1")
    server = ThreadingHTTPServer(("127.0.0.1", 0), partial(Handler, directory=str(www)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_port}"
    server.shutdown()
    server.server_close()
    assert list(scratch.iterdir()) == []


@pytest.mark.parametrize("splitter, name", [(PDFParagraphSplitter, "sample.pdf"),
                                            (DOCxParagraphSplitter, "sample.docx")])
def test_url(site, splitter, name):
    assert list(splitter().chunk(f"{site}/{name}")) == [SENTENCE]


def test_url_of_a_pdf_needs_no_textract(site, monkeypatch):
    monkeypatch.setitem(sys.modules, "textract", None)
    assert list(PDFParagraphSplitter().chunk(f"{site}/sample.pdf")) == [SENTENCE]


def test_url_of_a_doc_gives_antiword_the_same_bytes(site, tmp_path, monkeypatch):
    """A stand-in for the ``antiword`` program answers only when its file equals the one on the server."""
    antiword = tmp_path / "antiword"
    antiword.write_text(f'#!/bin/sh\ncmp -s "$1" "{tmp_path}/www/sample.doc" && echo "{SENTENCE}"\n')
    antiword.chmod(0o755)
    monkeypatch.setenv("PATH", f"{tmp_path}:/usr/bin:/bin")
    assert list(DOCParagraphSplitter().chunk(f"{site}/sample.doc")) == [SENTENCE]


@pytest.mark.parametrize("splitter", [PDFParagraphSplitter, DOCParagraphSplitter, DOCxParagraphSplitter])
def test_a_missing_document_raises(site, splitter):
    with pytest.raises(requests.HTTPError, match="404"):
        list(splitter().chunk(f"{site}/none"))


def test_a_server_that_does_not_answer_raises(site, monkeypatch):
    monkeypatch.setattr("ovos_document_chunkers.files._download.TIMEOUT", 0.2)
    with pytest.raises(requests.Timeout):
        list(DOCxParagraphSplitter().chunk(f"{site}/slow.docx"))


def test_a_local_name_that_starts_with_http(site, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path / "www")
    (tmp_path / "www" / "sample.docx").rename("http-guide.docx")
    assert list(DOCxParagraphSplitter().chunk("http-guide.docx")) == [SENTENCE]
