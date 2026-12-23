import os
import tempfile
from contextlib import contextmanager
from typing import Iterator

import requests

# seconds to connect, and to wait for the next bytes
TIMEOUT = 30


@contextmanager
def local_file(path: str) -> Iterator[str]:
    """Give the path of a file on disk: ``path`` itself, or a copy of the URL that exists only in the block."""
    if not path.startswith(("http://", "https://")):
        yield path
        return
    response = requests.get(path, timeout=TIMEOUT)
    response.raise_for_status()
    with tempfile.TemporaryDirectory() as folder:
        copy = os.path.join(folder, "document")
        with open(copy, "wb") as f:
            f.write(response.content)
        yield copy
