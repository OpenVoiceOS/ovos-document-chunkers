# Text splitters

<!-- agent-hint
covers: the regular expression, PySBD, SaT and WtP splitters for plain text
source: ovos_document_chunkers/text/sentence.py, ovos_document_chunkers/text/paragraphs.py
generated: no
verify: python3 docs/check_examples.py
see: api.md, files.md
-->

This page shows how to split a string into sentences or paragraphs.
Four engines do the work: regular expressions, PySBD, SaT and WtP.

## Regular expressions

These splitters are in the default install. They use no model and no config key.

```python
from ovos_document_chunkers import RegexSentenceSplitter, RegexParagraphSplitter

text = "First line. It has two sentences.\nSecond line.\n\nSecond paragraph."

for sentence in RegexSentenceSplitter().chunk(text):
    print(sentence)

for paragraph in RegexParagraphSplitter().chunk(text):
    print(paragraph)
```

Both splitters use the `quebra_frases` library.

- `RegexSentenceSplitter` splits each line on its own, so a line break always ends a sentence.
- `RegexParagraphSplitter` ends a paragraph at an empty line. A single line break stays in the paragraph.
- When `quebra_frases` raises an error, the splitter gives that piece of text without a split.

## PySBD

PySBD is a rule-based segmenter. It is in the default install. It splits sentences only.

```python
from ovos_document_chunkers import PySBDSentenceSplitter

splitter = PySBDSentenceSplitter({"lang": "en"})

for sentence in splitter.chunk("This is a sentence. This is another one!"):
    print(sentence)
```

The `lang` key takes a PySBD language code. The default is `en`.
The splitter passes the code to PySBD without a change.
A code with a region, such as `es-CO`, raises a `ValueError`.
A sentence keeps the white space that follows it.

The table shows the OpenVoiceOS leader languages in PySBD 0.3.4:

| Language | `lang` value |
| :--- | :--- |
| pt-PT | not supported |
| pt-BR | not supported |
| es-CO | `es` |
| fr-FR | `fr` |
| it-IT | `it` |
| de-DE | `de` |
| nl-NL | `nl` |
| da-DK | `da` |
| kab | not supported |
| hi-IN | `hi` |
| bn-IN | not supported |
| mwr | not supported |

To print all the codes of your PySBD install, run this command:

```bash
python -c "from pysbd.languages import LANGUAGE_CODES; print(*sorted(LANGUAGE_CODES))"
```

## SaT and WtP

SaT (Segment any Text) and WtP (Where's the Point) are neural models.
The [wtpsplit page](https://pypi.org/project/wtpsplit/) gives 85 languages for SaT and has the table of supported languages.
Portuguese (`pt`) and Bengali (`bn`) are in the table.
Of the OpenVoiceOS leader languages, only `kab` and `mwr` are not in the table.

The `wtpsplit` library runs the two kinds of model. Install the `wtpsplit` extra first:

```bash
uv pip install --prerelease=allow "ovos-document-chunkers[wtpsplit]" torch
```

The WtP models with `bert` in their name run on `onnxruntime` by default.
Install it also for these models:

```bash
uv pip install onnxruntime
```

For `use_cuda` with these models, install the `onnxruntime-gpu` package in place of `onnxruntime`.

![The figure shows SaT as it splits a speech transcript, mixed German and English text, and song lyrics into sentences.](../img.png)

```python
from ovos_document_chunkers import SaTSentenceSplitter

splitter = SaTSentenceSplitter({"model": "sat-3l-sm", "use_cuda": False})

for sentence in splitter.chunk("This is a sentence. And this is another one."):
    print(sentence)
```

### Config

- `model` is the model name. A config that is not empty must hold it.
- `use_cuda` runs the model on a CUDA device. A PyTorch model also changes to half precision.
- `use_onnx` applies to the WtP models with `bert` in their name. When it is true, they run on `onnxruntime`.

A splitter with no config loads `sat-3l-sm` for SaT, or `wtp-bert-mini` for WtP.
An unknown model name fails an `assert`.

### SaT models

`sat-1l`, `sat-3l`, `sat-3l-sm`, `sat-3l-lora`, `sat-6l`, `sat-6l-sm`, `sat-9l`, `sat-9l-sm`, `sat-12l`, `sat-12l-sm`, `sat-12l-lora`

The class accepts these names.
The [wtpsplit model table](https://pypi.org/project/wtpsplit/) does not list `sat-9l-sm`.
The names that end in `-lora` are modules for `sat-3l` and `sat-12l`.
`wtpsplit` loads such a module with its `style_or_domain` and `language` arguments, which the class does not set.
To use one, load the model yourself and pass it as `splitter`.

### WtP models

`wtp-bert-tiny`, `wtp-bert-mini`, `wtp-canine-s-1l`, `wtp-canine-s-1l-no-adapters`, `wtp-canine-s-3l`, `wtp-canine-s-3l-no-adapters`, `wtp-canine-s-6l`, `wtp-canine-s-6l-no-adapters`, `wtp-canine-s-9l`, `wtp-canine-s-9l-no-adapters`, `wtp-canine-s-12l`, `wtp-canine-s-12l-no-adapters`

### Paragraphs

```python
from ovos_document_chunkers import WtPParagraphSplitter

splitter = WtPParagraphSplitter({"model": "wtp-bert-mini"})

for sentence in splitter.chunk("This is a paragraph.\n\nThis is another paragraph."):
    print(sentence)
```

The two paragraph classes call `wtpsplit` in paragraph mode, which gives each paragraph as a list of sentences.

- `SaTParagraphSplitter` gives these lists, one for each paragraph.
- `WtPParagraphSplitter` gives the sentences of all the paragraphs one by one. Its output does not show where a paragraph ends.

### Use a model that you loaded

The SaT and WtP classes take a second argument, `splitter`. It is a model object with a `split` method.
The class then loads no model, and it does not import `wtpsplit`.
The `use_cuda` and `use_onnx` keys then have no effect.

```python
from wtpsplit import SaT
from ovos_document_chunkers import SaTSentenceSplitter

model = SaT("sat-3l-sm")
splitter = SaTSentenceSplitter(splitter=model)
```

## References

- Frohmann, M., Sterner, I., Vulić, I., Minixhofer, B., and Schedl, M. (2024). Segment Any Text: A Universal Approach for Robust, Efficient and Adaptable Sentence Segmentation. [arXiv:2406.16678](https://arxiv.org/abs/2406.16678).
- Minixhofer, B., Pfeiffer, J., and Vulić, I. (2023). Where's the Point? Self-Supervised Multilingual Punctuation-Agnostic Sentence Segmentation. [ACL 2023](https://aclanthology.org/2023.acl-long.398/), DOI 10.18653/v1/2023.acl-long.398.
- Sadvilkar, N., and Neumann, M. (2020). PySBD: Pragmatic Sentence Boundary Disambiguation. [arXiv:2010.09657](https://arxiv.org/abs/2010.09657).

---
[Home](index.md) · [Next →](files.md)
