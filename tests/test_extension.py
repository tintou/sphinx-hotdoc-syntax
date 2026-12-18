import textwrap
from pathlib import Path

import pytest
from sphinx.application import Sphinx


def build(tmp_path: Path, files: dict, extra_conf: str = ""):
    src = tmp_path / "src"
    src.mkdir()
    (src / "conf.py").write_text(
        'extensions = ["sphinx_hotdoc_syntax"]\n'
        'project = "t"\n'
        'exclude_patterns = ["parts"]\n' + extra_conf
    )
    for name, content in files.items():
        path = src / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(textwrap.dedent(content))
    warnings = (tmp_path / "warn.txt").open("w+")
    app = Sphinx(
        str(src), str(src), str(tmp_path / "out"), str(tmp_path / "doctrees"),
        "html", warning=warnings, freshenv=True,
    )
    app.build()
    warnings.seek(0)
    # Sphinx re-registers its own nodes when several apps run in one process
    lines = [
        line for line in warnings.read().splitlines()
        if "already registered" not in line
    ]
    return app, "\n".join(lines)


def html(tmp_path: Path, name: str) -> str:
    return (tmp_path / "out" / f"{name}.html").read_text()


def test_page_link_with_hotdoc_slug(tmp_path):
    _, warn = build(tmp_path, {
        "index.md": "# Index\n\nSee [this](other.md#my-subsection) and [](other.md).\n\n```{toctree}\nother.md\n```\n",
        "other.md": "# Other\n\n## My subsection\n\ntext\n",
    })
    out = html(tmp_path, "index")
    assert 'href="other.html#my-subsection"' in out
    assert "WARNING" not in warn


def test_symbol_link(tmp_path):
    _, warn = build(tmp_path, {
        "index.md": "# Index\n\n```{py:function} my_func()\n```\n\n[label](my_func) [](my_func)\n",
    })
    out = html(tmp_path, "index")
    assert out.count('href="#my_func"') >= 2
    assert "WARNING" not in warn


def test_include_markdown_and_range(tmp_path):
    _, warn = build(tmp_path, {
        "index.md": "# Index\n\n{{ parts/a.md }}\n\nInline {{ parts/a.md[0:1] }} end.\n",
        "parts/a.md": "first *line*\nsecond line\n",
    })
    out = html(tmp_path, "index")
    assert "<em>line</em>" in out
    assert "second line" in out
    assert "Inline" in out and "end." in out
    assert "WARNING" not in warn


def test_include_ranges_hotdoc_semantics(tmp_path):
    build(tmp_path, {
        "index.md": "# I\n\n{{ parts/a.md[1:2] }}\n\n{{ parts/a.md[0:1][2:3] }}\n\n{{ parts/a.md[0:9] }}\n",
        "parts/a.md": "one\ntwo\nthree\n",
    })
    out = html(tmp_path, "index")
    assert "<p>two</p>" in out
    assert "one" in out and "three" in out
    assert "one\ntwo" not in out


def test_include_non_markdown_is_code(tmp_path):
    _, warn = build(tmp_path, {
        "index.md": "# Index\n\n{{ parts/x.c }}\n",
        "parts/x.c": "int main(void) { return 0; }\n",
    })
    out = html(tmp_path, "index")
    assert "highlight-c" in out
    assert "WARNING" not in warn


def test_include_missing_and_recursive(tmp_path):
    _, warn = build(tmp_path, {
        "index.md": "# Index\n\n{{ nope.md }}\n\n{{ parts/r.md }}\n",
        "parts/r.md": "{{ r.md }}\n",
    })
    assert "file not found" in warn
    assert "recursive include" in warn


def test_piped_tables(tmp_path):
    build(tmp_path, {"index.md": "# I\n\n| A | B |\n| - | - |\n| 1 | 2 |\n"})
    assert "<table" in html(tmp_path, "index")


def test_gtkdoc_refs(tmp_path):
    _, warn = build(tmp_path, {
        "index.md": (
            "# I\n\n```{py:function} my_func()\n```\n\n"
            "Call my_func() with @arg, see #my_func and %MISSING_CONST. "
            "Mail me@example.com or C#. Returns %NULL, %TRUE or %FALSE.\n"
        ),
    })
    out = html(tmp_path, "index")
    assert out.count('class="reference internal" href="#my_func"') == 2
    assert "<em>arg</em>" in out
    assert "MISSING_CONST" in out
    assert warn.count("WARNING") == 1 and "MISSING_CONST" in warn
    assert out.count('<code class="xref any docutils literal notranslate"><span class="pre">NULL') == 1


def test_gtkdoc_code_block(tmp_path):
    build(tmp_path, {
        "index.md": (
            "# I\n\n|[<!-- language=\"C\" -->\nint x = 1;\n]|\n\n|[\nplain\n]|\n\n"
            "|[ one(); ]|\n"
        ),
    })
    out = html(tmp_path, "index")
    assert "highlight-c" in out
    assert ">plain<" in out and ">one<" in out
    assert "|[" not in out
