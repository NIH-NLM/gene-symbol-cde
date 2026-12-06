[![Tests](https://github.com/NIH-NLM/gene-symbol-cde/actions/workflows/tests.yml/badge.svg)](https://github.com/NIH-NLM/gene-symbol-cde/actions/workflows/tests.yml)
[![Build and Deploy Sphinx Documentation](https://github.com/NIH-NLM/gene-symbol-cde/actions/workflows/docs.yml/badge.svg)](https://github.com/NIH-NLM/gene-symbol-cde/actions/workflows/docs.yml)

# gene-symbol-cde

Given gene symbols, writes one row for each gene, cross-referencing GENCODE, Ensembl, NCBI Gene, HGNC and UniProt, with the version of each source.

## Install

```bash
conda env create -f gene-symbol-cde.yml
```

```bash
conda activate gene-symbol-cde
```

```bash
pip install -e ".[test]"
```

## Run

```bash
gene-symbol-cde populate data/interferon_28.txt data/nfkb_11.txt --gencode-release 50 --outdir results
```

A gene file has one symbol per line; `#` starts a comment. Add `--gencode-file PATH` to use a copy of `gencode.v50.metadata.HGNC` you already have. Without it the file is downloaded from EBI and checked against GENCODE's MD5.

## Where each column comes from

| Columns | Source |
|---|---|
| ENST, HGNC | GENCODE `metadata.HGNC` file |
| Gene Symbol, Gene name, NCBI:GeneID, Organism, Gene type, Synonyms, Alternative names, Proteins, Transcripts, UniProt ID | NCBI Datasets API |
| ENSG | HGNC REST API |
| ENSG version | Ensembl REST API |
| UniProt release, entry and sequence versions | UniProt REST API |

"Transcripts" is NCBI's count. "ENST" is GENCODE's list. The two often differ.

NCBI also matches synonyms (asking for SELP returns SELENOP). Only the record whose current symbol is exactly the one asked for is kept.

## Versions

GENCODE, Ensembl and UniProt have numbered releases. NCBI Gene has a database build and is updated continuously. HGNC has no release number, so the date of its data is recorded. NCBI gives no version for a single gene record; the database build and retrieval date identify its names and synonyms.

## Outputs

| File | Holds |
|---|---|
| `gene_table.csv`, `gene_table.tsv` | the table; several values in one cell are on separate lines |
| `gene_table.json` | the full record from each source |
| `provenance.json` | versions, dates, URLs, input file checksums |
| `checks.txt` | symbols not found, and disagreements between sources |
| `raw/` | the answers as received |

Disagreements are listed, never resolved by the program. The command exits with 1 when a symbol is not found in a source, and 2 when a source cannot be reached.

## Test

```bash
pytest -q
```

The tests use saved answers for CXCL10 and need no network.
