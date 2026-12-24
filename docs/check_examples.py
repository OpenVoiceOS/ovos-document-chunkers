#!/usr/bin/env python3
"""Compare the lists, tables and examples of README.md and docs/ with the source.

Standard library only: the sources are read as text or as an AST, never imported.
Exits 1 on a difference.
"""
import ast
import re
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PACKAGE = ROOT / "ovos_document_chunkers"
README = (ROOT / "README.md").read_text(encoding="utf-8")
API = (ROOT / "docs" / "api.md").read_text(encoding="utf-8")
TEXT = (ROOT / "docs" / "text.md").read_text(encoding="utf-8")
FILES = (ROOT / "docs" / "files.md").read_text(encoding="utf-8")
PAGES = [ROOT / "README.md", *sorted((ROOT / "docs").glob("*.md"))]

errors = []


def compare(what, page, code):
    print(f"compared {what}: {len(code)}")
    if page != code:
        errors.append(f"{what}\n  page: {page}\n  code: {code}")


def rows(text, header):
    """The cells of the table that starts with ``header``."""
    body = text.split(header + "\n", 1)[1].split("\n\n", 1)[0].splitlines()[1:]
    return [[cell.strip() for cell in line.strip().strip("|").split("|")] for line in body]


def names(cell):
    return re.findall(r"`([^`]+)`", cell)


def parse(path):
    return ast.parse(path.read_text(encoding="utf-8"))


# classes, their modules and their base classes
classes, modules = {}, {}
for path in sorted(PACKAGE.rglob("*.py")):
    module = ".".join(path.relative_to(PACKAGE).with_suffix("").parts)
    for node in parse(path).body:
        if isinstance(node, ast.ClassDef):
            classes[node.name], modules[node.name] = node, module

exported = next(ast.literal_eval(node.value) for node in parse(PACKAGE / "__init__.py").body
                if isinstance(node, ast.Assign) and node.targets[0].id == "__all__")

compare("class table of docs/api.md",
        sorted((names(r[0])[0], names(r[1])[0]) for r in rows(API, "| Class | Module | Extra |")),
        sorted((name, modules[name]) for name in exported))
compare("class table of README.md",
        sorted(n for r in rows(README, "| Input | Sentence class | Paragraph class |") for c in r[1:] for n in names(c)),
        sorted(exported))


def pair(label):
    """The sentence and paragraph class of a row of the README class table."""
    word = label.split()[-1]
    prefix = {"expressions": "Regex", "DOCX": "DOCx"}.get(word, word)
    return [[n for n in [f"{prefix}{kind}Splitter"] if n in exported] for kind in ("Sentence", "Paragraph")]


table = rows(README, "| Input | Sentence class | Paragraph class |")
compare("columns of the class table of README.md",
        [[names(r[1]), names(r[2])] for r in table],
        [pair(r[0]) for r in table])


def extra_of(name):
    """The extra cell of a class, as the ImportError messages of the source name the extras."""
    if name.startswith(("SaT", "WtP")):
        return "`wtpsplit`"
    return {"files.pdf": "`pdf`", "files.doc": "`doc`"}.get(modules[name], "none")


compare("extra column of docs/api.md",
        sorted((names(r[0])[0], r[2]) for r in rows(API, "| Class | Module | Extra |")),
        sorted((name, extra_of(name)) for name in exported))


def config_keys(name):
    """Config keys that a class reads itself, through a base class or through the splitter it builds."""
    node, keys, fallback = classes[name], {}, {}
    for call in ast.walk(node):
        if (isinstance(call, ast.BoolOp) and isinstance(call.values[0], ast.Name)
                and call.values[0].id == "config" and isinstance(call.values[-1], ast.Dict)):
            fallback = ast.literal_eval(call.values[-1])
    for item in ast.walk(node):
        if (isinstance(item, ast.Call) and isinstance(item.func, ast.Attribute) and item.func.attr == "get"
                and ast.unparse(item.func.value) == "self.config"):
            default = ast.literal_eval(item.args[1]) if len(item.args) > 1 else None
            keys[ast.literal_eval(item.args[0])] = default
        elif isinstance(item, ast.Subscript) and ast.unparse(item.value) == "self.config":
            key = ast.literal_eval(item.slice)
            keys[key] = fallback.get(key)
        elif (isinstance(item, ast.Call) and isinstance(item.func, ast.Name) and item.func.id in classes
              and [ast.unparse(a) for a in item.args] == ["self.config"]):
            keys.update(config_keys(item.func.id))
    for base in node.bases:
        if isinstance(base, ast.Name) and base.id in classes:
            keys = {**config_keys(base.id), **keys}
    return keys


