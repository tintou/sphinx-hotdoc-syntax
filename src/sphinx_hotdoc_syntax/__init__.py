"""Sphinx extension adding hotdoc's markdown syntax extensions to MyST."""

from sphinx.application import Sphinx

from .gtkdoc import HotdocGtkDocMixin, gtkdoc_plugin
from .include import HotdocIncludeMixin, include_plugin

__version__ = "0.1.0"


def _install_parser_hook() -> None:
    """Make MyST's Sphinx parser use our renderer and markdown-it plugin."""
    from myst_parser.mdit_to_docutils.sphinx_ import SphinxRenderer
    from myst_parser.parsers import sphinx_ as myst_sphinx

    original = myst_sphinx.create_md_parser
    if getattr(original, "_hotdoc", False):
        return

    class HotdocRenderer(HotdocIncludeMixin, HotdocGtkDocMixin, SphinxRenderer):
        pass

    def create_md_parser(config, renderer):
        if renderer is SphinxRenderer:
            renderer = HotdocRenderer
        md = original(config, renderer)
        if not (config.commonmark_only or config.gfm_only):
            md.use(include_plugin)
            md.use(gtkdoc_plugin)
        return md

    create_md_parser._hotdoc = True  # type: ignore[attr-defined]
    myst_sphinx.create_md_parser = create_md_parser


def _config_inited(app: Sphinx, config) -> None:
    # Hotdoc-style ids for all headings, so `page.md#my-subsection` resolves.
    if not config.myst_heading_anchors:
        config.myst_heading_anchors = 6
    if config.myst_heading_slug_func is None:
        config.myst_heading_slug_func = "sphinx_hotdoc_syntax.slugs.hotdoc_slug"


def setup(app: Sphinx) -> dict:
    app.setup_extension("myst_parser")
    _install_parser_hook()
    app.connect("config-inited", _config_inited)
    return {"version": __version__, "parallel_read_safe": True}
