"""Hotdoc's gtk-doc syntax: ``|[ code ]|``, ``func()``, ``#Symbol``, ``%CONST``, ``@param``."""

from docutils import nodes
from markdown_it import MarkdownIt
from markdown_it.token import Token
from sphinx import addnodes

REF = "hotdoc_gtkdoc_ref"
_BLANKS = " \t\n"
# C constants that never resolve to a documented symbol
BUILTIN_CONSTANTS = {"NULL", "TRUE", "FALSE"}
_LANG_OPEN = '<!-- language="'
_LANG_CLOSE = '" -->'


def _is_c(char: str) -> bool:
    return char.isascii() and (char.isalnum() or char == "_")


def _symbol_char_ok(text: str, pos: int, dashes: bool) -> bool:
    if pos >= len(text):
        return False
    char = text[pos]
    if _is_c(char):
        return True
    if char in ":-.":
        if char == "-" and not dashes:
            return False
        return _symbol_char_ok(text, pos + 1, dashes or char == ":")
    return False


def _symbol_end(text: str, pos: int) -> int:
    dashes = False
    while _symbol_char_ok(text, pos, dashes):
        dashes = dashes or text[pos] == ":"
        pos += 1
    return pos


def _function_start(text: str, paren: int, floor: int) -> int:
    """Index where the identifier ending right before ``paren`` begins."""
    start = paren
    while start > floor:
        char = text[start - 1]
        dotted = (
            char == "."
            and start - 1 > floor
            and _is_c(text[start - 2])
            and start < len(text)
            and _is_c(text[start])
        )
        if not (_is_c(char) or dotted):
            break
        start -= 1
    return start


def _split_text(content: str, at_boundary: bool):
    """Yield plain strings and ``(kind, name)`` pairs found in ``content``."""
    last = 0
    i = 0
    size = len(content)
    while i < size:
        char = content[i]
        after_blank = content[i - 1] in _BLANKS if i else at_boundary
        if char in "#%@" and after_blank:
            if char == "@":
                end = i + 1
                while end < size and _is_c(content[end]):
                    end += 1
            elif i + 1 < size and _is_c(content[i + 1]):
                end = _symbol_end(content, i + 1)
            else:
                end = i + 1
            if end > i + 1:
                if i > last:
                    yield content[last:i]
                yield ("param" if char == "@" else "symbol", content[i + 1 : end])
                last = i = end
                continue
        elif char == "(" and content.startswith("()", i):
            start = _function_start(content, i, last)
            if start < i:
                if start > last:
                    yield content[last:start]
                yield ("function", content[start:i])
                last = i = i + 2
                continue
        i += 1
    if last < size:
        yield content[last:]


def _inline_rule(state) -> None:
    for block in state.tokens:
        if block.type != "inline" or not block.children:
            continue
        children = []
        in_link = 0
        for index, child in enumerate(block.children):
            if child.type == "link_open":
                in_link += 1
            elif child.type == "link_close":
                in_link -= 1
            if child.type != "text" or in_link:
                children.append(child)
                continue
            previous = block.children[index - 1] if index else None
            boundary = previous is None or previous.type in ("softbreak", "hardbreak")
            for part in _split_text(child.content, boundary):
                if isinstance(part, str):
                    text = Token("text", "", 0)
                    text.content = part
                    children.append(text)
                else:
                    ref = Token(REF, "", 0)
                    ref.meta = {"kind": part[0]}
                    ref.content = part[1]
                    ref.map = block.map
                    children.append(ref)
        block.children = children


def _code_block_rule(state, start: int, end: int, silent: bool) -> bool:
    if state.sCount[start] - state.blkIndent >= 4:
        return False
    first = state.src[state.bMarks[start] + state.tShift[start] : state.eMarks[start]]
    if not first.startswith("|["):
        return False
    if silent:
        return True

    rest = first[2:]
    language = ""
    if rest.strip().startswith(_LANG_OPEN) and rest.strip().endswith(_LANG_CLOSE):
        language = rest.strip()[len(_LANG_OPEN) : -len(_LANG_CLOSE)].lower()
        rest = ""
    lines = [rest] if rest.strip() else []

    line = start
    closed = rest.rstrip().endswith("]|")
    if closed:
        lines = [rest.rstrip()[:-2].strip()]
    while not closed:
        line += 1
        if line >= end:
            break
        text = state.src[state.bMarks[line] : state.eMarks[line]]
        if text.lstrip().startswith("]|"):
            closed = True
            break
        lines.append(text[min(len(text) - len(text.lstrip()), state.blkIndent) :])

    token = state.push("fence", "code", 0)
    token.info = language
    token.markup = "|["
    token.content = "".join(f"{text}\n" for text in lines)
    token.map = [start, line + 1]
    state.line = line + 1
    return True


def gtkdoc_plugin(md: MarkdownIt) -> None:
    md.block.ruler.before(
        "fence",
        "hotdoc_gtkdoc_code",
        _code_block_rule,
        {"alt": ["paragraph", "reference", "blockquote", "list"]},
    )
    md.core.ruler.push("hotdoc_gtkdoc_inline", _inline_rule)


class HotdocGtkDocMixin:
    """Renderer method, mixed into MyST's Sphinx renderer."""

    def render_hotdoc_gtkdoc_ref(self, token) -> None:
        kind = token.meta["kind"]
        name = token.content
        if kind == "param":
            node = nodes.emphasis(name, name)
        else:
            label = f"{name}()" if kind == "function" else name
            literal = nodes.literal(label, label, classes=["xref", "any"])
            if kind == "symbol" and name in BUILTIN_CONSTANTS:
                self.add_line_and_source_path(literal, token)
                self.current_node.append(literal)
                return
            node = addnodes.pending_xref(
                "",
                literal,
                refdomain=None,
                reftype="any",
                reftarget=name,
                refexplicit=True,
                refwarn=True,
                refdoc=self.sphinx_env.docname,
            )
        self.add_line_and_source_path(node, token)
        self.current_node.append(node)
