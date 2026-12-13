# Data files

Data that ships with the back end. Every demo dataset lives here, so a fresh workspace reaches the demo state from these files alone, with no copied database. Nothing is loaded on first start: the demo datasets are loaded when a person asks, from the admin demo datasets (`GET /api/v1/admin/demo-datasets`, `POST /api/v1/admin/demo-datasets/{name}/load`). The loader is `adapters/demo/canon_loader.py`.

Each dataset has an audience in the loader's registry. An empty workspace's Dashboard offers the datasets for users, and the demo dataset picker lists every one, with the datasets for developers marked:

| Dataset | Audience |
|---|---|
| `software-architecture` | users: offered on first run |
| `dr-spec` | developers: in the picker only |

| File | What it is |
|---|---|
| `canon/software_architecture/` | The `software-architecture` demo dataset: a curated slice of software-architecture concepts |
| `c4.bundle.json`, `dr_spec.bundle.json` | The `dr-spec` demo dataset: the Documentation Robotics spec taxonomy as Context Studio bundles, schema only. `c4` loads first because the `dr_spec` bundle's mapping reads it as C4 |
| `starter_advocates.json` | The five starter advocates. A demo dataset seats the Senior Ontologist on the panel of every taxonomy it loads, and the `dr-spec` dataset seats all five on `dr_spec` |
| `validation/` | Validation sources (arXiv papers, dictionary entries) |

Loading a dataset leaves alone any taxonomy or advocate the workspace already has, and seats panels only on the taxonomies it creates, so loading it again changes nothing.

## Refreshing the DR spec bundles

The `dr-spec` bundles are exports of a workspace that has the DR spec taxonomy. Refresh them now and then, and whenever the bundle format changes. From `local-server/`, with the venv active and `config.json` pointing at that workspace:

```bash
python scripts/export_bundle.py dr_spec --schema-only --output datafiles/dr_spec.bundle.json
python scripts/export_bundle.py c4 --schema-only --output datafiles/c4.bundle.json
```

`--schema-only` leaves out the taxonomy's individuals, which belong to the workspace's datasets, not the spec. Then run `pytest tests/integration/admin/test_demo_dataset_advocates.py`, which loads the bundles into an empty workspace, and update its counts if the spec grew.
