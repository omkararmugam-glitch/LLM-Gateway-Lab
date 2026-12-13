import sys
from pathlib import Path

import nbformat as nb
from nbclient import NotebookClient


def create(name, description, *cells):
    start = """from pathlib import Path
import os
if Path.cwd().name == 'notebooks':
    os.chdir('..')
import pandas as pd
import seaborn as sns
import matplotlib.pyplot as plt
from app.config import out
from evaluation.generate_dataset import load
sns.set_theme(style='whitegrid')"""
    book = nb.v4.new_notebook(
        metadata={
            "kernelspec": {
                "name": "llm-gateway",
                "display_name": "LLM Gateway Lab",
                "language": "python",
            }
        }
    )
    book.cells = [
        nb.v4.new_markdown_cell(
            "# " + name[3:].replace("_", " ").title() + "\n\nSimulated lab · " + description
        )
    ] + [nb.v4.new_code_cell(x) for x in (start, *cells)]
    nb.write(book, Path("notebooks") / (name + ".ipynb"))


if __name__ == "__main__":
    for path in sorted(Path("notebooks").glob("*.ipynb")):
        if len(sys.argv) > 1 and path.name[:2] not in sys.argv:
            continue
        print(path.name, flush=True)
        NotebookClient(nb.read(path, 4), kernel_name="llm-gateway", timeout=180).execute()
