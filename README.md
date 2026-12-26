# E-Commerce Order API

A stock reservation is meaningful only if every line item can be satisfied. This demo keeps order confirmation, inventory and invalid-order handling visible in a small local model.

[![Tests](https://github.com/Ykpern/ecommerce-order-api/actions/workflows/tests.yml/badge.svg)](https://github.com/Ykpern/ecommerce-order-api/actions/workflows/tests.yml)

## Start with a reproducible request

**Runtime:** Python 3.12; no external Python packages required.

```sh
git clone https://github.com/Ykpern/ecommerce-order-api.git
cd ecommerce-order-api
python report_cli.py --input examples/scenario.json --output report.json
```

The report prints UTF-8 JSON; `--output` also saves it.

## All-or-nothing reservation

The inventory store validates products and checks the requested quantity before committing an order. The independent reservation ledger accumulates quantities per SKU, updates stock only when every product has enough inventory and caches outcomes by order ID.

Accumulate repeated line quantities before comparing available inventory. Committing only after every SKU is available avoids partial deductions; caching an order ID models retry handling without double-reserving.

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

## Stock changes only after a valid reservation

The fixture starts with two SKUs and several orders. Two orders are confirmed and remaining stock is zero for `a` and one for `b`. The independent ledger records revenue of 550 in the configured price units.

`products` has ID, integer minor-unit price and stock; `orders` has IDs and item quantities.

Fixture: [`examples/scenario.json`](examples/scenario.json). Fields — `products`: array (2 items; object); `orders`: array (3 items; object).

- Core confirmed orders: `2` (`confirmed`)
- Core remaining products: `{"a": 0, "b": 1}` (`remaining_stock`)
- Reservation-ledger revenue in supplied units: `550` (`engineering_analysis.revenue`)

## Local service and batch requests

[`server.py`](server.py) and [`dashboard/`](dashboard/) provide the local editor:

```sh
python server.py --port 8000
```

Open <http://127.0.0.1:8000>; edit, run and export JSON.

In another terminal, run the [client](client.py) or [batch runner](batch_runner.py):

```sh
python client.py --port 8000 --input examples/scenario.json --output report.json
python batch_runner.py examples/batch.json --workers 2
```

- Read: `GET /api/info`, `GET /api/scenario`
- Execute: `POST /api/run`, `POST /api/batch` (body: `{"items": [...], "workers": 2}`). POST request bodies are limited to 256 KiB, with a five-second socket read timeout.
- Batch: ID + scenario per entry; 16 items, 4 workers maximum. Ordered results, isolated failures, successful-input SHA-256 fingerprints.

Raw HTTP request in PowerShell:

```powershell
curl.exe -s -H "Content-Type: application/json" --data-binary "@examples/scenario.json" http://127.0.0.1:8000/api/run
```

These interfaces bind to loopback for local experimentation.

## Regression and integration checks

[`test_stock_reservations.py`](test_stock_reservations.py) checks the sample invariants, including:

```python
self.assertEqual(report['stock'], {'a': 0, 'b': 1})
self.assertEqual(report['revenue'], 550)
```

Commands in [GitHub Actions](.github/workflows/tests.yml):

```sh
python test_inventory_store.py
python test_order_replay.py
python test_server.py
python test_stock_reservations.py
python test_client.py
python test_batch_runner.py
```

## Implementation entry points

- [`inventory_store.py`](inventory_store.py) — Validate and confirm orders. Code: `Store`.
- [`order_replay.py`](order_replay.py) — Remaining stock and order report (scenario orchestration). Code: `base_run`, `run`.
- [`stock_reservations.py`](stock_reservations.py) — Apply atomic reservation ledger. Code: `StockLedger`, `analyze`.

## Exercise another request sequence

Submit an order that exceeds one line item's available stock; verify that the ledger doesn't partially reserve it.

## Deployment boundaries

No actual sales, payment processing, tax calculations or concurrent external users are implemented.
