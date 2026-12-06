"""GET requests with retries; every answer received is saved to ``raw/``."""

import json
import time
from pathlib import Path

import requests

from gene_symbol_cde import __version__

USER_AGENT = f"gene-symbol-cde/{__version__}"
RETRY_STATUS = {429, 500, 502, 503, 504}


class SourceError(RuntimeError):
    """A source did not give a usable answer."""


class Client:
    def __init__(self, raw_dir, attempts=5, wait=2.0, pause=0.15, session=None):
        self.raw_dir = Path(raw_dir)
        self.attempts = attempts
        self.wait = wait
        self.pause = pause  # keeps below the sources' request rate limits
        self.session = session or requests.Session()
        self.urls = []

    def get(self, source, url, params=None):
        """Return the response, retrying server errors and timeouts."""
        headers = {"Accept": "application/json", "User-Agent": USER_AGENT}
        problem = ""
        for attempt in range(1, self.attempts + 1):
            try:
                response = self.session.get(url, params=params, headers=headers, timeout=120)
            except requests.RequestException as error:
                problem = type(error).__name__
            else:
                if response.status_code == 200:
                    self.urls.append(response.url)
                    time.sleep(self.pause)
                    return response
                problem = f"HTTP {response.status_code}"
                if response.status_code not in RETRY_STATUS:
                    break
            if attempt < self.attempts:
                time.sleep(self.wait * attempt)
        raise SourceError(f"{source}: {problem} from {url}")

    def save(self, source, name, data):
        folder = self.raw_dir / source
        folder.mkdir(parents=True, exist_ok=True)
        (folder / f"{name}.json").write_text(json.dumps(data, indent=2) + "\n")

    def get_json(self, source, name, url, params=None):
        """Return ``(data, headers)`` and save the data as received."""
        response = self.get(source, url, params)
        try:
            data = response.json()
        except ValueError:
            raise SourceError(f"{source}: answer from {url} is not JSON") from None
        self.save(source, name, data)
        return data, response.headers
