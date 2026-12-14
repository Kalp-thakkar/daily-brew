"""Authentication, authorization, and customer order-isolation tests."""

from __future__ import annotations

import hashlib
from pathlib import Path

import pytest

from database.connection import managed_connection
from database.schema import initialize_schema
from services.auth_service import (
    AuthorizationError,
    authenticate,
    ensure_demo_accounts,
    require_role,
)
from services.cart_service import add_item
from services.checkout_service import create_order
from services.customer_service import (
    get_customer_order_confirmation,
    get_customer_orders,
)
from services.product_service import get_products


@pytest.fixture
def auth_db(tmp_path: Path) -> Path:
    db_path = tmp_path / "auth.sqlite"
    with managed_connection(db_path, create_if_missing=True) as conn:
        initialize_schema(conn)
    ensure_demo_accounts(db_path)
    return db_path


def _insert_second_customer(db_path: Path) -> int:
    salt = b"daily-brew-test!"
    digest = hashlib.pbkdf2_hmac(
        "sha256", b"Other@123", salt, 310_000
    ).hex()
    with managed_connection(db_path) as conn:
        cursor = conn.execute(
            """
            INSERT INTO auth_users
                (email, password_hash, role, display_name, created_at)
            VALUES (?, ?, 'customer', 'Other Customer', '2026-12-14T00:00:00')
            """,
            (
                "other@dailybrew.demo",
                f"pbkdf2_sha256$310000${salt.hex()}${digest}",
            ),
        )
        return int(cursor.lastrowid)


def _checkout_form(email: str, mobile: str) -> dict[str, str]:
    return {
        "full_name": "Test Customer",
        "email": email,
        "mobile": mobile,
        "address_line": "12 Coffee Lane",
        "locality": "Central",
        "city": "Pune",
        "state": "Maharashtra",
        "pincode": "411001",
    }


def test_demo_accounts_are_hashed_and_roles_are_revalidated(auth_db: Path) -> None:
    customer = authenticate("CUSTOMER@DAILYBREW.DEMO", "Customer@123", auth_db)
    admin = authenticate("admin@dailybrew.demo", "Admin@123", auth_db)

    assert customer is not None
    assert customer["role"] == "customer"
    assert admin is not None
    assert admin["role"] == "admin"
    assert authenticate("admin@dailybrew.demo", "wrong", auth_db) is None

    with managed_connection(auth_db) as conn:
        password_hash = conn.execute(
            "SELECT password_hash FROM auth_users WHERE email = ?",
            ("customer@dailybrew.demo",),
        ).fetchone()["password_hash"]
    assert password_hash.startswith("pbkdf2_sha256$")
    assert "Customer@123" not in password_hash
    assert require_role(admin["user_id"], "admin", auth_db)["role"] == "admin"
    with pytest.raises(AuthorizationError):
        require_role(customer["user_id"], "admin", auth_db)


def test_production_mode_does_not_seed_static_demo_credentials(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    db_path = tmp_path / "production.sqlite"
    monkeypatch.setenv("DAILY_BREW_ENV", "development")
    with managed_connection(db_path, create_if_missing=True) as conn:
        initialize_schema(conn)
    ensure_demo_accounts(db_path)
    monkeypatch.setenv("DAILY_BREW_ENV", "production")

    ensure_demo_accounts(db_path)

    with managed_connection(db_path) as conn:
        assert conn.execute("SELECT COUNT(*) FROM auth_users").fetchone()[0] == 2
    assert authenticate("admin@dailybrew.demo", "Admin@123", db_path) is None


def test_customer_orders_and_confirmations_are_account_scoped(auth_db: Path) -> None:
    products = get_products(auth_db)
    customer = authenticate("customer@dailybrew.demo", "Customer@123", auth_db)
    assert customer is not None
    other_user_id = _insert_second_customer(auth_db)

    add_item("customer-checkout-one", products[0]["slug"], 1, auth_db)
    first = create_order(
        "customer-checkout-one",
        _checkout_form("customer@dailybrew.demo", "9876543210"),
        "cod",
        auth_db,
        "customer-order-one",
        authenticated_user_id=customer["user_id"],
    )
    add_item("customer-checkout-two", products[1]["slug"], 1, auth_db)
    second = create_order(
        "customer-checkout-two",
        _checkout_form("other@dailybrew.demo", "9876543211"),
        "cod",
        auth_db,
        "customer-order-two",
        authenticated_user_id=other_user_id,
    )

    own_orders = get_customer_orders(customer["user_id"], auth_db)
    assert [order["order_id"] for order in own_orders] == [first["order_id"]]
    assert get_customer_order_confirmation(
        customer["user_id"], first["order_id"], auth_db
    )["order_id"] == first["order_id"]
    with pytest.raises(KeyError):
        get_customer_order_confirmation(
            customer["user_id"], second["order_id"], auth_db
        )
    with pytest.raises(AuthorizationError):
        get_customer_orders(
            authenticate("admin@dailybrew.demo", "Admin@123", auth_db)["user_id"],
            auth_db,
        )


def test_authenticated_checkout_cannot_claim_an_existing_phone(auth_db: Path) -> None:
    customer = authenticate("customer@dailybrew.demo", "Customer@123", auth_db)
    assert customer is not None
    with managed_connection(auth_db) as conn:
        conn.execute(
            """
            INSERT INTO customers (full_name, email, phone, created_at)
            VALUES ('Existing Customer', 'someone@example.com', '9876543210', '2026-12-14')
            """
        )
    get_products(auth_db)
    add_item("phone-claim", "classic-cold-brew", 1, auth_db)

    with pytest.raises(ValueError, match="already associated"):
        create_order(
            "phone-claim",
            _checkout_form("customer@dailybrew.demo", "9876543210"),
            "cod",
            auth_db,
            authenticated_user_id=customer["user_id"],
        )


def test_customer_cannot_open_admin_route_and_logout_clears_session(login_to_app) -> None:
    streamlit_testing = pytest.importorskip("streamlit.testing.v1")
    app_path = str(Path(__file__).resolve().parent.parent / "app.py")
    at = streamlit_testing.AppTest.from_file(app_path, default_timeout=20)
    at.query_params["page"] = "orders-tickets"
    at.run()

    assert not at.exception
    assert len(at.sidebar.radio) == 0
    login_to_app(
        at,
        email="customer@dailybrew.demo",
        password="Customer@123",
    )

    assert not at.exception
    assert at.session_state["authenticated_user"]["role"] == "customer"
    assert len(at.sidebar.radio) == 0
    assert at.query_params["page"] == "shop"
    at.button(key="store_logout").click().run()
    assert "authenticated_user_id" not in at.session_state
