"""Query every source for a list of gene symbols and write the table."""

import datetime
from pathlib import Path

from gene_symbol_cde import __version__, ensembl, gencode, hgnc, ncbi, table, uniprot
from gene_symbol_cde.http import Client


def read_symbols(paths):
    """One symbol per line; ``#`` starts a comment. Order kept, repeats dropped."""
    symbols = []
    for path in paths:
        for line in Path(path).read_text(encoding="utf-8").splitlines():
            symbol = line.split("#")[0].strip()
            if symbol and symbol not in symbols:
                symbols.append(symbol)
    return symbols


def populate(gene_files, release, outdir, gencode_file=None, client=None):
    """Run the whole query. Returns ``(rows, missing, disagreements)``."""
    outdir = Path(outdir)
    symbols = read_symbols(gene_files)
    if not symbols:
        raise ValueError("no gene symbols in the input files")
    client = client or Client(outdir / "raw")

    if gencode_file:
        gencode.check_name(gencode_file, release)
        source = "local file"
    else:
        gencode_file = gencode.download(client, release, outdir / "raw" / "GENCODE")
        source = gencode.BASE.format(release=release)
    transcripts = gencode.read(gencode_file, symbols)

    versions = {
        "program_version": __version__,
        "retrieval_date": datetime.datetime.now(datetime.timezone.utc).date().isoformat(),
        "gencode_release": str(release),
        **ensembl.versions(client),
        **ncbi.versions(client),
        **hgnc.versions(client),
    }
    ncbi_genes = ncbi.genes(client, symbols)

    rows, records, missing, disagreements, uniprot_releases = [], [], [], [], {}
    for symbol in symbols:
        ncbi_gene = ncbi_genes.get(symbol)
        record = hgnc.gene(client, symbol)
        ensg = (record or {}).get("ensembl_gene_id")
        ensembl_record = ensembl.gene(client, ensg) if ensg else None
        accessions = ((ncbi_gene or {}).get("swiss_prot_accessions")
                      or (record or {}).get("uniprot_ids", []))
        entries = []
        for accession in accessions:
            entry, uniprot_release, date = uniprot.entry(client, accession)
            uniprot_releases[uniprot_release] = date
            entries.append({"accession": accession, "release": uniprot_release, "entry": entry})

        rows.append(table.row(symbol, transcripts[symbol], ncbi_gene, record,
                              ensembl_record, entries, versions))
        gone, differ = table.checks(symbol, transcripts[symbol], ncbi_gene, record, ensembl_record)
        missing += gone
        disagreements += differ
        records.append({
            "symbol": symbol,
            "gencode": [{"enst": e, "hgnc_id": h} for e, h in transcripts[symbol]],
            "ncbi_gene": ncbi_gene,
            "hgnc": record,
            "ensembl": ensembl_record,
            "uniprot": entries,
        })

    annotations = {}
    for gene in ncbi_genes.values():
        entry = ncbi.annotation(gene)
        if entry:
            annotations[entry["annotation_name"]] = {
                "assembly": entry.get("assembly_name"),
                "date": entry.get("annotation_release_date"),
            }
    provenance = {
        **versions,
        "ncbi_annotation_releases": annotations,
        "uniprot_releases": uniprot_releases,
        "gencode_source": source,
        "gencode_file": {"name": Path(gencode_file).name,
                         "sha256": gencode.checksum(gencode_file)},
        "gene_files": [{"name": Path(p).name, "sha256": gencode.checksum(p)} for p in gene_files],
        "urls": client.urls,
    }
    table.write(outdir, rows, records, provenance, missing, disagreements)
    return rows, missing, disagreements
