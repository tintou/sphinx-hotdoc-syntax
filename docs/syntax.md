# Syntax demo

## Page links

Link to a [subsection of another page](other.md#second-section), or use an
empty label: [](other.md).

## Symbol links

```{py:function} demo_function(arg)
A documented symbol.
```

[Custom label](demo_function) and [](demo_function).

## Includes

A whole markdown file:

{{ snippets/note.md }}

Lines 1 to 2 only (`[0:2]`):

{{ snippets/note.md[0:2] }}

A source file becomes a code block:

{{ snippets/hello.c }}

Selected lines of a source file (`[2:4]`):

{{ snippets/hello.c[2:4] }}

## Tables

| Header 1 | Header 2 |
| -------- | -------- |
| Content  | Content  |

## gtk-doc syntax

Call demo_function() with
@arg, or refer to #demo_function.

|[<!-- language="C" -->
int answer = 42;
]|
