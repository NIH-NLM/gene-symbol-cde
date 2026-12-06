"""CXCL10 end to end, against the row in the table this program was written to fill."""

import csv
import json

import pytest

from gene_symbol_cde import gencode, table
from gene_symbol_cde.http import Client, SourceError
from gene_symbol_cde.pipeline import populate, read_symbols

from conftest import Response

EXPECTED = {
    "Gene Symbol": "CXCL10",
    "Gene name": "C-X-C motif chemokine ligand 10",
    "NCBI:GeneID": "3627",
    "Organism": "Homo sapiens (human)",
    "Gene type": "protein-coding",
    "Synonyms": "C7\nIFI10\nINP10\nIP-10\ncrg-2\nmob-1\nSCYB10\ngIP-10",
    "Alternative names": "\n".join([
        "10 kDa interferon gamma-induced protein",
        "C-X-C motif chemokine 10",
        "gamma IP10",
        "interferon-inducible cytokine IP-10",
        "protein 10 from interferon (gamma)-induced cell line",
        "small inducible cytokine subfamily B (Cys-X-Cys), member 10",
        "small-inducible cytokine B10",
    ]),
    "Proteins": "1",
    "Transcripts": "2",
    "ENST": "ENST00000306602.3\nENST00001135003.1",
    "HGNC": "10637",
    "ENSG": "ENSG00000169245",
    "UniProt ID": "P02778",
}


def run(tmp_path, client, gencode_file, *symbols):
    genes = tmp_path / "genes.txt"
    genes.write_text("# comment\n" + "\n".join(symbols) + "\n")
    return populate([genes], 50, tmp_path / "out", gencode_file, client)


def test_cxcl10_row(tmp_path, client, gencode_file):
    _, missing, disagreements = run(tmp_path, client, gencode_file, "CXCL10")
    assert (missing, disagreements) == ([], [])
    with open(tmp_path / "out" / "gene_table.csv", newline="") as handle:
        reader = csv.DictReader(handle)
        assert reader.fieldnames == table.COLUMNS + table.VERSION_COLUMNS
        (row,) = list(reader)
    assert {key: row[key] for key in EXPECTED} == EXPECTED
    assert row["GENCODE version"] == "50"
    assert row["UniProt release"] == "2026_04"
    assert all(row[key] for key in table.VERSION_COLUMNS)


def test_json_keeps_source_records_and_provenance(tmp_path, client, gencode_file):
    run(tmp_path, client, gencode_file, "CXCL10")
    data = json.loads((tmp_path / "out" / "gene_table.json").read_text())
    assert data["genes"][0]["hgnc"]["mane_select"]
    assert data["provenance"]["gencode_file"]["sha256"]
    assert (tmp_path / "raw" / "HGNC" / "CXCL10.json").exists()


def test_unknown_symbol_is_reported_not_guessed(tmp_path, client, gencode_file):
    rows, missing, _ = run(tmp_path, client, gencode_file, "NOTAGENE")
    assert rows[0]["Gene Symbol"] == "NOTAGENE"
    assert rows[0]["NCBI:GeneID"] == "" and rows[0]["ENSG"] == ""
    assert "NOTAGENE: not found in NCBI Gene" in missing


def test_disagreement_is_reported():
    hgnc = {"hgnc_id": "HGNC:1", "entrez_id": "2", "ensembl_gene_id": "ENSG1",
            "uniprot_ids": ["A"]}
    ncbi = {"gene_id": "2", "nomenclature_authority": {"identifier": "HGNC:1"},
            "ensembl_gene_ids": ["ENSG2"], "swiss_prot_accessions": ["A"]}
    _, found = table.checks("X", [("ENST1.1", "HGNC:1")], ncbi, hgnc, None)
    assert found == ["X: ENSG: NCBI ['ENSG2'], HGNC ENSG1"]


def test_release_must_match_file_name(gencode_file):
    with pytest.raises(ValueError):
        gencode.check_name(gencode_file, 49)


def test_read_symbols_drops_repeats_and_comments(tmp_path):
    path = tmp_path / "g.txt"
    path.write_text("MX1\n# note\n\nOAS1\nMX1\n")
    assert read_symbols([path]) == ["MX1", "OAS1"]


def test_source_that_stays_down_is_named(tmp_path):
    class Down:
        calls = 0

        def get(self, url, **kwargs):
            Down.calls += 1
            return Response(url, 500)

    client = Client(tmp_path, attempts=3, wait=0, pause=0, session=Down())
    with pytest.raises(SourceError, match="Ensembl: HTTP 500"):
        client.get("Ensembl", "https://rest.ensembl.org/info/data")
    assert Down.calls == 3
