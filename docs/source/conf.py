import os
import sys

sys.path.insert(0, os.path.abspath("../../src"))

project = "gene-symbol-cde"
copyright = "2026, National Library of Medicine"
author = "NIH-NLM"
release = "0.1.0"

extensions = [
    "sphinx.ext.autodoc",
    "sphinx.ext.napoleon",
    "sphinx.ext.viewcode",
    "myst_parser",
]
autodoc_mock_imports = ["requests", "typer"]
html_theme = "sphinx_rtd_theme"
