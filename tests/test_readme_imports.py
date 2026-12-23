"""The package exports each class that `__all__` lists, and the imports in the README work."""
import re
from pathlib import Path

import pytest

import ovos_document_chunkers

README = (Path(__file__).parent.parent / "README.md").read_text(encoding="utf-8")
IMPORTS = sorted(set(re.findall(r"^from ovos_document_chunkers\S* import .+$", README, re.M)))


@pytest.mark.parametrize("name", ovos_document_chunkers.__all__)
def test_each_listed_class_is_exported(name):
    assert getattr(ovos_document_chunkers, name).__name__ == name


def test_the_readme_has_an_import_for_each_example():
    assert len(IMPORTS) == README.count("#### Example")


@pytest.mark.parametrize("line", IMPORTS)
def test_readme_import(line):
    exec(line, {})
