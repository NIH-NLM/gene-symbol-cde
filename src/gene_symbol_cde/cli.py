"""Command line interface."""

from pathlib import Path
from typing import List, Optional

import typer

from gene_symbol_cde.http import SourceError
from gene_symbol_cde.pipeline import populate as run_populate

app = typer.Typer(help="Cross-reference gene symbols, with source versions.")


@app.callback()
def options():
    """Cross-reference gene symbols, with source versions."""


@app.command()
def populate(
    gene_files: List[Path] = typer.Argument(..., exists=True, dir_okay=False,
                                            help="Files with one gene symbol per line"),
    gencode_release: int = typer.Option(..., "--gencode-release", help="GENCODE human release"),
    gencode_file: Optional[Path] = typer.Option(
        None, "--gencode-file", exists=True, dir_okay=False,
        help="Local gencode.vN.metadata.HGNC[.gz]; downloaded from EBI when not given"),
    outdir: Path = typer.Option(Path("results"), "--outdir", help="Folder for the outputs"),
):
    """Write one table row for each gene symbol."""
    try:
        rows, missing, disagreements = run_populate(gene_files, gencode_release, outdir,
                                                    gencode_file)
    except (SourceError, ValueError) as error:
        typer.echo(f"Error: {error}", err=True)
        raise typer.Exit(2)
    typer.echo(f"{len(rows)} genes written to {outdir}/gene_table.csv")
    typer.echo(f"{len(missing)} not found, {len(disagreements)} disagreements: "
               f"see {outdir}/checks.txt")
    if missing:
        raise typer.Exit(1)


def main():
    app()


if __name__ == "__main__":
    main()
