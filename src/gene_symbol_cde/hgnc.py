"""HGNC REST API (genenames.org)."""

BASE = "https://rest.genenames.org"


def gene(client, symbol):
    """The HGNC record whose approved symbol is ``symbol``, or None."""
    data, _ = client.get_json("HGNC", symbol, f"{BASE}/fetch/symbol/{symbol}")
    for record in data["response"]["docs"]:
        if record.get("symbol") == symbol:
            return record
    return None


def versions(client):
    """HGNC has no release number; ``lastModified`` dates its data."""
    data, _ = client.get_json("HGNC", "info", f"{BASE}/info")
    return {"hgnc_last_modified": data["lastModified"]}
