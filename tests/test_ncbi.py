from gene_symbol_cde import ncbi


class Client:
    def get_json(self, source, name, url, params=None):
        return {"reports": [{"gene": {"symbol": "SELENOP"}}, {"gene": {"symbol": "SELP"}}]}, {}


def test_synonym_match_is_dropped():
    assert list(ncbi.genes(Client(), ["SELP"])) == ["SELP"]
