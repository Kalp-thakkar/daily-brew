"""Reusable, XSS-safe SaaS UI components and real-data SVG charts."""

from __future__ import annotations

import html
from datetime import datetime
from typing import Any, Callable

import streamlit as st

NAV_ITEMS = [
    "Dashboard",
    "Brew Buddy AI",
    "Order Search",
    "Open Tickets",
    "Delayed Shipments",
    "Multiple Open Tickets",
    "Orders & Tickets",
    "Shop Preview",
]

STATUS_BADGE_MAP = {
    "packed": "badge-packed",
    "shipped": "badge-shipped",
    "delivered": "badge-delivered",
    "returned": "badge-returned",
    "open": "badge-open",
    "closed": "badge-closed",
    "no_order_found": "badge-returned",
}


def render_status_badge(status: str) -> str:
    """Return an HTML status pill safely escaped."""
    clean = str(status or "").strip()
    css_cls = STATUS_BADGE_MAP.get(clean.lower(), "badge-packed")
    label = clean.replace("_", " ") if clean else "unknown"
    return f"<span class='db-badge {css_cls}'>{html.escape(label)}</span>"


def render_sidebar(
    active_page: str,
    metrics: dict[str, int] | None = None,
    *,
    account_email: str = "",
    on_logout: Callable[[], None] | None = None,
) -> str:
    """Render branded Daily Brew sidebar navigation and return selected page name."""
    with st.sidebar:
        st.markdown(
            """
            <div class="db-sidebar-brand">
                <div class="db-brand-title">☕ Daily Brew</div>
                <div class="db-brand-sub">Support Operations</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.markdown(
            "<div style='padding:.55rem .65rem;margin-bottom:.75rem;border-radius:8px;"
            "background:rgba(255,255,255,.07);font-size:.78rem;'>"
            "<strong>Administrator</strong><br>"
            f"{html.escape(account_email)}</div>",
            unsafe_allow_html=True,
        )

        idx = NAV_ITEMS.index(active_page) if active_page in NAV_ITEMS else 0
        selected = st.radio(
            "Navigation",
            options=NAV_ITEMS,
            index=idx,
            key="nav_radio",
        )

        if metrics is not None:
            st.markdown(
                f"""
                <div style="margin-top:1.1rem;padding:0.75rem;border-radius:8px;
                            background:rgba(255,255,255,0.06);font-size:0.78rem;line-height:1.6;">
                    <div style="color:#D7C6B3;font-weight:600;margin-bottom:0.25rem;">Live Queue</div>
                    <div>Open Tickets: <strong>{metrics.get('open_tickets', 0)}</strong></div>
                    <div>Delayed (&gt;7d): <strong>{metrics.get('delayed_shipments', 0)}</strong></div>
                    <div>Repeat Customers: <strong>{metrics.get('multiple_open_ticket_customers', 0)}</strong></div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        if on_logout is not None:
            st.button(
                "Log out",
                icon=":material/logout:",
                key="admin_logout",
                width="stretch",
                on_click=on_logout,
            )

        st.markdown(
            """
            <div class="db-sidebar-footer">
                <div><strong>Daily Brew Support v2.1</strong></div>
                <div>SQLite Primary Store · Local Ops</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    return selected


def render_top_header(title: str, description: str) -> None:
    """Render a consistent top SaaS header with page title, date, and Support Agent badge."""
    today_label = datetime.now().strftime("%d %b %Y")
    st.markdown(
        f"""
        <div class="db-top-header">
            <div>
                <h1 class="db-page-title">{html.escape(title)}</h1>
                <p class="db-page-desc">{html.escape(description)}</p>
            </div>
            <div class="db-header-meta">
                <span class="db-date-pill">📅 {html.escape(today_label)}</span>
                <span class="db-agent-pill">
                    <span class="db-agent-avatar">SA</span>
                    Support Agent
                </span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_kpi_card(
    label: str,
    value: int | str,
    icon: str,
    subtitle: str,
    tone: str = "default",
) -> None:
    """Render a clean KPI card without fake trend percentages."""
    tone_class = {
        "warn": "kpi-warn",
        "alert": "kpi-alert",
        "ok": "kpi-ok",
    }.get(tone, "")
    st.markdown(
        f"""
        <div class="db-kpi-card {tone_class}">
            <div class="db-kpi-head">
                <span>{html.escape(label)}</span>
                <span>{html.escape(icon)}</span>
            </div>
            <div class="db-kpi-value">{html.escape(str(value))}</div>
            <div class="db-kpi-sub">{html.escape(subtitle)}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_table(
    rows: list[dict[str, Any]],
    *,
    badge_columns: set[str] | None = None,
    raw_html_columns: set[str] | None = None,
    max_height_px: int = 420,
) -> None:
    """Render an escaped, responsive HTML table without pandas/numpy dependencies."""
    if not rows:
        return
    badge_cols = badge_columns or set()
    raw_cols = raw_html_columns or set()
    headers = list(rows[0].keys())

    head_html = "".join(f"<th>{html.escape(str(h))}</th>" for h in headers)
    body_rows: list[str] = []
    for row in rows:
        cells: list[str] = []
        for h in headers:
            val = row.get(h, "")
            if h in raw_cols:
                cell_content = str(val)
            elif h in badge_cols:
                cell_content = render_status_badge(str(val))
            else:
                cell_content = html.escape(str(val))
            cells.append(f"<td>{cell_content}</td>")
        body_rows.append(f"<tr>{''.join(cells)}</tr>")

    st.markdown(
        f"<div class='db-table-wrap' style='max-height:{max_height_px}px;'>"
        f"<table class='db-table'><thead><tr>{head_html}</tr></thead>"
        f"<tbody>{''.join(body_rows)}</tbody></table></div>",
        unsafe_allow_html=True,
    )


def render_orders_status_chart(status_counts: list[dict[str, Any]]) -> None:
    """Render a clean horizontal bar chart of SQLite order counts by status."""
    color_map = {
        "delivered": "#24865B",
        "shipped": "#A56B43",
        "packed": "#D99A35",
        "returned": "#C94C4C",
    }
    total = sum(int(item["count"]) for item in status_counts) or 1
    bars_html: list[str] = []
    for item in status_counts:
        status = str(item["status"])
        count = int(item["count"])
        pct = round((count / total) * 100, 1)
        color = color_map.get(status.lower(), "#2D211B")
        bars_html.append(
            f"<div style='margin-bottom:0.75rem;'>"
            f"<div style='display:flex;justify-content:space-between;font-size:0.83rem;margin-bottom:0.25rem;'>"
            f"<span style='font-weight:600;text-transform:capitalize;color:#2D211B;'>{html.escape(status)}</span>"
            f"<span style='color:#6B625B;'><strong>{count}</strong> ({pct}%)</span>"
            f"</div>"
            f"<div style='background:#F2ECE4;border-radius:999px;height:10px;overflow:hidden;'>"
            f"<div style='width:{pct}%;background:{color};height:100%;border-radius:999px;'></div>"
            f"</div></div>"
        )
    st.markdown(
        "<div class='db-card'>"
        "<div class='db-card-title'>Orders by Status (Live SQLite)</div>"
        + "".join(bars_html)
        + "</div>",
        unsafe_allow_html=True,
    )


def render_tickets_status_chart(ticket_counts: list[dict[str, Any]]) -> None:
    """Render an Open vs. Closed ticket breakdown card from SQLite."""
    counts_map = {str(r["status"]).lower(): int(r["count"]) for r in ticket_counts}
    open_cnt = counts_map.get("open", 0)
    closed_cnt = counts_map.get("closed", 0)
    total = open_cnt + closed_cnt or 1
    open_pct = round((open_cnt / total) * 100, 1)
    closed_pct = round((closed_cnt / total) * 100, 1)

    st.markdown(
        f"""
        <div class="db-card">
            <div class="db-card-title">Open vs. Closed Tickets (Live SQLite)</div>
            <div style="display:flex;height:14px;border-radius:999px;overflow:hidden;background:#EFE8DE;margin:0.65rem 0 1rem 0;">
                <div style="width:{open_pct}%;background:#D99A35;" title="Open: {open_cnt}"></div>
                <div style="width:{closed_pct}%;background:#24865B;" title="Closed: {closed_cnt}"></div>
            </div>
            <div style="display:flex;justify-content:space-between;gap:1rem;font-size:0.84rem;">
                <div>
                    <span style="display:inline-block;width:10px;height:10px;border-radius:50%;background:#D99A35;margin-right:6px;"></span>
                    Open Tickets: <strong>{open_cnt}</strong> ({open_pct}%)
                </div>
                <div>
                    <span style="display:inline-block;width:10px;height:10px;border-radius:50%;background:#24865B;margin-right:6px;"></span>
                    Closed Tickets: <strong>{closed_cnt}</strong> ({closed_pct}%)
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_orders_over_time_chart(daily_counts: list[dict[str, Any]]) -> None:
    """Render an accessible responsive SVG column chart of daily order volume."""
    if not daily_counts:
        st.info("No order date series available.")
        return

    width = 760
    height = 190
    pad_left, pad_right, pad_top, pad_bottom = 36, 14, 18, 28
    plot_w = width - pad_left - pad_right
    plot_h = height - pad_top - pad_bottom

    max_count = max(int(d["count"]) for d in daily_counts) or 1
    n = len(daily_counts)
    step = plot_w / max(1, n)
    bar_w = max(3.0, step * 0.68)

    bars: list[str] = []
    for idx, point in enumerate(daily_counts):
        cnt = int(point["count"])
        dt_str = str(point["order_date"])
        bar_h = (cnt / max_count) * plot_h
        x = pad_left + idx * step + (step - bar_w) / 2
        y = pad_top + plot_h - bar_h
        bars.append(
            f"<rect x='{x:.1f}' y='{y:.1f}' width='{bar_w:.1f}' height='{bar_h:.1f}' "
            f"rx='2' fill='#A56B43'><title>{html.escape(dt_str)}: {cnt} order(s)</title></rect>"
        )

    first_date = html.escape(str(daily_counts[0]["order_date"]))
    last_date = html.escape(str(daily_counts[-1]["order_date"]))
    mid_date = html.escape(str(daily_counts[n // 2]["order_date"]))
    total_orders = sum(int(d["count"]) for d in daily_counts)

    svg = (
        f"<svg viewBox='0 0 {width} {height}' style='width:100%;height:auto;display:block;' "
        f"role='img' aria-label='Daily Brew orders over time'>"
        f"<line x1='{pad_left}' y1='{pad_top + plot_h}' x2='{width - pad_right}' y2='{pad_top + plot_h}' stroke='#D8CFC4' stroke-width='1'/>"
        f"<line x1='{pad_left}' y1='{pad_top}' x2='{pad_left}' y2='{pad_top + plot_h}' stroke='#D8CFC4' stroke-width='1'/>"
        f"<text x='{pad_left - 6}' y='{pad_top + 6}' text-anchor='end' font-size='11' fill='#6B625B'>{max_count}</text>"
        f"<text x='{pad_left - 6}' y='{pad_top + plot_h}' text-anchor='end' font-size='11' fill='#6B625B'>0</text>"
        + "".join(bars)
        + f"<text x='{pad_left}' y='{height - 6}' text-anchor='start' font-size='11' fill='#6B625B'>{first_date}</text>"
        + f"<text x='{pad_left + plot_w / 2:.1f}' y='{height - 6}' text-anchor='middle' font-size='11' fill='#6B625B'>{mid_date}</text>"
        + f"<text x='{width - pad_right}' y='{height - 6}' text-anchor='end' font-size='11' fill='#6B625B'>{last_date}</text>"
        + "</svg>"
    )

    st.markdown(
        f"<div class='db-card'>"
        f"<div style='display:flex;justify-content:space-between;align-items:center;margin-bottom:0.4rem;'>"
        f"<div class='db-card-title' style='margin:0;'>Orders Over Time ({total_orders} total across {n} active days)</div>"
        f"<span style='font-size:0.78rem;color:#6B625B;'>Peak daily volume: {max_count}</span>"
        f"</div>"
        f"{svg}</div>",
        unsafe_allow_html=True,
    )
