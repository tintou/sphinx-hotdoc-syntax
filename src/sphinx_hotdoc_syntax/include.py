"""Hotdoc's ``{{ file[start:end] }}`` transclusion syntax."""

from pathlib import Path

from docutils import nodes
from markdown_it import MarkdownIt
from markdown_it.rules_inline import StateInline

TOKEN = "hotdoc_include"
MARKDOWN_SUFFIXES = {".md", ".markdown"}
MAX_DEPTH = 10


def parse_spec(spec: str) -> dict:
    """Split ``path[start:end][start:end]...`` into path and line ranges.

    As in hotdoc, a range selects the 1-based lines ``start + 1`` to ``end``.
    """
    spec = spec.strip()
    ranges = []
    while spec.endswith("]") and "[" in spec:
        head, _, inner = spec[:-1].rpartition("[")
        start, _, end = inner.partition(":")
        if not (start.isdecimal() and end.isdecimal()):
            break
        ranges.insert(0, (int(start), int(end)))
        spec = head.rstrip()
    return {"path": spec, "ranges": ranges}


def _inline_rule(state: StateInline, silent: bool) -> bool:
    src = state.src
    pos = state.pos
    if not src.startswith("{{", pos):
        return False
    close = src.find("}}", pos + 2)
    if close == -1:
        return False
    spec = src[pos + 2 : close]
    if not spec.strip() or "\n" in spec:
        return False
    if not silent:
        token = state.push(TOKEN, "", 0)
        token.meta = parse_spec(spec)
        token.content = spec.strip()
    state.pos = close + 2
    return True


def _promote_rule(state) -> None:
    """Turn a paragraph made only of an include into a block-level include."""
    tokens = state.tokens
    for i in range(len(tokens) - 2, 0, -1):
        if (
            tokens[i - 1].type == "paragraph_open"
            and tokens[i].type == "inline"
            and tokens[i + 1].type == "paragraph_close"
        ):
            children = tokens[i].children or []
            if len(children) == 1 and children[0].type == TOKEN:
                block = children[0]
                block.block = True
                block.map = tokens[i].map
                tokens[i - 1 : i + 2] = [block]


def include_plugin(md: MarkdownIt) -> None:
    md.inline.ruler.before("escape", TOKEN, _inline_rule)
    md.core.ruler.push(TOKEN + "_promote", _promote_rule)


class HotdocIncludeMixin:
    """Renderer method, mixed into MyST's Sphinx renderer."""

    def render_hotdoc_include(self, token) -> None:
        meta = token.meta
        line = (token.map[0] if token.map else 0) + 1
        env = self.sphinx_env
        stack = self.md_env.setdefault("hotdoc_include_stack", [])
        # nested includes resolve relative to the including file
        base = stack[-1].parent if stack else Path(env.doc2path(env.docname)).parent
        target = (base / meta["path"]).resolve()

        if not target.is_file():
            self.create_warning(
                f"hotdoc include: file not found: {meta['path']}",
                "hotdoc",
                line=line,
                append_to=self.current_node,
            )
            return

        if target in stack or len(stack) >= MAX_DEPTH:
            self.create_warning(
                f"hotdoc include: recursive include of {meta['path']}",
                "hotdoc",
                line=line,
                append_to=self.current_node,
            )
            return

        env.note_dependency(str(target))
        text = target.read_text(encoding="utf-8")
        if meta["ranges"]:
            lines = text.splitlines(keepends=True)
            if any(end > len(lines) or start > end for start, end in meta["ranges"]):
                self.create_warning(
                    f"hotdoc include: line range out of bounds in {meta['path']}",
                    "hotdoc",
                    line=line,
                    append_to=self.current_node,
                )
                return
            text = "".join(
                "".join(lines[start:end]) for start, end in meta["ranges"]
            )

        if target.suffix.lower() in MARKDOWN_SUFFIXES:
            stack.append(target)
            try:
                block = getattr(token, "block", False)
                self.nested_render_text(
                    text,
                    0,
                    inline=not block,
                    temp_root_node=nodes.Element() if block else None,
                )
            finally:
                stack.pop()
            return

        text = text.rstrip("\n")
        literal = nodes.literal_block(text, text)
        literal["language"] = _language_for(target)
        literal["force"] = True
        self.add_line_and_source_path(literal, token)
        self.current_node.append(literal)


def _language_for(path: Path) -> str:
    try:
        from pygments.lexers import get_lexer_for_filename

        return get_lexer_for_filename(path.name).aliases[0]
    except Exception:
        return "none"
