# ovos-document-chunkers

A Python library that splits text, Markdown, HTML, PDF, DOC and DOCX documents into strings.
It is a plain import. It declares no entry point.

## Map

| Path | Content |
| :--- | :--- |
| `ovos_document_chunkers/__init__.py` | the public classes (`__all__`) |
| `ovos_document_chunkers/base.py` | `AbstractDocumentChunker`, `AbstractTextDocumentChunker` |
| `ovos_document_chunkers/text/` | regular expression, PySBD, SaT and WtP splitters |
| `ovos_document_chunkers/files/` | Markdown, HTML, PDF, DOC and DOCX splitters |
| `ovos_document_chunkers/files/_pdfminer.py` | PDF layout and right-to-left text |
| `ovos_document_chunkers/files/_download.py` | URL download for PDF, DOC and DOCX |
| `tests/` | pytest suite |
| `docs/` | user pages, in the order that `docs/index.md` gives |

## Setup and tests

```bash
uv venv
uv pip install --python .venv/bin/python --prerelease=allow -e '.[test]'
.venv/bin/pytest tests -v
python3 docs/check_examples.py
```

`.github/workflows/build_tests.yml` runs `tests` through the `build-tests.yml` workflow of `OpenVoiceOS/gh-automations`.
That workflow builds the package, installs it with the `test` extra and runs `pytest tests -v`.
No workflow runs a linter or `docs/check_examples.py`.

## Rules that the tests enforce

- `test_readme_imports.py`: each `from ovos_document_chunkers` line in `README.md` must run.
  The number of different lines must equal the number of `#### Example` headings.
- `test_readme_imports.py`: each name in `__all__` must be the exported class.
- `test_optional_extras.py`: `textract-py3`, `wtpsplit` and `pdfminer.six` stay out of the default requirements.
  A missing extra raises an `ImportError` that names it.
- `test_short_text.py`: the default limits are 5 (`min_words`) and 4 (`min_line_words`).
  The PDF, DOC and DOCX splitters never give an empty paragraph.
- `test_url_documents.py`: a URL download leaves no temporary file, and an error status or a time limit raises.
- `test_pdf_paragraphs.py`: the paragraphs and the reading order of drawn PDF files.

## Release

- Pull requests go to `dev`. A merge runs `release_workflow.yml`, which publishes a prerelease.
  A merge that changes only documentation publishes nothing.
- The workflow writes `ovos_document_chunkers/version.py`. Do not edit it.
- A push to `master` runs `publish_stable.yml`.