def shown(value):
    if value is None:
        return "not set"
    return f'"{value}"' if isinstance(value, str) else str(value)


code_keys = {}
for name in exported:
    for key, default in config_keys(name).items():
        code_keys.setdefault((key, shown(default)), set()).add(name)
compare("config key table of docs/api.md",
        sorted((names(r[0])[0], r[1].strip("`"), sorted(names(r[2]))) for r in rows(API, "| Key | Default | Classes |")),
        sorted((key, default, sorted(who)) for (key, default), who in code_keys.items()))

compare("short text defaults of docs/files.md",
        sorted((names(r[0])[0], r[1]) for r in rows(FILES, "| Key | Default | What it leaves out |")),
        sorted((key, default) for (key, default) in code_keys if key.startswith("min_")))

# model lists
for name, title in (("SaTSentenceSplitter", "### SaT models"), ("WtPSentenceSplitter", "### WtP models")):
    models = next(ast.literal_eval(n.value) for n in classes[name].body
                  if isinstance(n, ast.Assign) and n.targets[0].id == "VALID_MODELS")
    compare(title.strip("# "), names(TEXT.split(title, 1)[1].split("\n\n")[1]), models)

# extras
project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]
compare("extras table of README.md",
        sorted(names(r[0])[0] for r in rows(README, "| Extra | Adds | Also needs |")),
        sorted(extra for extra in project["optional-dependencies"] if extra != "test"))
compare("entry points (README.md says there is no plugin)", [], list(project.get("entry-points", {})))

# fixed values of the HTML filter and of the download
html = (PACKAGE / "files" / "webpages.py").read_text(encoding="utf-8")
stop_words = ast.literal_eval(re.search(r"stop_words = stop_words or (\[.*\])", html)[1])
bad_words = ast.literal_eval(re.search(r"bad_words = bad_words or (\[.*\])", html)[1])
compare("HTML stop words of docs/files.md",
        names(FILES.split("These words do not count:", 1)[1].split("\n")[0]), stop_words)
compare("HTML dropped words", re.findall(r"contains `(\w+)`", FILES), bad_words)
compare("HTML minimum words per line", re.findall(r"A line with fewer than (\d+) words", FILES),
        [re.search(r"min_words: int = (\d+)", html)[1]])
compare("HTML minimum words per sentence", re.findall(r"sentences with more than (\d+) words", FILES),
        [re.search(r"len\(s\.split\(\)\) > (\d+)", html)[1]])
download = (PACKAGE / "files" / "_download.py").read_text(encoding="utf-8")
compare("download time limit", re.findall(r"at most (\d+) seconds", FILES),
        [re.search(r"TIMEOUT = (\d+)", download)[1]])

# the output of the first README example is the one that the test asserts
asserted = {}
for node in ast.walk(parse(ROOT / "tests" / "test_optional_extras.py")):
    if isinstance(node, ast.Compare):
        found = re.match(r"list\((Regex\w+)\(\)\.chunk\(", ast.unparse(node.left))
        if found:
            asserted[found[1]] = (ast.literal_eval(node.left.args[0].args[0]),
                                  ast.literal_eval(node.comparators[0]))
example = README.split("#### Example: split plain text", 1)[1]
inputs = [(cls, ast.literal_eval(f'"{data}"'))
          for cls, data in re.findall(r'print\(list\((\w+)\(\)\.chunk\("(.*)"\)\)\)', example)]
outputs = [ast.literal_eval(line) for line in example.split("```text\n", 1)[1].split("```", 1)[0].splitlines()]
compare("output of the first README example",
        [(cls, data, out) for (cls, data), out in zip(inputs, outputs)],
        [(cls, *asserted[cls]) for cls in ("RegexSentenceSplitter", "RegexParagraphSplitter")])

# every python block parses, and imports only names that exist
blocks = 0
for page in PAGES:
    for block in re.findall(r"^```python\n(.*?)^```", page.read_text(encoding="utf-8"), re.M | re.S):
        blocks += 1
        for node in ast.walk(ast.parse(block)):
            if isinstance(node, ast.ImportFrom) and node.module.startswith("ovos_document_chunkers"):
                for alias in node.names:
                    known = (alias.name in exported if node.module == "ovos_document_chunkers"
                             else node.module == f"ovos_document_chunkers.{modules.get(alias.name)}")
                    if not known:
                        errors.append(f"{page.name}: {node.module} has no {alias.name}")
print(f"compared python blocks: {blocks}")

for error in errors:
    print("DIFFERENCE:", error)
print(f"pages: {len(PAGES)}, differences: {len(errors)}")
sys.exit(1 if errors else 0)
