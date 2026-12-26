# E-Commerce Order API

[![Tests](https://github.com/Ykpern/ecommerce-order-api/actions/workflows/tests.yml/badge.svg)](https://github.com/Ykpern/ecommerce-order-api/actions/workflows/tests.yml)

A stock reservation is meaningful only if every line item can be satisfied. This demo keeps order confirmation, inventory and invalid-order handling visible in a small local model.

## How it works

The inventory store validates products and checks the requested quantity before committing an order. The independent reservation ledger accumulates quantities per SKU, updates stock only when every product has enough inventory and caches outcomes by order ID.

### All-or-nothing stock reservation

The reservation ledger checks accumulated line quantities before changing stock and reuses the outcome for a repeated order ID.

```mermaid
flowchart TD
    A["Products and stock ledger"] --> B["Next order"]
    B --> C{"Order ID already recorded?"}
    C -->|Yes| D["Reuse stored outcome"]
    C -->|No| E["Aggregate line quantities by product"]
    E --> F{"All product IDs and quantities valid?"}
    F -->|No| X["Reject invalid input"]
    F -->|Yes| G{"Enough stock for every product?"}
    G -->|No| H["Record rejection with no stock mutation"]
    G -->|Yes| I["Deduct all reserved quantities"]
    I --> J["Calculate order total"]
    J --> K["Store reservation outcome"]
    H --> K
    D --> L{"More orders?"}
    K --> L
    L -->|Yes| B
    L -->|No| M["Return stock, order outcomes and revenue"]
```

## Getting started

**Requirements:** Python 3.12 (CI version). The repository has no third-party package installation step.

```sh
git clone https://github.com/Ykpern/ecommerce-order-api.git
cd ecommerce-order-api
```

Run the complete example without starting a server:

```sh
python report_cli.py --input examples/scenario.json --output report.json
```

For the interactive workbench, start the local service:

```sh
python server.py --port 8000
```

Visit <http://127.0.0.1:8000>. The page loads a sample scenario, lets you edit its JSON, sends it to the local workflow and displays the returned report. Use the export feature to save a JSON result.

## Input and sample results

`products` has ID, integer minor-unit price and stock; `orders` has IDs and item quantities.

| Field | Shape in the fixture |
| --- | --- |
| `products` | array (2 items; object) |
| `orders` | array (3 items; object) |

The shipped input in `examples/scenario.json` is reproduced below.

```json
{
  "products": [
    {
      "id": "a",
      "price": 100,
      "stock": 3
    },
    {
      "id": "b",
      "price": 250,
      "stock": 2
    }
  ],
  "orders": [
    {
      "id": "one",
      "items": [
        {
          "id": "a",
          "quantity": 2
        },
        {
          "id": "b",
          "quantity": 1
        }
      ]
    },
    {
      "id": "two",
      "items": [
        {
          "id": "a",
          "quantity": 1
        },
        {
          "id": "b",
          "quantity": 2
        }
      ]
    },
    {
      "id": "three",
      "items": [
        {
          "id": "a",
          "quantity": 1
        }
      ]
    }
  ]
}
```

### What to look for in the report

The values below come from an actual local run of the shipped fixture. Arrays and long objects are summarized where necessary; the full command output contains every field. Timings, random IDs or platform-dependent measurements can vary.

| Result field | Meaning | Sample result |
| --- | --- | --- |
| `confirmed` | Core confirmed orders | `2` |
| `remaining_stock` | Core remaining products | `{"a": 0, "b": 1}` |
| `engineering_analysis.revenue` | Reservation-ledger revenue in supplied units | `550` |

The `engineering_analysis` section comes from `stock_reservations.py`. It uses the assumptions described in the implementation notes above.

### Experiment

Submit an order that exceeds one line item's available stock; verify that the ledger doesn't partially reserve it.

## Repository map

| File or directory | Responsibility |
| --- | --- |
| [`inventory_store.py`](inventory_store.py) | Validate and confirm orders. |
| [`order_replay.py`](order_replay.py) | Parse the current scenario and assemble the primary and independent reports. |
| [`stock_reservations.py`](stock_reservations.py) | Apply atomic reservation ledger. |
| [`examples/scenario.json`](examples/scenario.json) | Reproducible input used by the report and tests. |
| `report_cli.py` | Offline JSON entry point, validation and optional atomic report output. |
| `server.py` | Loopback HTTP API and static workbench assets. |
| `client.py` | Local HTTP client with JSON responses and structured errors. |
| `batch_runner.py` / `examples/batch.json` | Bounded concurrent execution and its runnable input. |
| `dashboard/` | HTML, CSS and JavaScript for the scenario editor and report view. |
| `test_*` | Standalone core tests plus scenario, analysis and integration verification. |
| `.github/workflows/tests.yml` | CI commands for the repository. |

## Local API and batch execution

The service listens on loopback; it is for development rather than public deployment. While the server is running, the Python client can execute the same scenario through HTTP:

```sh
python client.py --port 8000 --input examples/scenario.json --output report.json
```

| Method | Endpoint | Behavior |
| --- | --- | --- |
| `GET` | `/api/info` | Project title and request-size metadata. |
| `GET` | `/api/scenario` | Complete sample scenario. |
| `POST` | `/api/run` | Accept one JSON scenario and return its report. |
| `POST` | `/api/batch` | Accept `{ "items": [...], "workers": 2 }` and return ordered per-scenario results. |

Example of an equivalent request in PowerShell (with the server running):

```powershell
curl.exe -s -H "Content-Type: application/json" --data-binary "@examples/scenario.json" http://127.0.0.1:8000/api/run
```

Run several scenarios locally without HTTP:

```sh
python batch_runner.py examples/batch.json --workers 2
```

Each batch entry includes a unique ID and a scenario object. The batch runner accepts up to sixteen scenarios and four workers, preserves input order, isolates invalid entries and includes a SHA-256 fingerprint of each successful input. No report is written unless an output path is explicitly requested.

## Tests

The scenario and `stock_reservations.py` tests check sample-specific behavior, the merged report and preservation of the input. Server and client tests make real loopback HTTP requests; the batch tests cover bounded execution, order and failure isolation.

A regression check from [`test_stock_reservations.py`](test_stock_reservations.py) pins the following sample expectations (excerpt):

```python
self.assertEqual(report['stock'], {'a': 0, 'b': 1})
self.assertEqual(report['revenue'], 550)
```

Run the same standalone test scripts configured in GitHub Actions:

```sh
python test_inventory_store.py
python test_order_replay.py
python test_server.py
python test_stock_reservations.py
python test_client.py
python test_batch_runner.py
```

## Scope and trade-offs

No actual sales, payment processing, tax calculations or concurrent external users are implemented.
