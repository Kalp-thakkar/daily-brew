"""Customer-scoped access to storefront orders and confirmations."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from database.connection import managed_connection
from services.auth_service import require_role
from services.checkout_service import get_order_confirmation


def get_customer_orders(
    user_id: int,
    db_path: str | Path | None = None,
) -> list[dict[str, Any]]:
    """Return only the signed-in customer's public order-tracking fields."""
    user = require_role(user_id, "customer", db_path)
    customer_id = user.get("customer_id")
    if customer_id is None:
        return []
    with managed_connection(db_path) as conn:
        rows = conn.execute(
            """
            SELECT order_id, created_at, status, courier, awb, items, total
            FROM orders
            WHERE customer_id = ?
            ORDER BY created_at DESC, order_id DESC
            """,
            (customer_id,),
        ).fetchall()
    return [dict(row) for row in rows]


def get_customer_order_confirmation(
    user_id: int,
    order_id: str,
    db_path: str | Path | None = None,
) -> dict[str, Any]:
    """Return a confirmation only when it belongs to the authenticated customer."""
    user = require_role(user_id, "customer", db_path)
    customer_id = user.get("customer_id")
    if customer_id is None:
        raise KeyError("Order not found.")
    with managed_connection(db_path) as conn:
        row = conn.execute(
            """
            SELECT order_id
            FROM orders
            WHERE order_id = ? COLLATE NOCASE AND customer_id = ?
            """,
            (str(order_id or "").strip(), customer_id),
        ).fetchone()
    if row is None:
        raise KeyError("Order not found.")
    return get_order_confirmation(str(row["order_id"]), db_path)
