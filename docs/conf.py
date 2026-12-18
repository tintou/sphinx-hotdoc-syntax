import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

project = "sphinx-hotdoc-syntax"
extensions = ["sphinx_hotdoc_syntax"]
exclude_patterns = ["_build", "snippets"]
html_theme = "alabaster"
