import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
DATASET = Path(os.getenv("DATASET_PATH", ROOT.parent / "data" / "MercaNova_dataset.xlsx"))


@pytest.fixture(scope="session")
def seeded_db(tmp_path_factory):
    """Base importada una sola vez; cada test trabaja sobre una copia."""
    from app.db import connect
    from scripts.import_dataset import import_dataset

    path = tmp_path_factory.mktemp("db") / "seed.db"
    conn = connect(str(path))
    import_dataset(str(DATASET), conn)
    conn.close()
    return path


@pytest.fixture
def conn(seeded_db, tmp_path):
    import shutil

    from app.db import connect

    copy = tmp_path / "test.db"
    shutil.copy(seeded_db, copy)
    c = connect(str(copy))
    yield c
    c.close()
