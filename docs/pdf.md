# PDF files

<!-- agent-hint
covers: how the PDF splitters read the layout, the direction of the text and the limits
source: ovos_document_chunkers/files/pdf.py, ovos_document_chunkers/files/_pdfminer.py, tests/test_pdf_paragraphs.py
generated: no
verify: python3 docs/check_examples.py
see: files.md, api.md
-->

This page shows how the library reads a PDF into paragraphs.
The PDF splitters need the `pdf` extra.

```bash
uv pip install --prerelease=allow "ovos-document-chunkers[pdf]"
```

```python
from ovos_document_chunkers import PDFParagraphSplitter

for paragraph in PDFParagraphSplitter().chunk("paper.pdf"):
    print(paragraph)
```

The input is a path or a URL.

## Paragraphs and lines

A paragraph is one text block that `pdfminer.six` finds in the page layout.

- A paragraph keeps the line breaks of the page.
- Two columns stay apart.
- Words that the file writes later, such as words in bold, stay in their line.
- Text inside a figure is read.
- A block does not continue on the next page.

`PDFSentenceSplitter` gives these lines one at a time. It does not look for sentence ends.

A word with a hyphen at the end of a line becomes whole when the second part starts with a lower-case letter.
A compound word that breaks at its own hyphen then loses that hyphen.

The `min_words` and `min_line_words` keys leave out short text. See [Short text](files.md#short-text).

## Right-to-left text

The library puts Hebrew and Arabic text in reading order.

- The words of the text block give the direction of its lines, with two exceptions. A line with only Hebrew or Arabic letters is always read from right to left. A line with no Hebrew or Arabic letter is read from left to right when it ends with `.`, `,`, `:`, `;`, `!` or `?` on the right. Its left end must have none of these marks.
- Numbers and left-to-right words keep their order.
- Brackets turn to match the direction.
- The glyph forms of Hebrew and Arabic letters become the usual letters.

One case is wrong. A Latin citation that wraps inside its brackets is misread in a right-to-left paragraph.
[Issue 40](https://github.com/OpenVoiceOS/ovos-document-chunkers/issues/40) tracks it.

## What the reader leaves out

The reader does no optical character recognition. A scanned page with no text layer gives no text.
A glyph that has no Unicode value is left out.

---
[← Prev](files.md) · [Home](index.md) · [Next →](api.md)
