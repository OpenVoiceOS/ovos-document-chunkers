import re
import zipfile
from typing import Iterable, Optional, List, Dict
from xml.etree import ElementTree

import requests
from ovos_document_chunkers.base import AbstractTextDocumentChunker

# WordprocessingML elements that become text, besides the text runs
_WML = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
_BREAKS = {f"{_WML}p": "\n\n", f"{_WML}br": "\n", f"{_WML}cr": "\n", f"{_WML}tab": "\t"}


class DOCxSentenceSplitter(AbstractTextDocumentChunker):
    """
    A sentence splitter for Microsoft docx documents.

    This splitter breaks down Microsoft docx documents into sentences.

    Attributes:
        config (Dict): Configuration dictionary for the splitter.
                       ``min_words`` (default 5): a paragraph with fewer words
                       of four or more letters is left out. 0 keeps each paragraph.
                       ``min_line_words`` (default 4): a line with fewer words
                       is left out.
    """

    def __init__(self, config: Optional[Dict] = None):
        """
        Initialize the splitter with a configuration.

        Args:
            config (Optional[Dict]): Configuration dictionary for the splitter.
                                     Defaults to an empty dictionary if None.
        """
        config = config or {}
        super().__init__(config)
        self.splitter = DOCxParagraphSplitter(self.config)

    def chunk(self, data: str) -> Iterable[str]:
        """
        Split the input DOC text into sentences.

        Args:
            data (str): The DOC text to split.

        Returns:
            Iterable[str]: An iterable of sentences that are derived from the DOC text.
        """
        min_line_words = self.config.get("min_line_words", 4)
        for chunk in self.splitter.chunk(data):
            for p in chunk.split("\n"):
                if p.strip() and len(p.split()) >= min_line_words:
                    yield p.strip()


class DOCxParagraphSplitter(AbstractTextDocumentChunker):
    """
    A paragraph splitter for Microsoft docx documents.

    This splitter breaks down Microsoft docx documents into paragraphs.

    Attributes:
        config (Dict): Configuration dictionary for the splitter.
                       ``min_words`` (default 5): a paragraph with fewer words
                       of four or more letters is left out. 0 keeps each paragraph.
    """

    def __init__(self, config: Optional[Dict] = None):
        """
        Initialize the splitter with a configuration.

        Args:
            config (Optional[Dict]): Configuration dictionary for the splitter.
                                     Defaults to an empty dictionary if None.
        """
        config = config or {}
        super().__init__(config)

    def chunk(self, data: str) -> Iterable[str]:
        """
        Split the input DOC text into paragraphs.

        Args:
            data (str): The DOC text to split.

        Returns:
            Iterable[str]: An iterable of paragraphs extracted from the DOC text.
        """
        for chunk in parse_docx(data, min_words=self.config.get("min_words", 5)):
            yield chunk


def read_docx(path: str) -> str:
    """Return the text of the headers, the body and the footers, one blank line before each paragraph."""
    with zipfile.ZipFile(path) as docx:
        names = docx.namelist()
        parts = [n for n in names if re.match(r"word/header\d*\.xml", n)]
        parts.append("word/document.xml")
        parts += [n for n in names if re.match(r"word/footer\d*\.xml", n)]
        text = ""
        for part in parts:
            for node in ElementTree.fromstring(docx.read(part)).iter():
                text += (node.text or "") if node.tag == f"{_WML}t" else _BREAKS.get(node.tag, "")
    return text.strip()


def parse_docx(path: str,
               bad_words: Optional[List[str]] = None,
               stop_words: Optional[List[str]] = None,
               min_words: int = 5) -> Iterable[str]:
    """
    Extract and parse text from a Microsoft docx file, filtering out unwanted content.

    This function processes the Microsoft docx file at the given path, removing specified
    bad words and stop words, and ensuring that the resulting chunks meet
    a minimum word count.

    Args:
        path (str): The file path to the DOC document.
        bad_words (Optional[List[str]]): A list of words that, if found,
                                          will cause the chunk to be discarded.
                                          Defaults to an empty list.
        stop_words (Optional[List[str]]): A list of words to ignore in the word count.
                                           Defaults to an empty list.
        min_words (int): The minimum number of words of four or more letters
                         a chunk must contain to be yielded. Defaults to 5.

    Returns:
        Iterable[str]: An iterable of cleaned text chunks extracted from the DOC.
    """
    if path.startswith("http"):
        response = requests.get(path)
        response.raise_for_status()  # Raise an error for bad status codes
        path = response.text

    # Default values for bad_words and stop_words
    bad_words = bad_words or []
    # ignore in word count
    stop_words = stop_words or []

    text = read_docx(path)

    for chunk in text.split("\n\n"):
        words = [w for w in chunk.split() if w.lower() not in stop_words and len(w) > 3]
        lnorm = " ".join(words)
        if any([w in chunk.lower() for w in bad_words]):
            continue
        elif not chunk.strip() or len(lnorm.split()) < min_words:
            continue
        yield chunk.strip()


if __name__ == "__main__":
    doc_path = "/ovos-document-chunkers/ngi.docx"

    chunker = DOCxParagraphSplitter()
    chunker = DOCxSentenceSplitter()

    i = 0
    for chunk in chunker.chunk(doc_path):
        print("### chunk:", i, chunk.replace("\n", "  "))
        i += 1
