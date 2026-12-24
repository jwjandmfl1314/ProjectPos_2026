# PoS System 2026 — Point of Sale (Sale Processing + Returns)

Course project for **Software Engineering Practice** (NUIST × SETU), built with
an iterative, Agile (Scrum) process and an OO design derived from *Applying UML
and Patterns* (Larman).

## Features

| Use case | Description |
| --- | --- |
| **Process Sale** | Scan items, running total + line items, pricing strategies, cash/card payment, change due, receipt, stock decrement |
| **Handle Returns** | Look up the original receipt, validate returnable quantity, refund at the price paid, stock restore, refund voucher |
| Inventory | Stock levels after every sale / return |
| Sales log | Persisted sales with subtotal, discount, total, payment method |

## Architecture (layers)

```
app.py                      composition root + Flask routes (Presentation)
pos/
├── ui/                     Presentation: Jinja templates, stylesheet
├── application/            Controllers + Register facade
│   ├── process_sale_controller.py   ProcessSaleController
│   ├── handle_returns_controller.py HandleReturnsController
│   ├── payment_factory.py           PaymentFactory (Creator/Factory)
│   └── register.py                  Register (Facade, per-till session)
├── domain/                 Business objects, no framework code
│   ├── sale.py             Sale, SalesLineItem
│   ├── returns.py          SalesReturn, ReturnedLineItem
│   ├── product.py          ProductDescription, ItemId
│   ├── payment.py          Payment, CashPayment, CardPayment
│   ├── pricing.py          PricingStrategy (Standard / Member / Bundle)
│   ├── inventory.py        Inventory (domain service)
│   ├── money.py            Money value object
│   └── clock.py            Clock abstraction
├── persistence/            SQLite mappers/repositories
│   ├── db.py               schema + demo catalogue
│   ├── product_catalog.py  ProductCatalog
│   └── repositories.py     SaleRepository, ReturnRepository
└── technical_services/     External systems
    ├── payment_gateway.py  CardTerminalAdapter (Adapter over bank SDK)
    └── receipt.py          ReceiptFormatter
tests/                      pytest: domain + use-case tests
tools/capture_screens.py    reproduces the demo session and saves screenshots
```

## Run

```bash
pip install -r requirements.txt
python3 app.py                 # http://127.0.0.1:5000
python3 -m pytest -q           # 19 tests
```

The demo catalogue is created on first start (`data/pos.db`). Set
`POS_DB=/tmp/x.db` to use another database file, and `POS_CLOCK=2026-01-19T16:42:00`
to freeze the clock (used for the recorded demo).

## Team and branches

| Role | Held by | Branch |
| --- | --- | --- |
| Product Owner | Jiang Wenjie | `feature/sale-module` — sale aggregate, pricing, controllers |
| Scrum Master | Jiang Wenjie | `feature/return-module` — return path and its validation rules |
| Developer | Jiang Wenjie | `feature/persistence-ui` — schema, repositories, adapters, UI shell, tests |

This project was carried out by one developer, so all three Scrum roles were held by the same person.
Each module was developed on its own long-lived branch; branches are merged into `main` at the end of
every sprint and are kept (never deleted), as the assignment requires.
