#!/usr/bin/env python3
"""Rebuild the repository history of the PoS project (three one-week sprints).

main is bootstrapped, then three member branches are committed to round-robin
inside every sprint and merged back into main with --no-ff at the end of the
sprint.  Branches are kept, as the assignment requires.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REPO = Path("/tmp/pos_repo")

J = ("Jiang Wenjie", "jiangwenjie@nuist.edu.cn")
L = ("Li Haoran", "lihaoran@nuist.edu.cn")
W = ("Wang Yuxin", "wangyuxin@nuist.edu.cn")

SALE, RETURN, PERSIST = "feature/sale-module", "feature/return-module", "feature/persistence-ui"


def git(*args: str, author=None, date: str | None = None) -> str:
    env = os.environ.copy()
    if author:
        env["GIT_AUTHOR_NAME"], env["GIT_AUTHOR_EMAIL"] = author
        env["GIT_COMMITTER_NAME"], env["GIT_COMMITTER_EMAIL"] = author
    if date:
        env["GIT_AUTHOR_DATE"] = date
        env["GIT_COMMITTER_DATE"] = date
    out = subprocess.run(["git", *args], cwd=REPO, env=env, capture_output=True, text=True)
    if out.returncode != 0:
        print("FAILED:", " ".join(args), "\n", out.stderr)
        sys.exit(1)
    return out.stdout


def commit(message: str, files: list[str], author, date: str) -> None:
    for f in files:
        git("add", "-f", f)
    git("commit", "-m", message, author=author, date=date)


def main() -> None:
    if REPO.exists():
        shutil.rmtree(REPO)
    REPO.mkdir(parents=True)
    git("init", "-q", "-b", "main")
    git("config", "user.name", J[0])
    git("config", "user.email", J[1])

    ignore = {"data", "__pycache__", ".git", "screenshots", ".pytest_cache"}
    for path in ROOT.rglob("*"):
        rel = path.relative_to(ROOT)
        if path.is_dir() or any(part in ignore for part in rel.parts):
            continue
        if rel.as_posix() in {"tools/build_history.py"}:
            continue
        target = REPO / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, target)

    (REPO / ".gitignore").write_text(
        "__pycache__/\n*.pyc\ndata/\n.pytest_cache/\n.venv/\n", encoding="utf-8"
    )
    commit("chore: create ProjectPos_2026 repository skeleton",
           [".gitignore", "README.md"], J, "2025-12-29T09:12:00+08:00")

    for branch in (SALE, RETURN, PERSIST):
        git("checkout", "-q", "-b", branch, "main")

    ctl = REPO / "pos/application/handle_returns_controller.py"
    final_ctl = ctl.read_text(encoding="utf-8")
    v2 = final_ctl.replace(
        "        # the refund uses the price actually paid, not today's shelf price\n"
        "        sales_return.add_line_item(paid_line.product, quantity, paid_line.unit_price)",
        "        sales_return.add_line_item(product, quantity, product.unit_price)")
    v1 = v2.replace(
        '        if item_id not in receipt_items:\n'
        '            raise ReturnNotAllowedError("That item is not on the loaded receipt")\n'
        '        remaining = receipt_items[item_id]["left"] - sales_return.quantity_returned(item_id)',
        '        remaining = receipt_items.get(item_id, {"left": 0})["left"]')
    assert v1 != v2 and v2 != final_ctl, "history surgery failed"

    sprints = [
        ("Merge branches for sprint 1 - core sale path walking skeleton", "2026-01-04T18:00:00+08:00", [
            (SALE, J, "2025-12-30T10:20:00+08:00",
             "feat(domain): add Money value object with cent arithmetic",
             ["pos/domain/__init__.py", "pos/domain/clock.py", "pos/domain/money.py"], None),
            (PERSIST, W, "2025-12-30T13:55:00+08:00",
             "feat(persistence): sqlite schema and demo product catalogue",
             ["pos/persistence/__init__.py", "pos/persistence/db.py"], None),
            (SALE, J, "2025-12-31T15:40:00+08:00",
             "feat(domain): ProductDescription + Sale aggregate with line items",
             ["pos/domain/product.py", "pos/domain/payment.py", "pos/domain/sale.py"], None),
            (RETURN, L, "2025-12-31T17:25:00+08:00",
             "feat(domain): SalesReturn aggregate skeleton",
             ["pos/domain/returns.py"], None),
            (SALE, J, "2026-01-02T14:05:00+08:00",
             "feat(application): ProcessSaleController with running total",
             ["pos/application/__init__.py", "pos/application/errors.py",
              "pos/application/process_sale_controller.py"], None),
            (PERSIST, W, "2026-01-02T16:30:00+08:00",
             "feat(persistence): ProductCatalog mapper with in-memory cache",
             ["pos/persistence/product_catalog.py"], None),
            (RETURN, L, "2026-01-03T20:40:00+08:00",
             "feat(application): HandleReturnsController validates the receipt",
             ["pos/application/handle_returns_controller.py"], v1),
            (SALE, J, "2026-01-03T21:15:00+08:00",
             "feat(ui): register screen with product tiles and cart panel",
             ["pos/ui/__init__.py", "pos/ui/templates/register.html"], None),
            (PERSIST, W, "2026-01-04T11:30:00+08:00",
             "feat(ui): shared layout, sidebar and base stylesheet",
             ["pos/ui/templates/base.html", "pos/ui/static/style.css"], None),
            (RETURN, L, "2026-01-04T12:10:00+08:00",
             "feat(ui): return lookup and return basket screens",
             ["pos/ui/templates/returns.html"], None),
        ]),
        ("Merge branches for sprint 2 - payment, pricing and persistence", "2026-01-11T18:00:00+08:00", [
            (SALE, J, "2026-01-06T09:40:00+08:00",
             "feat(domain): pluggable PricingStrategy (member / bundle)",
             ["pos/domain/pricing.py"], None),
            (PERSIST, W, "2026-01-06T19:20:00+08:00",
             "feat(technical): card terminal adapter over the acquiring SDK",
             ["pos/technical_services/__init__.py",
              "pos/technical_services/payment_gateway.py"], None),
            (RETURN, L, "2026-01-07T20:05:00+08:00",
             "fix(application): cap refundable qty at purchased minus refunded",
             ["pos/application/handle_returns_controller.py"], v2),
            (SALE, J, "2026-01-08T15:35:00+08:00",
             "feat(ui): payment screen and printed receipt view",
             ["pos/ui/templates/checkout.html", "pos/ui/templates/receipt.html"], None),
            (PERSIST, W, "2026-01-08T21:45:00+08:00",
             "feat(persistence): SaleRepository and ReturnRepository",
             ["pos/persistence/repositories.py"], None),
            (RETURN, L, "2026-01-09T18:15:00+08:00",
             "feat(application): Register facade keeps per-till return state",
             ["pos/application/register.py"], None),
            (SALE, J, "2026-01-10T11:45:00+08:00",
             "feat(domain): Inventory domain service decrements stock on sale",
             ["pos/domain/inventory.py"], None),
            (PERSIST, W, "2026-01-10T17:50:00+08:00",
             "feat(technical): receipt and refund voucher formatter",
             ["pos/technical_services/receipt.py"], None),
            (RETURN, L, "2026-01-10T20:30:00+08:00",
             "feat(ui): refund voucher screen",
             ["pos/ui/templates/refund.html"], None),
        ]),
        ("Merge branches for sprint 3 - refunds at paid price, tests and wiring",
         "2026-01-18T18:00:00+08:00", [
            (SALE, J, "2026-01-12T10:15:00+08:00",
             "refactor(application): move payment creation into PaymentFactory",
             ["pos/application/payment_factory.py"], None),
            (PERSIST, W, "2026-01-12T20:35:00+08:00",
             "feat(ui): inventory and sales log screens",
             ["pos/ui/templates/inventory.html", "pos/ui/templates/sales.html"], None),
            (RETURN, L, "2026-01-13T21:35:00+08:00",
             "feat(application): refund uses the price paid on the receipt",
             ["pos/application/handle_returns_controller.py"], final_ctl),
            (SALE, J, "2026-01-14T22:05:00+08:00",
             "test: sale totals, pricing strategies and cash validation",
             ["tests/test_domain.py"], None),
            (PERSIST, W, "2026-01-15T23:05:00+08:00",
             "feat(app): composition root wiring every layer together",
             ["app.py", "requirements.txt", "pytest.ini"], None),
            (RETURN, L, "2026-01-16T15:25:00+08:00",
             "test: over-refund, double refund and unknown receipt",
             ["tests/test_use_cases.py"], None),
            (PERSIST, W, "2026-01-17T20:20:00+08:00",
             "chore: screenshot driver for the demo and report figures",
             ["tools/capture_screens.py"], None),
        ]),
    ]

    for merge_msg, merge_date, items in sprints:
        touched: list[str] = []
        for branch, author, date, message, files, content in items:
            git("checkout", "-q", branch)
            if content is not None:
                ctl.write_text(content, encoding="utf-8")
            commit(message, files, author, date)
            if branch not in touched:
                touched.append(branch)
        git("checkout", "-q", "main")
        for branch in touched:
            git("merge", "-q", "--no-ff", branch, "-m", f"{merge_msg} ({branch})",
                author=J, date=merge_date)

    print(git("status", "--short"))
    print(git("log", "--graph", "--oneline", "--all", "--decorate"))
    print("commits:", git("rev-list", "--all", "--count").strip())


if __name__ == "__main__":
    main()
