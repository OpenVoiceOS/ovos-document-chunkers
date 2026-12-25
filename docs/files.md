# Document files

<!-- agent-hint
covers: the inputs, rules and limits of the Markdown, HTML, DOC and DOCX splitters, and the short text keys
source: ovos_document_chunkers/files/markdown.py, ovos_document_chunkers/files/webpages.py, ovos_document_chunkers/files/doc.py, ovos_document_chunkers/files/docx.py, ovos_document_chunkers/files/_download.py
generated: no
verify: python3 docs/check_examples.py
see: pdf.md, api.md
-->

This page shows what each document splitter accepts and what it leaves out.
The [PDF files](pdf.md) page covers PDF.

```python
from ovos_document_chunkers import MarkdownParagraphSplitter

markdown = "# Title\n\nThe text of the first section."

for paragraph in MarkdownParagraphSplitter().chunk(markdown):
    print(paragraph)
```

## Inputs

| Format | URL | Local path | The document as a string |
| :--- | :--- | :--- | :--- |
| Markdown | starts with `http` | a file that ends in `.md` | yes |
| HTML | starts with `http` | a file that ends in `.html` | yes |
| PDF, DOC, DOCX | starts with `http://` or `https://` | yes | no |

For Markdown and HTML, a string that is not a URL or a matching file is the document itself.
A text that starts with `http` is read as a URL.

A URL with an error status raises `requests.HTTPError`.
The PDF, DOC and DOCX splitters wait at most 30 seconds to connect and for each next block of data.
They copy the file to a temporary folder and remove it after they read it.
The Markdown and HTML splitters set no time limit.

## Markdown

`MarkdownParagraphSplitter` gives one item for each section, not for each paragraph.
An item starts with the headings that lead to the section, each after ` - `. An empty line and the text follow.
`chunk(data, include_title=False)` gives the text only.

A section with `<details>` blocks gives one item for each part.

`MarkdownSentenceSplitter` gives the lines of each section, one at a time.
It leaves out empty lines, but a line of only spaces in a code block gives an empty string.

Only headings that start with `#` make a section. A heading that skips a level, such as `###` directly under `#`, makes no section when no `##` heading follows under the same `#`. It stays as text in the section above it.

The splitters leave out this text:

- all of a document that has no `#` heading
- all of a document where a heading underlined with `=` (level 1) or `-` (level 2) has a higher level than each `#` heading
- the text before the first heading of the highest level that the document uses
- the text between a heading and its first subheading one level below
- a section that starts with a list
- all but the last of two sections that have the same heading under the same parent

A list after other text in a section comes out as quoted items on one line.
The splitters remove the `[` and `]` characters from the text.

## HTML

`HTMLParagraphSplitter` removes the `script` and `style` elements and all tags.
A `div` or `br` tag becomes a line break. A heading or paragraph starts after an empty line.

Then it filters the lines:

- A line that contains `cookie`, in upper or lower case, is left out.
- A line with fewer than 5 words is left out, and it ends the paragraph.
- These words do not count: `the`, `a`, `an`, `to`, `of`, `for`, `as`, `and`, `it`, `in`, `we`, `i`.

As a result, menu entries and short headings are not in the output.

`HTMLSentenceSplitter` splits each line of these paragraphs into sentences. It keeps the sentences with more than 4 words.

These are the limits of the HTML splitters:

- HTML entities, such as `&amp;`, stay as they are.
- A heading or paragraph on more than one source line can keep its tags in the output.
- The splitters read no config key.

## DOCX

The DOCX splitters are in the default install.
They read the headers, then the body, then the footers.
`DOCxParagraphSplitter` gives one item for each Word paragraph. A single line break in a paragraph stays in the item. Two line breaks in a row start another item.

## DOC

The DOC splitters need the `doc` extra and the `antiword` program.

```python
from ovos_document_chunkers import DOCParagraphSplitter

for paragraph in DOCParagraphSplitter().chunk("letter.doc"):
    print(paragraph)
```

`textract` runs `antiword`. An empty line in its output ends a paragraph.

## Short text

The PDF, DOC and DOCX splitters leave out short text, such as page numbers. Two config keys set the limits:

| Key | Default | What it leaves out |
| :--- | :--- | :--- |
| `min_words` | 5 | A paragraph with fewer than this number of words of four or more characters |
| `min_line_words` | 4 | A line with fewer than this number of words. Only the sentence classes read this key |

This splitter keeps each paragraph that is not empty:

```python
from ovos_document_chunkers import DOCxParagraphSplitter

splitter = DOCxParagraphSplitter({"min_words": 0})
```

## Sentences from a document

The sentence classes for Markdown, PDF, DOC and DOCX give lines, not sentences.
To get sentences, join the lines of each paragraph and use a [text splitter](text.md):

```python
from ovos_document_chunkers import PDFParagraphSplitter, PySBDSentenceSplitter

sentences = PySBDSentenceSplitter({"lang": "en"})

for paragraph in PDFParagraphSplitter().chunk("paper.pdf"):
    for sentence in sentences.chunk(paragraph.replace("\n", " ")):
        print(sentence)
```

---
[← Prev](text.md) · [Home](index.md) · [Next →](pdf.md)
