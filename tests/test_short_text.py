"""The limits for short paragraphs and lines are config keys of the PDF, doc and docx splitters."""
import importlib

import pytest

LONG = "The quick brown foxes jumped over several sleeping hounds yesterday."
TEXT = f"{LONG}\n\nLisbon is the capital of Portugal.\n\n \n\n12\nof 30 pages in all\n"


@pytest.fixture(params=[("pdf", "PDF", "read_text"), ("doc", "DOC", "read_text"), ("docx", "DOCx", "read_docx")],
                ids=lambda p: p[0])
def splitters(request, monkeypatch):
    """The paragraph and the sentence splitter of one format, over TEXT."""
    module, prefix, reader = request.param
    module = importlib.import_module(f"ovos_document_chunkers.files.{module}")
    monkeypatch.setattr(module, reader, lambda *args: TEXT)
    return getattr(module, f"{prefix}ParagraphSplitter"), getattr(module, f"{prefix}SentenceSplitter")


@pytest.mark.parametrize("config", [None, {"min_words": 5, "min_line_words": 4}])
def test_short_text_is_left_out_by_default(splitters, config):
    for splitter in splitters:
        assert list(splitter(config).chunk("sample")) == [LONG]


def test_min_words_keeps_short_paragraphs_and_never_an_empty_one(splitters):
    paragraphs, sentences = splitters
    assert list(paragraphs({"min_words": 3}).chunk("sample")) == [LONG, "Lisbon is the capital of Portugal."]
    assert list(paragraphs({"min_words": 0}).chunk("sample")) == [
        LONG, "Lisbon is the capital of Portugal.", "12\nof 30 pages in all"]
    assert list(sentences({"min_words": 0}).chunk("sample")) == [
        LONG, "Lisbon is the capital of Portugal.", "of 30 pages in all"]


def test_min_line_words_keeps_short_lines(splitters):
    assert list(splitters[1]({"min_words": 0, "min_line_words": 0}).chunk("sample")) == [
        LONG, "Lisbon is the capital of Portugal.", "12", "of 30 pages in all"]
