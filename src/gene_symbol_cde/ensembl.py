"""Ensembl REST API: gene version, and a second view of the symbol to ENSG link."""

from gene_symbol_cde.http import SourceError

BASE = "https://rest.ensembl.org"
JSON_TYPE = {"content-type": "application/json"}


def gene(client, ensg):
    """The Ensembl record of a gene id."""
    data, _ = client.get_json("Ensembl", ensg, f"{BASE}/lookup/id/{ensg}", JSON_TYPE)
    if data.get("id") != ensg:
        raise SourceError(f"Ensembl: no record for {ensg}")
    return data


def versions(client):
    data, _ = client.get_json("Ensembl", "info_data", f"{BASE}/info/data", JSON_TYPE)
    rest, _ = client.get_json("Ensembl", "info_rest", f"{BASE}/info/rest", JSON_TYPE)
    return {
        "ensembl_release": ",".join(str(r) for r in data["releases"]),
        "ensembl_rest_version": rest["release"],
    }
