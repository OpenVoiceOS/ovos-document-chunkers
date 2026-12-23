# Document Chunkers

Document Chunkers is a Python library that splits raw documents into sentences or paragraphs. Use it to prepare text for natural language processing (NLP) tasks. The library reads plain text, Markdown, HTML, PDF, DOC, and DOCX input.

- [Text Segmenters](#text-segmenters)
    - [Supported Models](#supported-models)
    - [Usage](#usage)
        - [Example: Using SaT for Sentence Segmentation](#example-using-sat-for-sentence-segmentation)
        - [Example: Using WtP for Paragraph Segmentation](#example-using-wtp-for-paragraph-segmentation)
        - [Example: Using PySBD for Sentence Segmentation](#example-using-pysbd-for-sentence-segmentation)
- [File Formats](#file-formats)
    - [Supported File Formats](#supported-file-formats)
    - [Usage](#usage-1)
        - [Example using MarkdownSentenceSplitter](#example-using-markdownsentencesplitter)
        - [Example using MarkdownParagraphSplitter](#example-using-markdownparagraphsplitter)
        - [Example using HTMLSentenceSplitter](#example-using-htmlsentencesplitter)
        - [Example using HTMLParagraphSplitter](#example-using-htmlparagraphsplitter)
        - [Example using PDFParagraphSplitter](#example-using-pdfparagraphsplitter)

## Install

```bash
pip install ovos-document-chunkers
```

The default install reads plain text, Markdown, HTML and DOCX, and includes the PySBD segmenter. The other formats and segmenters are optional extras:

| Extra      | Adds                        | Also needs                                             |
| ---------- | --------------------------- | ------------------------------------------------------ |
| `pdf`      | the PDF splitters           | nothing                                                |
| `doc`      | the Microsoft DOC splitters | the `antiword` program                                 |
| `wtpsplit` | the SaT and WtP segmenters  | `torch`; the WtP BERT models use `onnxruntime` instead |

```bash
pip install 'ovos-document-chunkers[pdf,doc]'
```

A splitter without its extra raises an `ImportError` that names the extra. `pdf` installs `pdfminer.six`, which has an MIT licence. `doc` installs `textract-py3`, which brings GPL and LGPL packages (`extract-msg`, `pcodedmp`, `rtfde`). `wtpsplit` brings an LGPL package (`mosestokenizer`).

## Text Segmenters

![img.png](img.png)

A text segmenter splits plain text into sentences or paragraphs. This library wraps three segmentation models.

- **SaT** &mdash; [Segment Any Text](https://arxiv.org/abs/2406.16678) by Markus Frohmann, Igor Sterner, Benjamin Minixhofer, Ivan Vulić, and Markus Schedl. Covers 85 languages.
- **WtP** &mdash; [Where's the Point? Self-Supervised Multilingual Punctuation-Agnostic Sentence Segmentation](https://aclanthology.org/2023.acl-long.398/) by Benjamin Minixhofer, Jonas Pfeiffer, and Ivan Vulić. Covers 85 languages.
- **PySBD** &mdash; [{P}y{SBD}: Pragmatic Sentence Boundary Disambiguation](https://arxiv.org/abs/2010.09657) by Nipun Sadvilkar and Mark Neumann. A rule-based, lightweight model that covers 22 languages.

### Usage

#### Example: Using SaT for Sentence Segmentation

SaT and WtP need the `wtpsplit` extra.

```python
from ovos_document_chunkers import SaTSentenceSplitter

config = {"model": "sat-3l-sm", "use_cuda": False}
splitter = SaTSentenceSplitter(config)

text = "This is a sentence. And this is another one."
sentences = splitter.chunk(text)

for sentence in sentences:
    print(sentence)
```

#### Example: Using WtP for Paragraph Segmentation

```python
from ovos_document_chunkers import WtPParagraphSplitter

config = {"model": "wtp-bert-mini", "use_cuda": False}
splitter = WtPParagraphSplitter(config)

text = "This is a paragraph. It contains multiple sentences.\n\nThis is another paragraph."
paragraphs = splitter.chunk(text)

for paragraph in paragraphs:
    print(paragraph)
```

#### Example: Using PySBD for Sentence Segmentation

```python
from ovos_document_chunkers import PySBDSentenceSplitter

config = {"lang": "en"}
splitter = PySBDSentenceSplitter(config)

text = "This is a sentence. This is another one!"
sentences = splitter.chunk(text)

for sentence in sentences:
    print(sentence)
```

## File Formats

A file splitter reads a document in a given file format, then splits its text into sentences or paragraphs. Each splitter accepts a URL, a local path, or the raw file text.

### Supported File Formats

| Type     | Description                                                  | Class Name                | Expected Input                      | File Extension |
|----------|----------------------------------------------------------------|---------------------------|--------------------------------------|-----------------|
| Markdown | Splits Markdown text into sentences or paragraphs             | MarkdownSentenceSplitter  | String (url, path or Markdown text) | .md             |
|          |                                                                  | MarkdownParagraphSplitter | String (url, path or Markdown text) | .md             |
| HTML     | Splits HTML text into sentences or paragraphs                 | HTMLSentenceSplitter      | String (url, path or HTML text)     | .html           |
|          |                                                                  | HTMLParagraphSplitter     | String (url, path or HTML text)     | .html           |
| PDF      | Splits PDF documents into sentences or paragraphs              | PDFSentenceSplitter       | String (url or path to PDF file)    | .pdf            |
|          |                                                                  | PDFParagraphSplitter      | String (url or path to PDF file)    | .pdf            |
| doc      | Splits Microsoft doc documents into sentences or paragraphs    | DOCSentenceSplitter       | String (url or path to doc file)    | .doc            |
|          |                                                                  | DOCParagraphSplitter      | String (url or path to doc file)    | .doc            |
| docx     | Splits Microsoft docx documents into sentences or paragraphs   | DOCxSentenceSplitter      | String (url or path to docx file)   | .docx           |
|          |                                                                  | DOCxParagraphSplitter     | String (url or path to docx file)   | .docx           |

### Usage

#### Example using MarkdownSentenceSplitter

```python
from ovos_document_chunkers.text.markdown import MarkdownSentenceSplitter
import requests

markdown_text = requests.get("https://github.com/OpenVoiceOS/ovos-core/raw/dev/README.md").text

sentence_splitter = MarkdownSentenceSplitter()
sentences = sentence_splitter.chunk(markdown_text)

print("Sentences:")
for sentence in sentences:
    print(sentence)
```

#### Example using MarkdownParagraphSplitter

```python
from ovos_document_chunkers.text.markdown import MarkdownParagraphSplitter
import requests

markdown_text = requests.get("https://github.com/OpenVoiceOS/ovos-core/raw/dev/README.md").text

paragraph_splitter = MarkdownParagraphSplitter()
paragraphs = paragraph_splitter.chunk(markdown_text)

print("\nParagraphs:")
for paragraph in paragraphs:
    print(paragraph)
```

#### Example using HTMLSentenceSplitter

```python
from ovos_document_chunkers import HTMLSentenceSplitter
import requests

html_text = requests.get("https://www.gofundme.com/f/openvoiceos").text

sentence_splitter = HTMLSentenceSplitter()
sentences = sentence_splitter.chunk(html_text)

print("Sentences:")
for sentence in sentences:
    print(sentence)
```

#### Example using HTMLParagraphSplitter

```python
from ovos_document_chunkers import HTMLParagraphSplitter
import requests

html_text = requests.get("https://www.gofundme.com/f/openvoiceos").text

paragraph_splitter = HTMLParagraphSplitter()
paragraphs = paragraph_splitter.chunk(html_text)

print("\nParagraphs:")
for paragraph in paragraphs:
    print(paragraph)
```

#### Example using PDFParagraphSplitter

This splitter needs the `pdf` extra.

```python
from ovos_document_chunkers import PDFParagraphSplitter

pdf_path = "/path/to/your/pdf/document.pdf"

paragraph_splitter = PDFParagraphSplitter()
paragraphs = paragraph_splitter.chunk(pdf_path)

print("\nParagraphs:")
for paragraph in paragraphs:
    print(paragraph)
```

#### Short paragraphs and lines

The PDF, doc and docx splitters leave out short text, such as page numbers. Two config keys set the limits:

| Key | Default | What it leaves out |
| :--- | :--- | :--- |
| `min_words` | 5 | A paragraph with fewer words of four or more letters |
| `min_line_words` | 4 | A line with fewer words. Only the sentence splitters read it |

This example keeps each paragraph:

```python
paragraph_splitter = PDFParagraphSplitter({"min_words": 0})
```

## Related Projects

- [OpenVoiceOS/ovos-rag-solver](https://github.com/TigreGotico/ovos-rag-solver) &mdash; a retrieval-augmented generation solver that consumes chunked documents.

## Credits

![image](https://github.com/user-attachments/assets/809588a2-32a2-406c-98c0-f88bf7753cb4)

> This work was sponsored by VisioLab, part of [Royal Dutch Visio](https://visio.org/), is the test, education, and research center in the field of (innovative) assistive technology for blind and visually impaired people and professionals. We explore (new) technological developments such as Voice, VR and AI and make the knowledge and expertise we gain available to everyone.
