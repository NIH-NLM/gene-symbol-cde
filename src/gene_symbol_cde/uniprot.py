"""UniProtKB REST API."""

BASE = "https://rest.uniprot.org/uniprotkb"


def entry(client, accession):
    """Return ``(entry, release, release date)``; the release is in the response headers."""
    data, headers = client.get_json("UniProt", accession, f"{BASE}/{accession}.json")
    return data, headers.get("x-uniprot-release", ""), headers.get("x-uniprot-release-date", "")
