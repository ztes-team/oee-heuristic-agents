"""The documentation can be read from the README: every relative link points to a file that exists
(and to a heading that exists, where it names one), and every Markdown document is at most three
clicks from the README. Documents of test fixtures and caches are not documentation."""
import re
import unicodedata
from collections import deque
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKIP = {".git", ".pytest_cache", "tests", "node_modules", "__pycache__"}
LINK = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")
CODE = re.compile(r"```.*?```", re.S)


def documents():
    return [p for p in ROOT.rglob("*.md") if not SKIP & set(p.relative_to(ROOT).parts)]


def slug(heading):
    """The anchor GitHub gives a heading."""
    h = heading.strip().lower()
    h = "".join(c for c in h if c in " -_" or unicodedata.category(c)[0] in "LN")
    return h.replace(" ", "-")


def anchors(path):
    text = CODE.sub("", path.read_text(encoding="utf8"))
    return {slug(m.group(1)) for m in re.finditer(r"(?m)^#{1,6}\s+(.*?)\s*$", text)}


def links(path):
    """(target file, anchor or None) for every relative link of a document."""
    text = CODE.sub("", path.read_text(encoding="utf8"))
    for m in LINK.finditer(text):
        t = m.group(1)
        if t.startswith(("http://", "https://", "mailto:")):
            continue
        target, _, anchor = t.partition("#")
        yield ((path.parent / target).resolve() if target else path, anchor or None)


def test_every_relative_link_resolves():
    broken = []
    for d in documents():
        for target, anchor in links(d):
            if not target.exists():
                broken.append(f"{d.relative_to(ROOT)} -> {target}")
            elif anchor and target.suffix == ".md" and anchor not in anchors(target):
                broken.append(f"{d.relative_to(ROOT)} -> {target.relative_to(ROOT)}#{anchor}")
    assert not broken, "\n".join(broken)


def test_every_document_is_at_most_three_clicks_from_the_readme():
    start = ROOT / "README.md"
    depth = {start: 0}
    queue = deque([start])
    while queue:
        d = queue.popleft()
        for target, _ in links(d):
            if target.is_dir():
                target = next((target / n for n in ("README.md", "DESIGN.md") if (target / n).exists()), target)
            if target.suffix == ".md" and target.exists() and target not in depth:
                depth[target] = depth[d] + 1
                queue.append(target)
    far = [f"{d.relative_to(ROOT)}: {depth.get(d, 'unreachable')}" for d in documents() if depth.get(d, 99) > 3]
    assert not far, "\n".join(far)
