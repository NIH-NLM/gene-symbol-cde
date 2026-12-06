"""NCBI Gene, through the Datasets v2 REST API, and E-utilities for the database build."""

DATASETS = "https://api.ncbi.nlm.nih.gov/datasets/v2"
EINFO = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/einfo.fcgi"
TAXON = 9606
BATCH = 20


def genes(client, symbols):
    """Return ``{symbol: gene record}`` for records whose current symbol matches exactly.

    The API also matches synonyms (asking for SELP returns SELENOP too).
    """
    found = {}
    for start in range(0, len(symbols), BATCH):
        batch = symbols[start:start + BATCH]
        url = f"{DATASETS}/gene/symbol/{','.join(batch)}/taxon/{TAXON}"
        params, page = {"page_size": 100}, 1
        while True:
            data, _ = client.get_json("NCBI", f"genes_{start // BATCH + 1}_{page}", url, params)
            for report in data.get("reports", []):
                gene = report.get("gene", {})
                if gene.get("symbol") in batch:
                    found[gene["symbol"]] = gene
            if not data.get("next_page_token"):
                break
            params = {"page_size": 100, "page_token": data["next_page_token"]}
            page += 1
    return found


def versions(client):
    api, _ = client.get_json("NCBI", "datasets_version", f"{DATASETS}/version")
    info, _ = client.get_json("NCBI", "einfo_gene", EINFO, {"db": "gene", "retmode": "json"})
    database = info["einforesult"]["dbinfo"]
    database = database[0] if isinstance(database, list) else database
    return {
        "ncbi_gene_build": database["dbbuild"],
        "ncbi_gene_last_update": database["lastupdate"],
        "ncbi_datasets_api_version": api["version"],
    }


def annotation(gene):
    """The GRCh38 annotation entry of a gene record, or an empty dict."""
    for entry in gene.get("annotations", []):
        if entry.get("assembly_name", "").startswith("GRCh38"):
            return entry
    return {}
