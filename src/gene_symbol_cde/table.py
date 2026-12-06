"""Join the sources into one row per gene, check that they agree, and write the files."""

import csv
import json
from pathlib import Path

from gene_symbol_cde import ncbi

COLUMNS = [
    "Gene Symbol", "Gene name", "NCBI:GeneID", "Organism", "Gene type", "Synonyms",
    "Alternative names", "Proteins", "Transcripts", "ENST", "HGNC", "ENSG", "UniProt ID",
]
VERSION_COLUMNS = [
    "GENCODE version", "Ensembl release", "ENSG version", "NCBI Gene build",
    "NCBI annotation release", "HGNC data date", "HGNC record modified", "UniProt release",
    "UniProt entry version", "UniProt sequence version", "Retrieval date", "Program version",
]


def lines(values):
    """Several values in one cell, one per line."""
    return "\n".join(str(v) for v in values if v not in (None, ""))


def row(symbol, transcripts, ncbi_gene, hgnc_record, ensembl_record, uniprot_entries, versions):
    """One table row. A source with no record leaves its cells empty."""
    gene = ncbi_gene or {}
    record = hgnc_record or {}
    ensembl = ensembl_record or {}
    audits = [u["entry"].get("entryAudit", {}) for u in uniprot_entries]
    organism = gene.get("taxname", "")
    if gene.get("common_name"):
        organism += f" ({gene['common_name']})"
    hgnc_ids = sorted({h for _, h in transcripts}) or [record.get("hgnc_id", "")]
    return {
        "Gene Symbol": symbol,
        "Gene name": gene.get("description", ""),
        "NCBI:GeneID": gene.get("gene_id", ""),
        "Organism": organism,
        "Gene type": gene.get("type", "").lower().replace("_", "-"),
        "Synonyms": lines(gene.get("synonyms", [])),
        "Alternative names": lines(gene.get("alternate_names", [])),
        "Proteins": gene.get("protein_count", ""),
        "Transcripts": gene.get("transcript_count", ""),
        "ENST": lines(enst for enst, _ in transcripts),
        "HGNC": lines(h.removeprefix("HGNC:") for h in hgnc_ids),
        "ENSG": record.get("ensembl_gene_id", ""),
        "UniProt ID": lines(u["accession"] for u in uniprot_entries),
        "GENCODE version": versions["gencode_release"],
        "Ensembl release": versions["ensembl_release"],
        "ENSG version": ensembl.get("version", ""),
        "NCBI Gene build": versions["ncbi_gene_build"],
        "NCBI annotation release": ncbi.annotation(gene).get("annotation_name", ""),
        "HGNC data date": versions["hgnc_last_modified"],
        "HGNC record modified": record.get("date_modified", ""),
        "UniProt release": lines(sorted({u["release"] for u in uniprot_entries})),
        "UniProt entry version": lines(a.get("entryVersion") for a in audits),
        "UniProt sequence version": lines(a.get("sequenceVersion") for a in audits),
        "Retrieval date": versions["retrieval_date"],
        "Program version": versions["program_version"],
    }


def checks(symbol, transcripts, ncbi_gene, hgnc_record, ensembl_record):
    """Return ``(missing, disagreements)`` for one gene. Nothing is chosen for the reader."""
    missing = []
    if not transcripts:
        missing.append(f"{symbol}: not found in GENCODE")
    if not ncbi_gene:
        missing.append(f"{symbol}: not found in NCBI Gene")
    if not hgnc_record:
        missing.append(f"{symbol}: not found in HGNC")
    elif not hgnc_record.get("ensembl_gene_id"):
        missing.append(f"{symbol}: HGNC gives no ENSG")

    found = []
    if hgnc_record:
        hgnc_id = hgnc_record.get("hgnc_id")
        from_gencode = sorted({h for _, h in transcripts})
        if from_gencode and from_gencode != [hgnc_id]:
            found.append(f"{symbol}: HGNC ID: GENCODE {from_gencode}, HGNC {hgnc_id}")
    if hgnc_record and ncbi_gene:
        authority = ncbi_gene.get("nomenclature_authority", {}).get("identifier")
        if authority != hgnc_record.get("hgnc_id"):
            found.append(f"{symbol}: HGNC ID: NCBI {authority}, HGNC {hgnc_record.get('hgnc_id')}")
        if str(ncbi_gene.get("gene_id")) != str(hgnc_record.get("entrez_id")):
            found.append(f"{symbol}: NCBI GeneID: NCBI {ncbi_gene.get('gene_id')}, "
                         f"HGNC {hgnc_record.get('entrez_id')}")
        ensg = ncbi_gene.get("ensembl_gene_ids", [])
        if ensg != [hgnc_record.get("ensembl_gene_id")]:
            found.append(f"{symbol}: ENSG: NCBI {ensg}, HGNC {hgnc_record.get('ensembl_gene_id')}")
        ncbi_acc = sorted(ncbi_gene.get("swiss_prot_accessions", []))
        hgnc_acc = sorted(hgnc_record.get("uniprot_ids", []))
        if ncbi_acc != hgnc_acc:
            found.append(f"{symbol}: UniProt ID: NCBI {ncbi_acc}, HGNC {hgnc_acc}")
    if ensembl_record and ensembl_record.get("display_name") != symbol:
        found.append(f"{symbol}: Ensembl names {ensembl_record.get('id')} "
                     f"{ensembl_record.get('display_name')}")
    return missing, found


def write(outdir, rows, records, provenance, missing, disagreements):
    outdir = Path(outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    for name, delimiter in (("gene_table.csv", ","), ("gene_table.tsv", "\t")):
        with open(outdir / name, "w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, COLUMNS + VERSION_COLUMNS, delimiter=delimiter)
            writer.writeheader()
            writer.writerows(rows)
    for name, data in (("gene_table.json", {"provenance": provenance, "genes": records}),
                       ("provenance.json", provenance)):
        (outdir / name).write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    report = [f"Not found: {len(missing)}", *missing, "",
              f"Disagreements between sources: {len(disagreements)}", *disagreements]
    (outdir / "checks.txt").write_text("\n".join(report) + "\n", encoding="utf-8")
