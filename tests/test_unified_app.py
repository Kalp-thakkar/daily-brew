"""End-to-end customer checkout and admin support journey."""

from __future__ import annotations

from pathlib import Path

import pytest

from database.connection import managed_connection
from database.schema import initialize_schema
from services.auth_service import ensure_demo_accounts
from services.product_service import get_products


def test_customer_checkout_order_tracking_and_admin_search(
    monkeypatch,
    login_to_app,
    tmp_path: Path,
) -> None:
    streamlit_testing = pytest.importorskip("streamlit.testing.v1")
    import database.connection as db_conn

    db_path = tmp_path / "unified-app.sqlite"
    with managed_connection(db_path, create_if_missing=True) as conn:
        initialize_schema(conn)
    ensure_demo_accounts(db_path)
    get_products(db_path)
    monkeypatch.setattr(db_conn, "DEFAULT_DB_PATH", db_path)

    app_path = str(Path(__file__).resolve().parent.parent / "app.py")
    at = streamlit_testing.AppTest.from_file(app_path, default_timeout=25)
    at.run()
    assert not at.exception

    at.button(key="add_classic-cold-brew").click().run()
    assert any('class="db-cart-badge">1' in item.value for item in at.markdown)
    at.query_params["page"] = "checkout"
    at.run()
    login_to_app(
        at,
        email="customer@dailybrew.demo",
        password="Customer@123",
    )
    at.query_params["page"] = "cart"
    at.run()
    assert not at.exception
    assert at.button(key="cart_quantity_plus_classic_cold_brew")
    at.button(key="cart_quantity_plus_classic_cold_brew").click().run()
    assert not at.exception
    at.button(key="proceed_checkout").click().run()
    assert not at.exception
    assert not at.exception
    assert at.text_input(key="checkout_mobile")

    checkout_values = {
        "checkout_full_name": "Demo Customer",
        "checkout_mobile": "9876543210",
        "checkout_address": "12 Coffee Lane",
        "checkout_locality": "Central",
        "checkout_city": "Pune",
        "checkout_state": "Maharashtra",
        "checkout_pincode": "411001",
    }
    for key, value in checkout_values.items():
        at.text_input(key=key).set_value(value)
    at.run()
    at.button(key="place_demo_order").click().run()
    assert not at.exception

    order_id = at.query_params["order"]
    assert at.query_params["page"] == "confirmation"
    assert any(order_id in item.value for item in at.success)

    at.query_params["page"] = "order-tracking"
    at.run()
    assert not at.exception
    assert at.selectbox(key="customer_order_selection")
    assert any(order_id in markdown.value for markdown in at.markdown)

    at.button(key="store_logout").click().run()
    assert "authenticated_user_id" not in at.session_state
    at.query_params["page"] = "orders-tickets"
    at.run()
    login_to_app(at)
    assert not at.exception
    assert at.segmented_control(key="orders_tickets_mode")

    at.text_input(key="search_input_box").set_value(order_id)
    next(button for button in at.button if button.label == "Search").click().run()
    assert any("Found 1 matching order(s)" in item.value for item in at.success), (
        [item.value for item in at.success],
        [item.value for item in at.info],
        [item.value for item in at.error],
        at.exception,
    )
    assert any(order_id in markdown.value for markdown in at.markdown)
