"""Heading id generation, following hotdoc's rules."""

_FORBIDDEN = str.maketrans("", "", "/\\?#%&<>\"'`:;,.!()[]{}|^~=+*$@")


def hotdoc_slug(title: str) -> str:
    """Lowercase, whitespace to ``-``, non-ASCII and id-forbidden characters dropped."""
    slug = title.lower().encode("ascii", "ignore").decode("ascii")
    return "-".join(slug.translate(_FORBIDDEN).split())
