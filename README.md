# sphinx-hotdoc-syntax

Adds the [hotdoc syntax extensions](https://hotdoc.github.io/syntax-extensions.html)
to Sphinx + [MyST](https://myst-parser.readthedocs.io).

```python
extensions = ["sphinx_hotdoc_syntax"]  # loads myst_parser too
```

## Supported syntax

| Hotdoc feature | Behaviour here |
| -------------- | -------------- |
| `[label](symbol)` / `[](symbol)` | Resolved through all Sphinx domains (MyST's any-style lookup); an empty label shows the target's title. |
| `[label](page.md#slug)` | Resolved to the page; headings get hotdoc-style ids (lowercase, spaces to `-`, non-ASCII and forbidden characters removed). Sets `myst_heading_anchors = 6` and `myst_heading_slug_func` unless you configured them. |
| `{{ file.md }}`, `{{ file.md[start:end] }}` | Transclusion. `.md`/`.markdown` files are parsed as MyST, anything else becomes a code block. Ranges follow hotdoc: `[start:end]` selects the 1-based lines `start+1` to `end` (both numbers required, several ranges can be chained, out-of-bounds is a warning). Paths are relative to the including file; recursion is rejected. A paragraph holding only an include is rendered as block content, otherwise it is inline. |
| Piped tables | Already supported by MyST. |
| gtk-doc syntax | `\|[ code ]\|` blocks (optional `<!-- language="C" -->` first line), `func()`, `#Symbol` and `%CONST` cross-references through all Sphinx domains (unresolved ones warn and stay plain text), and `@param` as emphasis. `#`, `%` and `@` must follow whitespace. |

Not supported yet: `{{ file.c#symbol }}` (source symbol extraction).

## Use as a meson subproject

`subprojects/sphinx-hotdoc-syntax.wrap`:

```ini
[wrap-git]
url = https://example.org/sphinx-hotdoc-syntax.git
revision = main

[provide]
dependency_names = sphinx-hotdoc-syntax
```

```meson
hotdoc_syntax = dependency('sphinx-hotdoc-syntax')
env = environment()
env.prepend('PYTHONPATH', hotdoc_syntax.get_variable('pythonpath'))
# run sphinx-build with `env` (e.g. via custom_target / run_target)
```

Disable the bundled tests with `-Dsphinx-hotdoc-syntax:tests=false`.

## Tests

`pip install -e .[test] && pytest`

## Documentation site

`docs/` is a demo project exercising every feature. Build it with
`sphinx-build -W -b html docs docs/_build/html`. The `Docs` workflow
(`.github/workflows/docs.yml`) publishes it to GitHub Pages on pushes to `main`;
enable it under Settings → Pages → Source: *GitHub Actions*.
