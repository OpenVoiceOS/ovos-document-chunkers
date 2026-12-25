# Document Chunkers

<!-- agent-hint
covers: what the library does, how to install it, two examples and the list of splitter classes
source: ovos_document_chunkers/__init__.py, pyproject.toml, tests/test_optional_extras.py
generated: no
verify: python3 docs/check_examples.py
see: docs/index.md
-->

Document Chunkers is a Python library that splits text and documents into smaller pieces.
Use it to prepare text for natural language processing (NLP) and for embeddings.
It reads plain text, Markdown, HTML, PDF, DOC and DOCX input.

It is a library that you import. It registers no plugin, so `mycroft.conf` has no entry for it.

## Install

```bash
uv pip install --prerelease=allow ovos-document-chunkers
```

The flag is necessary because these pages describe a prerelease, and the stable release has no optional extras.

The default install reads plain text, Markdown, HTML and DOCX. It includes the PySBD segmenter.
The other formats and segmenters are optional extras:

| Extra | Adds | Also needs |
| :--- | :--- | :--- |
| `pdf` | the PDF splitters | nothing more |
| `doc` | the DOC splitters | the `antiword` program |
| `wtpsplit` | the SaT and WtP splitters | `torch`, or `onnxruntime` for the WtP BERT models |

```bash
uv pip install --prerelease=allow "ovos-document-chunkers[pdf,doc]"
```

A splitter without its extra raises an `ImportError` that names the extra.

The `pdf` extra installs `pdfminer.six`, which has an MIT license.
The `doc` extra installs `textract-py3`, which brings GPL and LGPL packages (`extract-msg`, `pcodedmp`, `rtfde`).
The `wtpsplit` extra brings an LGPL package (`mosestokenizer`).
The default requirements of `wtpsplit` do not include `torch` or `onnxruntime`.

## Examples

Each splitter has a `chunk(data)` method that returns the pieces of the input.

#### Example: split plain text

```python
from ovos_document_chunkers import RegexSentenceSplitter, RegexParagraphSplitter

print(list(RegexSentenceSplitter().chunk("One sentence. Another sentence.")))
print(list(RegexParagraphSplitter().chunk("One block.\n\nAnother block.")))
```

```text
['One sentence.', 'Another sentence.']
['One block.', 'Another block.']
```

#### Example: split a DOCX file

```python
from ovos_document_chunkers import DOCxParagraphSplitter

for paragraph in DOCxParagraphSplitter().chunk("report.docx"):
    print(paragraph)
```

## Splitters

| Input | Sentence class | Paragraph class |
| :--- | :--- | :--- |
| Plain text, regular expressions | `RegexSentenceSplitter` | `RegexParagraphSplitter` |
| Plain text, PySBD | `PySBDSentenceSplitter` | none |
| Plain text, SaT | `SaTSentenceSplitter` | `SaTParagraphSplitter` |
| Plain text, WtP | `WtPSentenceSplitter` | `WtPParagraphSplitter` |
| Markdown | `MarkdownSentenceSplitter` | `MarkdownParagraphSplitter` |
| HTML | `HTMLSentenceSplitter` | `HTMLParagraphSplitter` |
| PDF | `PDFSentenceSplitter` | `PDFParagraphSplitter` |
| DOC | `DOCSentenceSplitter` | `DOCParagraphSplitter` |
| DOCX | `DOCxSentenceSplitter` | `DOCxParagraphSplitter` |

The sentence classes for Markdown, PDF, DOC and DOCX do not look for sentence ends. They give one line at a time.
The page [Document files](docs/files.md) shows how to get sentences from these formats.

`SaTParagraphSplitter` gives each paragraph as a list of sentences, and `WtPParagraphSplitter` gives single sentences.
See [Paragraphs](docs/text.md#paragraphs).

## Documentation

| Page | What you get there |
| :--- | :--- |
| [Text splitters](docs/text.md) | The four ways to split plain text, their models and their languages |
| [Document files](docs/files.md) | Markdown, HTML, DOC and DOCX: inputs, rules and limits |
| [PDF files](docs/pdf.md) | How the library reads the layout of a PDF |
| [API](docs/api.md) | Classes, config keys and base classes |
| [OVOS technical manual](https://openvoiceos.github.io/beta-technical-manual/ecosystem-index/) | The list of OpenVoiceOS repositories, with this library |

## Credits

![image](https://github.com/user-attachments/assets/809588a2-32a2-406c-98c0-f88bf7753cb4)

> This work was sponsored by VisioLab, part of [Royal Dutch Visio](https://visio.org/), is the test, education, and research center in the field of (innovative) assistive technology for blind and visually impaired people and professionals. We explore (new) technological developments such as Voice, VR and AI and make the knowledge and expertise we gain available to everyone.

## License

MIT, as `pyproject.toml` declares.
