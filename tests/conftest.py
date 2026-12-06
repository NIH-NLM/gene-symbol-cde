"""A stand-in for the network that serves the saved CXCL10 answers."""

import json
from pathlib import Path

import pytest

from gene_symbol_cde.http import Client

FIXTURES = Path(__file__).parent / "fixtures"

ROUTES = [
    ("datasets/v2/version", "ncbi_version.json"),
    ("datasets/v2/gene/symbol", "ncbi_genes.json"),
    ("einfo.fcgi", "ncbi_einfo.json"),
    ("genenames.org/fetch", "hgnc_gene.json"),
    ("genenames.org/info", "hgnc_info.json"),
    ("ensembl.org/lookup", "ensembl_gene.json"),
    ("ensembl.org/info/data", "ensembl_data.json"),
    ("ensembl.org/info/rest", "ensembl_rest.json"),
    ("uniprot.org", "uniprot_entry.json"),
]


class Response:
    def __init__(self, url, status, data=None):
        self.url, self.status_code, self.data = url, status, data
        self.headers = {"x-uniprot-release": "2026_04",
                        "x-uniprot-release-date": "04-November-2026"}

    def json(self):
        return self.data


class Session:
    def get(self, url, **kwargs):
        for part, name in ROUTES:
            if part in url:
                return Response(url, 200, json.loads((FIXTURES / name).read_text()))
        return Response(url, 404)


@pytest.fixture
def client(tmp_path):
    return Client(tmp_path / "raw", wait=0, pause=0, session=Session())


@pytest.fixture
def gencode_file():
    return FIXTURES / "gencode.v50.metadata.HGNC"
