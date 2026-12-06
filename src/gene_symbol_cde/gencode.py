"""GENCODE ``metadata.HGNC`` file: transcript id, gene symbol, HGNC id."""

import gzip
import hashlib
from pathlib import Path

from gene_symbol_cde.http import SourceError

BASE = "https://ftp.ebi.ac.uk/pub/databases/gencode/Gencode_human/release_{release}"


def file_name(release):
    return f"gencode.v{release}.metadata.HGNC"


def checksum(path, algorithm="sha256"):
    digest = hashlib.new(algorithm)
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def download(client, release, folder):
    """Download the release file and check it against GENCODE's MD5SUMS."""
    name = file_name(release) + ".gz"
    base = BASE.format(release=release)
    sums = client.get("GENCODE", f"{base}/MD5SUMS").text
    expected = {line.split()[1]: line.split()[0] for line in sums.splitlines() if line.strip()}
    target = Path(folder) / name
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(client.get("GENCODE", f"{base}/{name}").content)
    if checksum(target, "md5") != expected.get(name):
        raise SourceError(f"GENCODE: MD5 of {name} does not match MD5SUMS")
    return target


def check_name(path, release):
    """The release is only known from the file name, so the two must agree."""
    name = Path(path).name
    if name not in (file_name(release), file_name(release) + ".gz"):
        raise ValueError(f"{name} is not the GENCODE release {release} file {file_name(release)}")


def read(path, symbols):
    """Return ``{symbol: [(ENST, HGNC id), ...]}`` in file order."""
    found = {symbol: [] for symbol in symbols}
    opener = gzip.open if str(path).endswith(".gz") else open
    with opener(path, "rt") as handle:
        for line in handle:
            fields = line.rstrip("\n").split("\t")
            if len(fields) >= 3 and fields[1] in found:
                found[fields[1]].append((fields[0], fields[2]))
    return found
