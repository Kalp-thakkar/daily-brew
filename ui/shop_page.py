"""Premium Daily Brew storefront integrated into the support application."""

from __future__ import annotations

import html
import json
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any

import streamlit as st

from chatbot.llm_provider import create_provider
from chatbot.optimized import answer as brew_buddy_answer

from services.cart_service import (
    add_item,
    get_cart,
    merge_carts,
    remove_item,
    set_quantity,
)
from services.checkout_service import (
    CheckoutValidationError,
    create_order,
    validate_checkout,
)
from services.auth_service import (
    AuthorizationError,
    clear_authentication,
)
from services.customer_service import (
    get_customer_order_confirmation,
    get_customer_orders,
)
from services.product_service import get_products


PROJECT_ROOT = Path(__file__).resolve().parent.parent
PRODUCTS_DIR = PROJECT_ROOT / "data" / "products"


def _load_json(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def _load_products() -> list[dict[str, Any]]:
    return [
        _load_json(path)
        for path in sorted(PRODUCTS_DIR.glob("*.json"))
    ]


def _offer_is_active(config: dict[str, Any]) -> bool:
    if not config.get("enabled", False):
        return False
    now = datetime.now().astimezone()
    start = datetime.fromisoformat(str(config["startDate"]))
    end = datetime.fromisoformat(str(config["endDate"]))
    return start <= now <= end


def _session_id(
    current_user: dict[str, Any] | None = None,
    *,
    admin_preview: bool = False,
) -> str:
    session_id = str(st.query_params.get("session", "")).strip()
    if not session_id:
        session_id = uuid.uuid4().hex
        st.query_params["session"] = session_id
    st.session_state["daily_brew_session_id"] = session_id
    if admin_preview and current_user is not None:
        return f"admin-preview-{current_user['user_id']}"
    if current_user is not None and current_user.get("role") == "customer":
        return f"customer-{current_user['user_id']}"
    return session_id


def _active_session_id() -> str:
    return _session_id(
        st.session_state.get("authenticated_user"),
        admin_preview=bool(st.session_state.get("shop_admin_preview", False)),
    )


def _clear_store_search() -> None:
    st.session_state["store_search"] = ""


def _shop_css(*, admin_preview: bool = False) -> None:
    sidebar_rule = "" if admin_preview else (
        "[data-testid=\"stSidebar\"], section[data-testid=\"stSidebar\"] "
        "{ display: none !important; }"
    )
    main_padding = "0 1rem 2rem" if admin_preview else "0"
    css = """
        <style>
        __SIDEBAR_RULE__
        [data-testid="stHeader"], header[data-testid="stHeader"] { display: none !important; }
        [data-testid="stAppViewContainer"] { background: #f8f1e5; }
        [data-testid="stMain"] { background: #f8f1e5; }
        [data-testid="stMainBlockContainer"] {
            width: 100%;
            max-width: none;
            padding: __MAIN_PADDING__;
        }
        [data-testid="block-container"] {
            width: 100%;
            max-width: none;
            padding-left: 0;
            padding-right: 0;
        }
        [data-testid="stMain"] > div {
            width: 100%;
            max-width: none;
        }
        [data-testid="stVerticalBlock"] {
            width: 100%;
        }
        .db-store-header {
            min-height: 58px;
            width: 100%;
            margin: 0;
            padding: 0 5%;
            background: #fffaf2;
            border-bottom: 1px solid #e4d4bd;
        }
        .db-store-header-row { min-height:58px; align-items:center; }
        .db-store-brand {
            font-family: Georgia, "Times New Roman", serif;
            color: #482411;
            font-size: 1.52rem;
            font-weight: 800;
            white-space: nowrap;
        }
        .db-store-nav {
            display: flex;
            justify-content: center;
            gap: 2.1rem;
            color: #482411;
            font-family: Georgia, "Times New Roman", serif;
            font-size: 0.93rem;
        }
        .db-store-actions {
            display: flex;
            justify-content: flex-end;
            align-items: center;
            gap: 0.35rem;
            color: #482411;
        }
        .db-cart-badge {
            display: inline-grid;
            place-items: center;
            min-width: 19px;
            height: 19px;
            margin: 0;
            border-radius: 999px;
            background: #482411;
            color: #fff;
            font-size: 0.66rem;
        }
        .st-key-cart_wrapper {
            align-items: center;
            flex-shrink: 0;
            flex-wrap: nowrap;
            gap: 0.35rem;
            min-width: 72px;
        }
        .st-key-cart_wrapper .db-cart-badge {
            position: static;
            flex: 0 0 auto;
        }
        .db-hero {
            height: 250px;
            width: 100%;
            margin: 0;
            position: relative;
            overflow: hidden;
            background:
                linear-gradient(90deg, #fffaf2 0%, #fffaf2 42%, rgba(255,250,242,.15) 61%, rgba(255,250,242,0) 100%),
                url("/app/static/images/hero-coffee.jpg") center right / 62% 100% no-repeat,
                #f3e3cb;
        }
        .db-hero-copy {
            position: absolute;
            left: 7%;
            top: 12px;
            width: 430px;
        }
        .db-hero h1 {
            margin: 0;
            color: #482411;
            font-family: Georgia, "Times New Roman", serif;
            font-size: 2.85rem;
            line-height: 0.92;
            letter-spacing: -0.035em;
        }
        .db-hero p {
            margin: 8px 0 10px 0;
            color: #482411;
            font-family: Georgia, "Times New Roman", serif;
            font-size: 1.05rem;
            line-height: 1.35;
        }
        .db-hero-cta {
            display: inline-flex;
            align-items: center;
            min-height: 38px;
            margin-top: 8px;
            padding: 0 16px;
            background: #a75d2e;
            color: #fffaf2 !important;
            border: 1px solid #a75d2e;
            border-radius: 9px;
            text-decoration: none;
            font-family: Georgia, "Times New Roman", serif;
            font-size: 0.82rem;
            font-weight: 700;
        }
        .db-collection-heading {
            height: 70px;
            width: 100%;
            margin: 0;
            display: flex;
            align-items: center;
            justify-content: center;
            background: #fffaf2;
            color: #482411;
            font-family: Georgia, "Times New Roman", serif;
            font-size: 1.72rem;
            font-weight: 800;
        }
        .db-collection-heading:before,
        .db-collection-heading:after {
            content: "";
            width: 70px;
            height: 1px;
            margin: 0 13px;
            background: #b6a18a;
        }
        .db-catalog {
            background: #fffaf2;
            width: 100%;
            margin: 0;
            padding: 0 5% 18px 5%;
        }
        .db-catalog-card {
            min-height: 205px;
            display: grid;
            grid-template-columns: 43% 57%;
            border: 1px solid #e1d1bb;
            border-radius: 14px;
            background: #fff9f0;
            overflow: hidden;
        }
        .db-catalog-card img {
            width: 100%;
            height: 205px;
            object-fit: cover;
        }
        .db-catalog-copy {
            padding: 26px 20px 16px 20px;
            color: #482411;
            font-family: Georgia, "Times New Roman", serif;
        }
        .db-catalog-copy h3 {
            margin: 0 0 8px 0;
            font-size: 1.23rem;
            line-height: 1.05;
        }
        .db-catalog-copy p {
            min-height: 48px;
            margin: 0 0 7px 0;
            color: #72513b;
            font-family: Georgia, "Times New Roman", serif;
            font-size: 0.84rem;
            line-height: 1.25;
        }
        .db-catalog-price {
            display: block;
            margin: 2px 0 12px 0;
            font-size: 1.12rem;
            font-weight: 800;
        }
        .db-benefits-bar {
            min-height: 96px;
            width: 100%;
            margin: 0;
            display: grid;
            grid-template-columns: repeat(3, 1fr);
            align-items: center;
            background: #fffaf2;
            border-top: 1px solid #ede3d5;
        }
        .db-benefit {
            text-align: center;
            color: #482411;
            font-family: Georgia, "Times New Roman", serif;
            font-size: 0.93rem;
            font-weight: 800;
            border-right: 1px solid #ddcbb0;
        }
        .db-benefit:last-child { border-right: 0; }
        .db-footer {
            width: 100%;
            background: #482411;
            color: #fff9f0;
            padding: 36px 5%;
            display: grid;
            grid-template-columns: 1.4fr 1fr 1fr 1fr;
            gap: 30px;
        }
        .db-footer h3 { color:#fff9f0; font-family:Georgia,serif; margin:0 0 12px 0; }
        .db-footer a { color:#f3e8d5; text-decoration:none; display:block; margin:7px 0; font-size:.86rem; }
        .db-chat-button {
            position: fixed; right: 22px; bottom: 22px; z-index: 9999;
        }
        .db-chat-button button {
            width: 56px; height: 56px; border-radius: 999px;
            background:#a65d30; color:#fff9f0; border:1px solid #874522;
            box-shadow:0 8px 24px rgba(72,36,17,.22);
        }
        .st-key-brew_buddy_widget {
            position: fixed;
            right: 22px;
            bottom: 22px;
            z-index: 9999;
        }
        .st-key-brew_buddy_widget button {
            width: 56px;
            height: 56px;
            border-radius: 999px;
            background: #a65d30;
            color: #fff9f0;
            border: 1px solid #874522;
        }
        [data-testid="stChatInput"] textarea,
        [data-testid="stChatInput"] input {
            background: #FFF9F0 !important;
            color: #482411 !important;
            caret-color: #482411 !important;
            border: 1px solid #E6D7C3 !important;
        }
        [data-testid="stChatInput"] textarea::placeholder,
        [data-testid="stChatInput"] input::placeholder {
            color: #927E6A !important;
            opacity: 1;
        }
        .st-key-customer_cart_page,
        .st-key-customer_checkout_page {
            box-sizing: border-box;
            width: 100%;
            max-width: 1120px;
            margin: 0 auto;
            padding: clamp(24px, 4vw, 48px) clamp(16px, 3vw, 32px);
            color: #1F1A17;
        }
        .st-key-customer_cart_page h1,
        .st-key-customer_checkout_page h1 {
            color: #482411;
            font-family: Georgia, "Times New Roman", serif;
            letter-spacing: -0.025em;
        }
        .st-key-customer_cart_page [class*="st-key-cart_item_"],
        .st-key-cart_summary_card,
        .st-key-checkout_delivery_card,
        .st-key-checkout_order_summary {
            border: 1px solid #E6D7C3;
            border-radius: 16px;
            background: #FFFAF2;
            box-shadow: 0 8px 24px rgba(72, 36, 17, 0.06);
        }
        .st-key-customer_cart_page [class*="st-key-cart_item_"] img,
        .st-key-checkout_order_summary img {
            border: 1px solid #E6D7C3;
            border-radius: 12px;
            object-fit: cover;
        }
        .st-key-checkout_order_summary [class*="st-key-checkout_item_"] {
            padding: 8px 0;
            border-bottom: 1px solid #EFE5D8;
        }
        .db-cart-quantity {
            display: inline-grid;
            width: 34px;
            height: 36px;
            place-items: center;
            border: 1px solid #E6D7C3;
            border-radius: 9px;
            background: #FFFFFF;
            color: #482411;
            font-weight: 700;
        }
        .db-cart-line-total {
            color: #482411;
            font-size: 0.98rem;
            font-weight: 700;
            white-space: nowrap;
        }
        .db-order-total-row,
        .db-order-grand-total {
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 12px;
            padding: 9px 0;
            color: #594637;
        }
        .db-order-total-row + .db-order-total-row {
            border-top: 1px solid #EFE5D8;
        }
        .db-order-grand-total {
            margin-top: 6px;
            padding-top: 15px;
            border-top: 1px solid #DCC8B0;
            color: #482411;
            font-size: 1.12rem;
            font-weight: 800;
        }
        .db-checkout-item-name {
            margin: 0;
            color: #482411;
            font-weight: 700;
            line-height: 1.35;
        }
        .db-checkout-item-price {
            color: #72513B;
            font-size: 0.88rem;
        }
        .st-key-checkout_order_summary {
            position: sticky;
            top: 1rem;
            align-self: flex-start;
        }
        .st-key-customer_cart_page button[kind="primary"],
        .st-key-customer_checkout_page button[kind="primary"] {
            min-height: 46px;
            border-radius: 10px;
            background: #A75D2E;
            border-color: #A75D2E;
            color: #FFFAF2;
            font-weight: 700;
        }
        @media (max-width: 760px) {
            [data-testid="stMainBlockContainer"] { width:100%; max-width:none; padding: 0; }
            .st-key-customer_cart_page,
            .st-key-customer_checkout_page {
                padding: 24px 14px 36px;
            }
            .st-key-checkout_order_summary {
                position: static;
            }
            .db-store-header {
                grid-template-columns: 1fr auto;
                margin: 0;
                padding: 0 16px;
                min-height: 64px;
            }
            .db-store-nav { display: none; }
            .db-store-actions { grid-column: 2; }
            .db-hero {
                height: 330px;
                margin: 0;
                background:
                    linear-gradient(0deg, #fffaf2 0%, rgba(255,250,242,.96) 38%, rgba(255,250,242,.15) 66%, transparent 100%),
                    url("app/static/images/daily-brew-hero.svg") 55% 0 / 100% 68% no-repeat,
                    #f3e3cb;
            }
            .db-hero-copy {
                left: 20px;
                top: 172px;
                width: calc(100% - 40px);
            }
            .db-hero h1 { font-size: 2.45rem; }
            .db-hero p { display: none; }
            .db-collection-heading { margin: 0; }
            .db-catalog { margin: 0; padding: 0 12px 12px 12px; }
            .db-catalog-card {
                grid-template-columns: 42% 58%;
                min-height: 160px;
            }
            .db-catalog-card img { height: 160px; }
            .db-catalog-copy { padding: 18px 12px 10px 12px; }
            .db-catalog-copy h3 { font-size: 1rem; }
            .db-catalog-copy p { font-size: 0.76rem; min-height: 38px; }
            .db-benefits-bar { margin: 0; }
            .db-footer { grid-template-columns: 1fr 1fr; padding:28px 18px; }
        }
        </style>
        """
    st.html(
        css.replace("__SIDEBAR_RULE__", sidebar_rule).replace(
            "__MAIN_PADDING__", main_padding
        )
    )


def _header(
    cart_count: int,
    current_user: dict[str, Any] | None = None,
    *,
    admin_preview: bool = False,
) -> None:
    route_page = str(st.query_params.get("page", "shop")).lower()
    route_category = str(st.query_params.get("category", "")).lower()
    route_product = str(st.query_params.get("product", "")).lower()
    if route_page == "category" and route_category == "coffee-beans":
        nav_default = "Coffee Beans"
    elif route_page == "category" and route_category == "instant-coffee":
        nav_default = "Instant Coffee"
    elif route_page == "product" and route_product in {"classic", "classic-cold-brew", "hazelnut", "hazelnut-cold-brew"}:
        nav_default = "Cold Brew"
    elif route_page == "product" and route_product == "coffee-beans":
        nav_default = "Coffee Beans"
    elif route_page == "product" and route_product == "instant-coffee":
        nav_default = "Instant Coffee"
    elif route_page == "story":
        nav_default = "Our Story"
    else:
        nav_default = "Shop"
    st.markdown('<div class="db-store-header">', unsafe_allow_html=True)
    brand_col, nav_col, actions_col = st.columns(
        [1.45, 4.7, 1.4], gap="small", vertical_alignment="center"
    )
    with brand_col:
        st.markdown(
            '<div class="db-store-brand"><svg width="18" height="18" viewBox="0 0 24 24" style="vertical-align:-3px;margin-right:5px"><path fill="#482411" d="M12 3C7.6 3 4 6.6 4 11c0 5.5 4.7 10 8 10 3.3 0 8-4.5 8-10 0-4.4-3.6-8-8-8zm1 15.8c-1.8-1-3.2-3.2-3.7-5.8-.6-3.1.2-5.9 2-7.6 3.5.4 6.7 3.1 6.7 7.1 0 2.6-2.3 5.4-5 6.3zm-2.7-12c-1.1 1.4-1.5 3.4-1.1 5.7.4 2.2 1.5 4 3 5.1-2.4-.8-5.2-4-5.2-7.5 0-1.3.4-2.5 1-3.5z"/></svg>Daily Brew</div>',
            unsafe_allow_html=True,
        )
    with nav_col:
        selected = st.pills(
            "Store navigation",
            options=["Shop", "Cold Brew", "Coffee Beans", "Instant Coffee", "Our Story"],
            default=nav_default,
            label_visibility="collapsed",
            key="store_navigation",
        )
        previous = st.session_state.setdefault("store_navigation_previous", nav_default)
        changed = selected != previous
        st.session_state["store_navigation_previous"] = selected
        if changed and selected == "Shop":
            st.query_params["page"] = "shop"
            st.query_params.pop("product", None)
            st.query_params.pop("category", None)
        elif changed and selected == "Cold Brew":
            st.query_params["page"] = "product"
            st.query_params["product"] = "classic-cold-brew"
            st.query_params.pop("category", None)
        elif changed and selected == "Coffee Beans":
            st.query_params["page"] = "product"
            st.query_params["product"] = "coffee-beans"
            st.query_params.pop("category", None)
        elif changed and selected == "Instant Coffee":
            st.query_params["page"] = "product"
            st.query_params["product"] = "instant-coffee"
            st.query_params.pop("category", None)
        elif changed and selected == "Our Story":
            st.query_params["page"] = "story"
    with actions_col:
        action_cols = st.columns([1, 1, 1.3], gap="small")
        with action_cols[0]:
            with st.popover("", icon=":material/search:", help="Search products"):
                query = st.text_input(
                    "Search products",
                    key="store_search",
                    placeholder="Cold brew, coffee beans, instant coffee...",
                )
                col_clear, col_label = st.columns([1, 3])
                with col_clear:
                    st.button(
                        "Clear",
                        key="store_search_clear",
                        width="stretch",
                        on_click=_clear_store_search,
                    )
                with col_label:
                    st.caption("Search the Daily Brew catalogue")

                if query:
                    needle = query.strip().lower()
                    matches = [
                        product for product in get_products()
                        if needle in " ".join((
                            str(product["name"]),
                            str(product["category"]),
                            str(product["description"]),
                            str(product["slug"]),
                        )).lower()
                    ]
                    if not matches:
                        st.info("No products found.")
                    for product in matches:
                        product_cols = st.columns([0.28, 0.72], vertical_alignment="center")
                        with product_cols[0]:
                            image_path = PROJECT_ROOT / str(product["image_path"])
                            if image_path.exists():
                                st.image(str(image_path), width="stretch")
                        with product_cols[1]:
                            st.markdown(f"**{html.escape(product['name'])}**")
                            st.caption(f"₹{float(product['price']):,.0f}")
                            if st.button(
                                "View",
                                key=f"search_result_{product['slug']}",
                                width="stretch",
                            ):
                                st.query_params["page"] = "product"
                                st.query_params["product"] = product["slug"]
                                st.rerun()
        with action_cols[1]:
            with st.container(horizontal=True, key="cart_wrapper"):
                if st.button("", icon=":material/shopping_cart:", key="store_cart", help="Open cart"):
                    st.query_params["page"] = "cart"
                st.markdown(f'<span class="db-cart-badge">{cart_count}</span>', unsafe_allow_html=True)
        with action_cols[2]:
            if not admin_preview and current_user is None:
                if st.button(
                    "Sign in",
                    icon=":material/person:",
                    key="store_sign_in",
                    help="Sign in to track orders and check out",
                ):
                    st.query_params["page"] = "login"
                    st.rerun()
            elif not admin_preview and current_user is not None:
                with st.popover("Profile", icon=":material/person:"):
                    st.caption(current_user["email"])
                    if st.button("Order tracking", key="profile_order_tracking", width="stretch"):
                        st.query_params["page"] = "order-tracking"
                        st.rerun()
                    if st.button("Customer support", key="profile_customer_support", width="stretch"):
                        st.query_params["page"] = "customer-support"
                        st.rerun()
                    if st.button("Log out", key="store_logout", width="stretch"):
                        clear_authentication(st.session_state)
                        st.query_params["page"] = "shop"
                        st.rerun()
    st.markdown("</div>", unsafe_allow_html=True)


def _hero() -> None:
    st.markdown(
        """
        <div class="db-hero">
            <div class="db-hero-copy">
                <h1>Find your<br>perfect brew.</h1>
                <p>Premium coffee, crafted for every sip.<br>Small-batch. Big flavour.</p>
                <a class="db-hero-cta" href="#shop-brews">Explore the collection &nbsp; →</a>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )



def _catalog_card(title: str, subtitle: str, price: str, image: str, key: str | None = None) -> None:
    card = st.container(border=True)
    with card:
        columns = st.columns([0.43, 0.57], gap="small")
        with columns[0]:
            st.image(str(PROJECT_ROOT / "static" / "images" / image), caption=None, width="stretch")
        with columns[1]:
            st.markdown(
                f"<div class='db-catalog-copy'><h3>{html.escape(title)}</h3>"
                f"<p>{html.escape(subtitle)}</p><span class='db-catalog-price'>{html.escape(price)}</span></div>",
                unsafe_allow_html=True,
            )
            if key:
                if st.button("View product", icon=":material/arrow_forward:", key=key, width="stretch"):
                    if key == "catalog_classic":
                        st.query_params["page"] = "product"
                        st.query_params["product"] = "classic-cold-brew"
                    elif key == "catalog_beans":
                        st.query_params["page"] = "product"
                        st.query_params["product"] = "coffee-beans"
                    else:
                        st.query_params["page"] = "product"
                        st.query_params["product"] = "instant-coffee"
                    st.rerun()
                if key in {"catalog_classic", "catalog_beans", "catalog_instant"}:
                    slug = {
                        "catalog_classic": "classic-cold-brew",
                        "catalog_beans": "coffee-beans",
                        "catalog_instant": "instant-coffee",
                    }[key]
                    if st.button("Add to cart", icon=":material/add_shopping_cart:", key=f"add_{slug}", width="stretch"):
                        try:
                            cart = add_item(_active_session_id(), slug, 1)
                            st.session_state["shop_cart_count"] = cart["quantity"]
                            st.toast(f"{title} added to cart.")
                            st.rerun()
                        except Exception as exc:
                            st.error(str(exc))


def _catalog() -> None:
    st.markdown("<div id='shop-brews' class='db-collection-heading'>Shop our brews</div>", unsafe_allow_html=True)
    st.markdown('<div class="db-catalog">', unsafe_allow_html=True)
    columns = st.columns(3, gap="medium")
    with columns[0]:
        _catalog_card(
            "Cold Brew Coffee",
            "Smooth. Bold. Refreshing.",
            "₹299",
            "classic-cold-brew.jpg",
            "catalog_classic",
        )
    with columns[1]:
        _catalog_card(
            "Coffee Beans",
            "Freshly roasted. Naturally rich.",
            "₹499",
            "coffee-beans.jpg",
            "catalog_beans",
        )
    with columns[2]:
        _catalog_card(
            "Instant Coffee",
            "Great taste. In seconds.",
            "₹349",
            "instant-coffee.jpg",
            "catalog_instant",
        )
    st.markdown("</div>", unsafe_allow_html=True)


def _benefits() -> None:
    st.markdown(
        """
        <div class="db-benefits-bar">
            <div class="db-benefit"><svg width="22" height="22" viewBox="0 0 24 24" style="vertical-align:-5px;margin-right:7px"><path fill="#718A4D" d="M20.8 3.2C14.6 3.5 9.4 5.7 6.7 9.3c-2 2.7-1.9 5.8-.5 7.8 2.1-4.6 6.1-8 11.4-9.9-4.4 2.5-7.6 5.8-9.6 10 2.4.8 5.1-.1 7.1-2.5 2.8-3.4 3.9-7.7 5.7-11.5z"/></svg>Freshly brewed</div>
            <div class="db-benefit"><svg width="22" height="22" viewBox="0 0 24 24" style="vertical-align:-5px;margin-right:7px"><ellipse cx="12" cy="12" rx="7" ry="10" fill="#482411" transform="rotate(-28 12 12)"/><path d="M14 4c-4 4-4 10-2 16" fill="none" stroke="#FFF9F0" stroke-width="1.5"/></svg>Quality beans</div>
            <div class="db-benefit"><svg width="24" height="24" viewBox="0 0 24 24" style="vertical-align:-6px;margin-right:7px"><path fill="#482411" d="M3 6h11v9H3zm12 3h3l3 3v3h-6zm-9 7a2 2 0 104 0 2 2 0 00-4 0zm9 0a2 2 0 104 0 2 2 0 00-4 0z"/></svg>Delivered to your door</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def _offer_banner() -> None:
    st.markdown(
        "<div style='height:16px;background:#fffaf2;margin:0 -1.5rem'></div>",
        unsafe_allow_html=True,
    )


def _detail_page(product_slug: str) -> None:
    products = _load_products()
    slug_aliases = {
        "classic": "classic-cold-brew",
        "hazelnut": "hazelnut-cold-brew",
    }
    resolved_slug = slug_aliases.get(product_slug, product_slug)
    product = next((item for item in products if item["slug"] == resolved_slug), products[0])
    if resolved_slug in {"classic-cold-brew", "hazelnut-cold-brew"}:
        selected_variant = st.pills(
            "Cold brew variant",
            options=["Daily Brew Classic Cold Brew", "Daily Brew Hazelnut Cold Brew"],
            default=product["name"],
            selection_mode="single",
            key="shop_detail_variant",
        )
        selected_slug = "hazelnut" if selected_variant == "Daily Brew Hazelnut Cold Brew" else "classic"
        if selected_slug != ("hazelnut" if resolved_slug.endswith("hazelnut-cold-brew") else "classic"):
            st.session_state["shop_view"] = selected_slug
            st.query_params["product"] = selected_slug
            st.rerun()
    if st.button("Back to shop", icon=":material/arrow_back:", key="back_to_shop"):
        st.session_state["shop_view"] = "catalog"
        st.query_params["page"] = "shop"
        st.query_params.pop("product", None)
        st.rerun()

    gallery, info = st.columns([1.05, 0.95], gap="large")
    with gallery:
        image = product["images"][0]
        st.image(str(PROJECT_ROOT / image), caption=f"{product['name']} - {product['pack']}", width="stretch")
    with info:
        st.markdown(f"#### {product['category']}")
        st.markdown(f"# {product['name']}")
        st.write(product["description"])
        st.markdown(f"### ₹{product['price']:,}")
        st.caption(f"MRP ₹{product['mrp']:,} · {product['discount']}% off")
        quantity = st.number_input("Quantity", 1, 10, 1, key=f"quantity_{product_slug}")
        actions = st.columns(2)
        with actions[0]:
            if st.button("Add to cart", icon=":material/add_shopping_cart:", key=f"add_{product_slug}", width="stretch"):
                cart = add_item(_active_session_id(), resolved_slug, quantity)
                st.session_state["shop_cart_count"] = cart["quantity"]
                st.toast(f"Added {quantity} item(s) to your cart.")
                st.rerun()
        with actions[1]:
            if st.button("Buy now", icon=":material/bolt:", key=f"buy_{product_slug}", width="stretch"):
                cart = add_item(_active_session_id(), resolved_slug, quantity)
                st.session_state["shop_cart_count"] = cart["quantity"]
                st.query_params["page"] = "checkout"
                st.rerun()

    st.markdown("## Why you'll love it")
    benefit_columns = st.columns(3)
    for column, benefit in zip(benefit_columns, product["benefits"]):
        with column:
            st.info(benefit)
    st.markdown("## Ingredients")
    st.write(product["ingredients"])
    st.markdown("## How to serve")
    for suggestion in product["servingSuggestions"]:
        st.write(f"- {suggestion}")
    st.markdown("## Frequently asked questions")
    for faq in product["faqs"]:
        with st.expander(faq["question"], expanded=False):
            st.write(faq["answer"])
    st.markdown("## Customer reviews")
    st.caption("Demo reviews - not verified customer testimonials.")
    for review in product["reviews"]:
        st.write(f"**{review['name']}** · {'★' * review['rating']}")
        st.caption(review["date"])
        st.write(review["text"])


def _cart_page() -> None:
    with st.container(key="customer_cart_page"):
        if st.button("Continue shopping", icon=":material/arrow_back:", key="cart_back"):
            st.query_params["page"] = "shop"
            st.rerun()

        st.markdown("# Your cart")
        cart = get_cart(_active_session_id())
        if not cart["items"]:
            with st.container(border=True, key="empty_cart_state"):
                st.markdown("### Your next favourite brew is waiting.")
                st.caption("Browse the Daily Brew collection and add something you love.")
                if st.button(
                    "Continue shopping",
                    type="primary",
                    key="cart_continue_empty",
                    width="stretch",
                ):
                    st.query_params["page"] = "shop"
                    st.rerun()
            return

        st.caption(
            f"{cart['quantity']} item(s) in your cart. "
            "Adjust quantities or remove products before checkout."
        )
        items_column, summary_column = st.columns([1.7, 1], gap="large")
        with items_column:
            for item in cart["items"]:
                item_key = str(item["slug"]).replace("-", "_")
                quantity = int(item["quantity"])
                with st.container(
                    border=True,
                    key=f"cart_item_{item_key}",
                ):
                    image_column, details_column = st.columns(
                        [0.8, 3.2],
                        gap="medium",
                        vertical_alignment="center",
                    )
                    with image_column:
                        st.image(
                            str(PROJECT_ROOT / str(item["image_path"])),
                            width=92,
                            alt=f"{item['name']} product thumbnail",
                        )
                    with details_column:
                        st.markdown(f"### {html.escape(str(item['name']))}")
                        st.caption(f"₹{float(item['price']):,.0f} each")
                        with st.container(
                            horizontal=True,
                            vertical_alignment="center",
                            key=f"cart_actions_{item_key}",
                        ):
                            if st.button(
                                "",
                                icon=":material/remove:",
                                key=f"cart_quantity_minus_{item_key}",
                                help="Decrease quantity",
                                disabled=quantity <= 1,
                            ):
                                cart = set_quantity(
                                    _active_session_id(),
                                    str(item["slug"]),
                                    quantity - 1,
                                )
                                st.session_state["shop_cart_count"] = cart["quantity"]
                                st.rerun()
                            st.markdown(
                                f'<span class="db-cart-quantity">{quantity}</span>',
                                unsafe_allow_html=True,
                            )
                            if st.button(
                                "",
                                icon=":material/add:",
                                key=f"cart_quantity_plus_{item_key}",
                                help="Increase quantity",
                                disabled=quantity >= 10,
                            ):
                                cart = set_quantity(
                                    _active_session_id(),
                                    str(item["slug"]),
                                    quantity + 1,
                                )
                                st.session_state["shop_cart_count"] = cart["quantity"]
                                st.rerun()
                            st.markdown(
                                (
                                    '<span class="db-cart-line-total">'
                                    f"₹{float(item['price']) * quantity:,.0f}"
                                    "</span>"
                                ),
                                unsafe_allow_html=True,
                            )
                            if st.button(
                                "Remove",
                                icon=":material/delete_outline:",
                                key=f"remove_{item_key}",
                                help=f"Remove {item['name']} from your cart",
                            ):
                                cart = remove_item(
                                    _active_session_id(),
                                    str(item["slug"]),
                                )
                                st.session_state["shop_cart_count"] = cart["quantity"]
                                st.rerun()

        with summary_column:
            with st.container(border=True, key="cart_summary_card"):
                st.markdown("### Order summary")
                _render_order_totals(cart)
                st.caption("Delivery is calculated from your order total.")
                if st.button(
                    "Proceed to Checkout",
                    type="primary",
                    width="stretch",
                    key="proceed_checkout",
                ):
                    st.query_params["page"] = "checkout"
                    st.rerun()


def _render_order_totals(cart: dict[str, Any]) -> None:
    rows = (
        ("Subtotal", cart["subtotal"]),
        ("Discount", cart["discount"]),
        ("Delivery", cart["delivery_fee"]),
    )
    markup = "".join(
        (
            '<div class="db-order-total-row">'
            f"<span>{label}</span><strong>₹{float(amount):,.0f}</strong></div>"
        )
        for label, amount in rows
    )
    markup += (
        '<div class="db-order-grand-total">'
        f"<span>Total</span><strong>₹{float(cart['total']):,.0f}</strong></div>"
    )
    st.markdown(markup, unsafe_allow_html=True)


def _category_page(category: str) -> None:
    if st.button("Back to shop", icon=":material/arrow_back:", key="category_back"):
        st.query_params["page"] = "shop"
        st.rerun()
    labels = {
        "coffee-beans": ("Coffee Beans", "Freshly roasted. Naturally rich."),
        "instant-coffee": ("Instant Coffee", "Great taste. In seconds."),
    }
    title, subtitle = labels.get(category, ("Daily Brew collection", "Premium coffee."))
    st.markdown(f"# {title}")
    st.write(subtitle)
    st.info("This category is available in the Daily Brew storefront. Product detail content is also available from the main storefront.")


def _story_page() -> None:
    if st.button("Back to shop", icon=":material/arrow_back:", key="story_back"):
        st.query_params["page"] = "shop"
        st.rerun()
    st.markdown(
        """
        <section style="max-width:1040px;margin:0 auto;padding:54px 24px 72px;">
          <p style="text-align:center;color:#718A4D;font-weight:700;letter-spacing:.14em;text-transform:uppercase;">Our Story</p>
          <h1 style="text-align:center;color:#482411;font-family:Georgia,serif;font-size:3rem;margin:8px 0 28px;">Every great day deserves a better brew.</h1>
          <div style="display:grid;grid-template-columns:1fr 1fr;gap:36px;align-items:center;">
            <div>
              <p style="color:#72513B;font-size:1.02rem;line-height:1.8;">Daily Brew was created around a simple idea: great coffee should be part of everyday life, not just an occasional luxury.</p>
              <p style="color:#72513B;font-size:1.02rem;line-height:1.8;">We believe that every cup begins with quality ingredients, careful preparation and a genuine love for coffee.</p>
            </div>
            <img src="/app/static/images/hero-coffee.jpg" alt="Warm coffee served in natural light" style="width:100%;height:320px;object-fit:cover;border-radius:18px;border:1px solid #E6D7C3;">
          </div>
          <div style="display:grid;grid-template-columns:repeat(3,1fr);gap:18px;margin-top:38px;">
            <div style="background:#FFF9F0;border:1px solid #E6D7C3;border-radius:14px;padding:22px;"><h3 style="color:#482411;">Our philosophy</h3><p style="color:#72513B;">Everyday coffee should feel thoughtful, approachable and full of flavour.</p></div>
            <div style="background:#FFF9F0;border:1px solid #E6D7C3;border-radius:14px;padding:22px;"><h3 style="color:#482411;">Our coffee range</h3><p style="color:#72513B;">Refreshing cold brews, freshly roasted beans and convenient instant coffee.</p></div>
            <div style="background:#FFF9F0;border:1px solid #E6D7C3;border-radius:14px;padding:22px;"><h3 style="color:#482411;">Our promise</h3><p style="color:#72513B;">Small-batch thinking. Thoughtful choices. Big flavour.</p></div>
          </div>
        </section>
        """,
        unsafe_allow_html=True,
    )
    actions = st.columns(3)
    with actions[0]:
        if st.button("Explore our coffee", key="story_explore", width="stretch"):
            st.query_params["page"] = "shop"
            st.rerun()
    with actions[1]:
        if st.button("Shop cold brew", key="story_cold_brew", width="stretch"):
            st.query_params["page"] = "product"
            st.query_params["product"] = "classic-cold-brew"
            st.rerun()
    with actions[2]:
        if st.button("Contact us", key="story_contact", width="stretch"):
            st.query_params["page"] = "order-tracking"
            st.rerun()


def _checkout_page(
    current_user: dict[str, Any] | None,
    *,
    admin_preview: bool = False,
) -> None:
    if st.button("Back to cart", icon=":material/arrow_back:", key="checkout_back"):
        st.query_params["page"] = "cart"
        st.rerun()

    if admin_preview:
        st.info("Preview only: sign in with a customer account to place an order.")
        return
    if current_user is None or current_user.get("role") != "customer":
        st.error("Sign in with a customer account before checking out.")
        return

    st.session_state.setdefault("checkout_full_name", current_user["display_name"])
    st.session_state.setdefault("checkout_email", current_user["email"])
    cart = get_cart(_active_session_id())
    if not cart["items"]:
        st.info("Your cart is empty.")
        if st.button("Continue shopping", key="checkout_empty", width="content"):
            st.query_params["page"] = "shop"
            st.rerun()
        return

    with st.container(key="customer_checkout_page"):
        st.markdown("# Checkout")
        form_column, summary_column = st.columns([1.3, 0.9], gap="large")
        with form_column:
            with st.container(border=True, key="checkout_delivery_card"):
                st.markdown("### Delivery details")
                st.caption("Where should we send your Daily Brew order?")
                name_column, email_column = st.columns(2, gap="medium")
                with name_column:
                    full_name = st.text_input(
                        "Full name",
                        key="checkout_full_name",
                        max_chars=100,
                    )
                with email_column:
                    email = st.text_input(
                        "Email",
                        key="checkout_email",
                        disabled=True,
                    )
                mobile = st.text_input(
                    "Mobile number",
                    key="checkout_mobile",
                    max_chars=16,
                    placeholder="10-digit mobile number",
                )
                address_line = st.text_input(
                    "House / building details",
                    key="checkout_address",
                    max_chars=160,
                )
                locality = st.text_input(
                    "Street / locality (optional)",
                    key="checkout_locality",
                    max_chars=120,
                )
                city_column, state_column, pincode_column = st.columns(
                    [1, 1, 0.8],
                    gap="medium",
                )
                with city_column:
                    city = st.text_input("City", key="checkout_city", max_chars=80)
                with state_column:
                    state = st.text_input("State", key="checkout_state", max_chars=80)
                with pincode_column:
                    pincode = st.text_input(
                        "Pincode",
                        key="checkout_pincode",
                        max_chars=6,
                        placeholder="6 digits",
                    )
                payment_method = st.radio(
                    "Payment method",
                    options=["Cash on Delivery", "Demo Online Payment"],
                    key="checkout_payment",
                )
                if payment_method == "Demo Online Payment":
                    st.caption("Simulated payment only. No real payment will be processed.")
                place_order = st.button(
                    "Place Order",
                    type="primary",
                    key="place_demo_order",
                    width="stretch",
                )

        with summary_column:
            with st.container(
                border=True,
                key="checkout_order_summary",
            ):
                st.markdown("### Order summary")
                for item in cart["items"]:
                    item_key = str(item["slug"]).replace("-", "_")
                    with st.container(key=f"checkout_item_{item_key}"):
                        image_column, details_column = st.columns(
                            [0.65, 2.35],
                            gap="small",
                            vertical_alignment="center",
                        )
                        with image_column:
                            st.image(
                                str(PROJECT_ROOT / str(item["image_path"])),
                                width=64,
                                alt=f"{item['name']} product thumbnail",
                            )
                        with details_column:
                            st.markdown(
                                (
                                    '<p class="db-checkout-item-name">'
                                    f"{html.escape(str(item['name']))} "
                                    f"× {int(item['quantity'])}</p>"
                                ),
                                unsafe_allow_html=True,
                            )
                            st.markdown(
                                (
                                    '<span class="db-checkout-item-price">'
                                    f"₹{float(item['price']):,.0f} each"
                                    "</span>"
                                ),
                                unsafe_allow_html=True,
                            )
                            st.caption(
                                f"Line total: "
                                f"₹{float(item['price']) * int(item['quantity']):,.0f}"
                            )
                _render_order_totals(cart)

        if place_order:
            form_data = {
                "full_name": full_name,
                "email": email,
                "mobile": mobile,
                "address_line": address_line,
                "locality": locality,
                "city": city,
                "state": state,
                "pincode": pincode,
            }
            validation_errors = validate_checkout(form_data)
            if validation_errors:
                for error in validation_errors.values():
                    st.error(error)
                return
            try:
                idempotency_key = str(st.session_state.setdefault(
                    "checkout_idempotency_key",
                    uuid.uuid4().hex,
                ))
                confirmation = create_order(
                    _active_session_id(),
                    form_data,
                    "demo" if payment_method == "Demo Online Payment" else "cod",
                    idempotency_key=idempotency_key,
                    authenticated_user_id=int(current_user["user_id"]),
                )
                st.query_params["page"] = "confirmation"
                st.query_params["order"] = str(confirmation["order_id"])
                st.session_state["checkout_idempotency_key"] = None
                st.rerun()
            except CheckoutValidationError as exc:
                st.error(str(exc))
            except Exception as exc:
                st.error(f"We could not create the order: {exc}")


def _confirmation_page(
    order_id: str,
    current_user: dict[str, Any] | None,
) -> None:
    if current_user is None or current_user.get("role") != "customer":
        st.error("Sign in with the customer account that placed this order.")
        return
    try:
        confirmation = get_customer_order_confirmation(
            int(current_user["user_id"]), order_id
        )
    except KeyError:
        st.error("The order confirmation could not be found.")
        if st.button("Continue shopping", key="confirmation_missing"):
            st.query_params["page"] = "shop"
            st.rerun()
        return
    except AuthorizationError:
        st.error("You are not allowed to view this order.")
        return
    st.markdown("# Thank you for your order!")
    st.success(f"Order {confirmation['order_id']} has been created.")
    st.markdown(f"**Customer:** {confirmation.get('full_name', '')}")
    st.markdown(f"**Payment:** {confirmation.get('payment_method', '')}")
    st.markdown(f"**Status:** {confirmation.get('status', 'packed')}")
    st.markdown(f"**Order date:** {confirmation.get('created_at', '')}")
    st.markdown("## Purchased items")
    for item in confirmation["items_detail"]:
        st.markdown(f"- {item['name']} × {item['quantity']} — ₹{item['subtotal']:,.0f}")
    st.markdown(f"# Total: ₹{float(confirmation['total']):,.0f}")
    st.write(confirmation["estimated_delivery"])
    if st.button("Continue shopping", key="confirmation_continue", width="stretch"):
        st.query_params["page"] = "shop"
        st.query_params.pop("order", None)
        st.rerun()


def _order_tracking_page(current_user: dict[str, Any] | None) -> None:
    if st.button("Back to shop", icon=":material/arrow_back:", key="tracking_back"):
        st.query_params["page"] = "shop"
        st.rerun()
    st.markdown("# Track your order")
    if current_user is None or current_user.get("role") != "customer":
        st.error("Sign in to see orders placed by your account.")
        return

    orders = get_customer_orders(int(current_user["user_id"]))
    if not orders:
        st.info("No orders are linked to this customer account yet.")
        return

    order_labels = {
        f"{order['order_id']} · {str(order['status']).title()} · {order['created_at']}": order
        for order in orders
    }
    selected_label = st.selectbox(
        "Your orders",
        options=list(order_labels.keys()),
        key="customer_order_selection",
    )
    selected = order_labels[selected_label]
    with st.container(border=True):
        st.markdown(f"### {selected['order_id']}")
        st.markdown(f"Status: **{str(selected['status']).title()}**")
        st.markdown(f"Items: {selected['items']}")
        st.markdown(f"Total: ₹{float(selected['total']):,.0f}")
        if selected.get("awb"):
            st.markdown(f"Courier: {selected['courier']} · AWB: {selected['awb']}")


def _footer() -> None:
    st.markdown(
        """
        <footer class="db-footer">
            <div><h3>☕ Daily Brew</h3><p style="font-size:.86rem">Premium coffee, crafted for every sip.</p></div>
            <div><h3>Shop</h3><a href="?page=product&product=classic-cold-brew">Cold Brew</a><a href="?page=category&category=coffee-beans">Coffee Beans</a><a href="?page=category&category=instant-coffee">Instant Coffee</a></div>
            <div><h3>Customer support</h3><a href="?page=cart">Cart</a><a href="?page=order-tracking">Track an order</a><a href="?page=customer-support">Contact support</a><a href="?page=story">Our story</a></div>
            <div><h3>Legal</h3><a href="?page=privacy">Privacy policy</a><a href="?page=terms">Terms and conditions</a><p style="font-size:.78rem">Demo contact: support@dailybrew.example</p></div>
        </footer>
        """,
        unsafe_allow_html=True,
    )


def _customer_support_page() -> None:
    st.markdown("# Customer support")
    st.write(
        "Brew Buddy can help with Daily Brew products, brewing, storage, and "
        "order-support guidance. It uses the existing local knowledge base and "
        "does not access live courier tracking."
    )
    actions = st.columns(2)
    with actions[0]:
        if st.button("Track an order", icon=":material/local_shipping:", key="support_track_order"):
            st.query_params["page"] = "order-tracking"
            st.rerun()
    with actions[1]:
        st.info("Open the floating Brew Buddy button for product and support guidance.")


def _floating_brew_buddy() -> None:
    st.session_state.setdefault("brew_buddy_storefront_messages", [])
    with st.popover(
        "",
        icon=":material/coffee:",
        help="Open Brew Buddy",
        key="brew_buddy_widget",
    ):
        st.markdown("### Brew Buddy")
        st.caption("Daily Brew assistant · offline mock mode")
        for message in st.session_state["brew_buddy_storefront_messages"][-8:]:
            with st.chat_message(message["role"]):
                st.write(message["content"])
        prompt = st.chat_input("Ask Brew Buddy", key="storefront_chat_input")
        if prompt and prompt.strip():
            clean = prompt.strip()
            st.session_state["brew_buddy_storefront_messages"].append(
                {"role": "user", "content": clean}
            )
            try:
                provider = create_provider(provider_name="mock")
                result = brew_buddy_answer(
                    clean,
                    provider=provider,
                    history=st.session_state["brew_buddy_storefront_messages"][:-1],
                )
                answer = result["answer"]
            except Exception:
                answer = "I couldn't process that question right now. Please contact Daily Brew support."
            st.session_state["brew_buddy_storefront_messages"].append(
                {"role": "assistant", "content": answer, "topic": ""}
            )
            st.rerun()


def render_shop_page(
    current_user: dict[str, Any] | None = None,
    *,
    admin_preview: bool = False,
) -> None:
    """Render the shared storefront in customer mode or inside the admin shell."""
    st.session_state["shop_admin_preview"] = admin_preview
    st.session_state["authenticated_user"] = current_user
    _shop_css(admin_preview=admin_preview)
    st.session_state.setdefault("shop_cart_count", 0)
    st.session_state.setdefault("shop_view", "catalog")
    if admin_preview:
        st.markdown(
            "<div style='margin:0 0 .75rem;padding:.55rem .8rem;border:1px solid #d6b69b;"
            "border-radius:8px;background:#fff9f0;color:#482411;font-weight:700;"
            "letter-spacing:.04em;'>ADMIN PREVIEW — CUSTOMER STOREFRONT</div>",
            unsafe_allow_html=True,
        )
    session_id = _session_id(current_user, admin_preview=admin_preview)
    cart = get_cart(session_id)
    st.session_state["shop_cart_count"] = cart["quantity"]
    _header(cart["quantity"], current_user, admin_preview=admin_preview)

    route_page = str(st.query_params.get("page", "")).lower()
    route_product = str(st.query_params.get("product", "")).lower()
    route_category = str(st.query_params.get("category", "")).lower()

    if route_page == "product" and route_product in {
        "classic", "classic-cold-brew", "hazelnut", "hazelnut-cold-brew",
        "coffee-beans", "instant-coffee"
    }:
        st.session_state["shop_view"] = (
            "hazelnut"
            if route_product in {"hazelnut", "hazelnut-cold-brew"}
            else "classic"
            if route_product in {"classic", "classic-cold-brew"}
            else route_product
        )
        _detail_page(st.session_state["shop_view"])
    elif route_page == "cart":
        st.session_state["shop_view"] = "cart"
        _cart_page()
    elif route_page == "category":
        st.session_state["shop_view"] = "category"
        _category_page(route_category)
    elif route_page == "story":
        st.session_state["shop_view"] = "story"
        _story_page()
    elif route_page == "checkout":
        _checkout_page(current_user, admin_preview=admin_preview)
    elif route_page == "confirmation":
        order_id = str(st.query_params.get("order", "")).strip()
        if admin_preview:
            st.info("Order confirmations are available only to the customer who placed the order.")
        else:
            _confirmation_page(order_id, current_user)
    elif route_page == "order-tracking":
        if admin_preview:
            st.info("Customer order tracking is not available in the admin storefront preview.")
        else:
            _order_tracking_page(current_user)
    elif route_page == "customer-support":
        _customer_support_page()
    elif route_page in {"privacy", "terms"}:
        st.markdown("# Privacy policy" if route_page == "privacy" else "# Terms and conditions")
        st.write("This is a demo Daily Brew e-commerce experience. No real payments are processed.")
        if st.button("Back to shop", key=f"{route_page}_back"):
            st.query_params["page"] = "shop"
            st.rerun()
    else:
        st.session_state["shop_view"] = "catalog"
        _hero()
        _offer_banner()
        _catalog()
        _benefits()

    if route_page not in {"checkout", "confirmation"}:
        _footer()
    if route_page not in {"cart", "checkout"}:
        _floating_brew_buddy()
