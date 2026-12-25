# API

<!-- agent-hint
covers: the public classes, their constructors, their config keys and the base classes
source: ovos_document_chunkers/__init__.py, ovos_document_chunkers/base.py, ovos_document_chunkers/text/, ovos_document_chunkers/files/
generated: no
verify: python3 docs/check_examples.py
see: text.md, files.md
-->

This page lists the public names of the library.

## Classes

Import each class from `ovos_document_chunkers`.

| Class | Module | Extra |
| :--- | :--- | :--- |
| `RegexSentenceSplitter` | `text.sentence` | none |
| `PySBDSentenceSplitter` | `text.sentence` | none |
| `SaTSentenceSplitter` | `text.sentence` | `wtpsplit` |
| `WtPSentenceSplitter` | `text.sentence` | `wtpsplit` |
| `RegexParagraphSplitter` | `text.paragraphs` | none |
| `SaTParagraphSplitter` | `text.paragraphs` | `wtpsplit` |
| `WtPParagraphSplitter` | `text.paragraphs` | `wtpsplit` |
| `MarkdownSentenceSplitter` | `files.markdown` | none |
| `MarkdownParagraphSplitter` | `files.markdown` | none |
| `HTMLSentenceSplitter` | `files.webpages` | none |
| `HTMLParagraphSplitter` | `files.webpages` | none |
| `PDFSentenceSplitter` | `files.pdf` | `pdf` |
| `PDFParagraphSplitter` | `files.pdf` | `pdf` |
| `DOCSentenceSplitter` | `files.doc` | `doc` |
| `DOCParagraphSplitter` | `files.doc` | `doc` |
| `DOCxSentenceSplitter` | `files.docx` | none |
| `DOCxParagraphSplitter` | `files.docx` | none |

## Constructor and `chunk`

Each class takes an optional `config` dictionary.
The SaT and WtP classes also take an optional `splitter` argument, which is a loaded model.

`chunk(data)` gives strings. Only `SaTParagraphSplitter` gives lists of strings. See [Paragraphs](text.md#paragraphs).

`PySBDSentenceSplitter` and `HTMLParagraphSplitter` return a list.
The other classes return a generator. A generator does no work until you read it.

The PDF and DOC classes raise `ImportError` for a missing extra when you read the result.
The SaT and WtP classes raise it when you create them.

## Config keys

| Key | Default | Classes |
| :--- | :--- | :--- |
| `lang` | `"en"` | `PySBDSentenceSplitter` |
| `model` | `"sat-3l-sm"` | `SaTSentenceSplitter`, `SaTParagraphSplitter` |
| `model` | `"wtp-bert-mini"` | `WtPSentenceSplitter`, `WtPParagraphSplitter` |
| `use_cuda` | not set | `SaTSentenceSplitter`, `SaTParagraphSplitter`, `WtPSentenceSplitter`, `WtPParagraphSplitter` |
| `use_onnx` | `True` | `WtPSentenceSplitter`, `WtPParagraphSplitter` |
| `min_words` | `5` | `PDFSentenceSplitter`, `PDFParagraphSplitter`, `DOCSentenceSplitter`, `DOCParagraphSplitter`, `DOCxSentenceSplitter`, `DOCxParagraphSplitter` |
| `min_line_words` | `4` | `PDFSentenceSplitter`, `DOCSentenceSplitter`, `DOCxSentenceSplitter` |

The classes that are not in this table read no config key.

The default of `model` applies only to an empty or absent config.
A config that is not empty must hold `model`, or the class raises a `KeyError`.

## Base classes

The module `ovos_document_chunkers.base` has two base classes:

- `AbstractDocumentChunker(config)` stores the dictionary in `self.config` and declares `chunk(data)`.
- `AbstractTextDocumentChunker` is the subclass for text input. All the splitters derive from it.

To add a splitter, subclass `AbstractTextDocumentChunker` and write `chunk(data)`.

```python
from ovos_document_chunkers.base import AbstractTextDocumentChunker


class LineSplitter(AbstractTextDocumentChunker):
    def chunk(self, data: str):
        yield from data.splitlines()


splitter = LineSplitter({})
```

---
[← Prev](pdf.md) · [Home](index.md)
