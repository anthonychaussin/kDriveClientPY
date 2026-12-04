# kdrive_client

SDK Python pour l'API Infomaniak kDrive.

```{toctree}
:maxdepth: 2

api/index
```

## Installation

```bash
pip install kDriveClientPY
pip install -e ".[docs]"   # build local docs
sphinx-build -b html docs docs/_build/html
```

## Quick start

```python
from kdrive_client import KDriveClient

with KDriveClient("token", "drive_id") as client:
    drive, root = client.bootstrap()
```

`AsyncKDriveClient` wraps the sync client with `asyncio.to_thread` (not native async HTTP).
