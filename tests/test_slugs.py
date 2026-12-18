"""Hotdoc-style slugs."""

from sphinx_hotdoc_syntax.slugs import hotdoc_slug


def test_slug():
    assert hotdoc_slug("My Sub/section é") == "my-subsection"
