"""Stand-in for vtf.core.assets: only load_asset_manifest(), the one name vtf.core.vocab imports.

vocab reads the asset manifest for its noun table (each category and its plural). asset_nouns.json
is that table, written by scripts/harbor_export.py from the repo's own vocab._manifest_nouns(), so
the vendored vocab sees exactly the nouns the repo's does. The real module needs numpy, trimesh,
yaml and pydantic.
"""

import json
from pathlib import Path
from types import SimpleNamespace


def load_asset_manifest(path=None):
    rows = json.loads(Path(__file__).with_name("asset_nouns.json").read_text())
    return SimpleNamespace(assets=[SimpleNamespace(category=c, plural=p) for c, p in rows])
