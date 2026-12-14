"""Brand CSS theme for Daily Brew Support Operations (coffee-roast SaaS palette)."""

from __future__ import annotations

import streamlit as st

PALETTE = {
    "coffee_dark": "#2D211B",
    "warm_cream": "#F8F5F0",
    "soft_beige": "#EAE1D5",
    "coffee_accent": "#A56B43",
    "charcoal": "#38332F",
    "success": "#24865B",
    "warning": "#D99A35",
    "error": "#C94C4C",
    "white": "#FFFFFF",
}


def inject_theme_css() -> None:
    """Inject custom SaaS styling using the Daily Brew brand palette and Inter typography."""
    st.markdown(
        """
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

        :root {
            --db-coffee-dark: #2D211B;
            --db-warm-cream: #F8F5F0;
            --db-soft-beige: #EAE1D5;
            --db-coffee-accent: #A56B43;
            --db-charcoal: #38332F;
            --db-success: #24865B;
            --db-warning: #D99A35;
            --db-error: #C94C4C;
            --db-white: #FFFFFF;
        }

        html, body, [class*="css"] {
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            color: var(--db-charcoal);
        }

        .stApp {
            background-color: var(--db-warm-cream);
        }

        .main .block-container {
            padding-top: 1.4rem;
            padding-bottom: 2.2rem;
            padding-left: 2rem;
            padding-right: 2rem;
            max-width: 1360px;
        }

        /* Sidebar Shell */
        [data-testid="stSidebar"] {
            background-color: var(--db-coffee-dark);
            border-right: 1px solid rgba(234, 225, 213, 0.14);
        }

        [data-testid="stSidebar"] * {
            color: #F8F5F0;
        }

        [data-testid="stSidebar"] .stRadio > label {
            display: none;
        }

        [data-testid="stSidebar"] div[role="radiogroup"] {
            gap: 0.3rem;
        }

        [data-testid="stSidebar"] div[role="radiogroup"] > label {
            background: transparent;
            border: 1px solid transparent;
            border-radius: 8px;
            padding: 0.55rem 0.75rem;
            margin: 0;
            transition: background-color 0.15s ease, border-color 0.15s ease;
            cursor: pointer;
        }

        [data-testid="stSidebar"] div[role="radiogroup"] > label:hover {
            background-color: rgba(165, 107, 67, 0.22);
        }

        [data-testid="stSidebar"] div[role="radiogroup"] > label[data-checked="true"],
        [data-testid="stSidebar"] div[role="radiogroup"] > label:has(input:checked) {
            background-color: var(--db-coffee-accent);
            border-color: rgba(255, 255, 255, 0.18);
            font-weight: 600;
        }

        /* Hide default Streamlit radio circles inside sidebar nav */
        [data-testid="stSidebar"] div[role="radiogroup"] > label > div:first-child {
            display: none;
        }

        [data-testid="stSidebar"] .stButton > button {
            background: #A65D30;
            border: 1px solid rgba(255, 255, 255, 0.18);
            color: #FFF9F0;
        }
        [data-testid="stSidebar"] .stButton > button:hover {
            background: #8F4D28;
            border-color: rgba(255, 255, 255, 0.32);
            color: #FFF9F0;
        }
        [data-testid="stSidebar"] .stButton > button p {
            color: #FFF9F0;
        }

        /* Brand Logo & Sidebar Footer */
        .db-sidebar-brand {
            padding: 0.4rem 0.2rem 1rem 0.2rem;
            border-bottom: 1px solid rgba(234, 225, 213, 0.18);
            margin-bottom: 0.9rem;
        }
        .db-brand-title {
            font-size: 1.25rem;
            font-weight: 700;
            color: #FFFFFF;
            letter-spacing: -0.01em;
            display: flex;
            align-items: center;
            gap: 0.5rem;
        }
        .db-brand-sub {
            font-size: 0.76rem;
            text-transform: uppercase;
            letter-spacing: 0.08em;
            color: #D7C6B3;
            margin-top: 0.2rem;
        }
        .db-sidebar-footer {
            margin-top: 2rem;
            padding-top: 0.9rem;
            border-top: 1px solid rgba(234, 225, 213, 0.18);
            font-size: 0.76rem;
            color: #D7C6B3;
            line-height: 1.5;
        }

        /* Top Header */
        .db-top-header {
            background: var(--db-white);
            border: 1px solid var(--db-soft-beige);
            border-radius: 10px;
            padding: 1rem 1.35rem;
            margin-bottom: 1.2rem;
            display: flex;
            justify-content: space-between;
            align-items: center;
            gap: 1rem;
            flex-wrap: wrap;
        }
        .db-page-title {
            font-size: 1.4rem;
            font-weight: 700;
            color: var(--db-coffee-dark);
            margin: 0;
            line-height: 1.25;
        }
        .db-page-desc {
            font-size: 0.88rem;
            color: #6B625B;
            margin: 0.2rem 0 0 0;
        }
        .db-header-meta {
            display: flex;
            align-items: center;
            gap: 0.85rem;
            flex-wrap: wrap;
        }
        .db-date-pill {
            background: var(--db-warm-cream);
            border: 1px solid var(--db-soft-beige);
            color: var(--db-charcoal);
            padding: 0.35rem 0.7rem;
            border-radius: 6px;
            font-size: 0.8rem;
            font-weight: 500;
        }
        .db-agent-pill {
            display: flex;
            align-items: center;
            gap: 0.5rem;
            background: var(--db-soft-beige);
            padding: 0.3rem 0.75rem 0.3rem 0.35rem;
            border-radius: 999px;
            font-size: 0.82rem;
            font-weight: 600;
            color: var(--db-coffee-dark);
        }
        .db-agent-avatar {
            width: 26px;
            height: 26px;
            border-radius: 999px;
            background: var(--db-coffee-dark);
            color: var(--db-white);
            display: inline-flex;
            align-items: center;
            justify-content: center;
            font-size: 0.72rem;
            font-weight: 700;
        }

        /* KPI Metric Cards */
        .db-kpi-card {
            background: var(--db-white);
            border: 1px solid var(--db-soft-beige);
            border-top: 3px solid var(--db-coffee-accent);
            border-radius: 10px;
            padding: 1rem 1.15rem;
            height: 100%;
        }
        .db-kpi-card.kpi-warn {
            border-top-color: var(--db-warning);
        }
        .db-kpi-card.kpi-alert {
            border-top-color: var(--db-error);
        }
        .db-kpi-card.kpi-ok {
            border-top-color: var(--db-success);
        }
        .db-kpi-head {
            display: flex;
            justify-content: space-between;
            align-items: center;
            font-size: 0.82rem;
            font-weight: 600;
            color: #6B625B;
            margin-bottom: 0.45rem;
        }
        .db-kpi-value {
            font-size: 1.85rem;
            font-weight: 700;
            color: var(--db-coffee-dark);
            line-height: 1.15;
            margin-bottom: 0.35rem;
        }
        .db-kpi-sub {
            font-size: 0.78rem;
            color: #776D66;
        }

        /* Surface Cards */
        .db-card {
            background: var(--db-white);
            border: 1px solid var(--db-soft-beige);
            border-radius: 10px;
            padding: 1.05rem 1.2rem;
            margin-bottom: 1rem;
        }
        .db-card-title {
            font-size: 0.96rem;
            font-weight: 600;
            color: var(--db-coffee-dark);
            margin: 0 0 0.7rem 0;
        }

        /* Status Badges */
        .db-badge {
            display: inline-block;
            padding: 0.18rem 0.55rem;
            border-radius: 999px;
            font-size: 0.74rem;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 0.03em;
            white-space: nowrap;
        }
        .badge-packed { background: #EFE8DE; color: #5C4433; }
        .badge-shipped { background: #E6EFF8; color: #1E5A8A; }
        .badge-delivered { background: #E4F4EC; color: #1D6E4A; }
        .badge-returned { background: #FBE9E9; color: #A63636; }
        .badge-open { background: #FDF3E1; color: #9E6814; }
        .badge-closed { background: #ECEAE7; color: #5D5752; }
        .badge-delayed { background: #FDF3E1; color: #9E6814; border: 1px solid #EBC67D; }
        .badge-priority-high { background: #FBE9E9; color: #A63636; border: 1px solid #EBB3B3; }
        .badge-priority-med { background: #FDF3E1; color: #9E6814; border: 1px solid #EBC67D; }

        /* Customer vs Agent Workspace Panels */
        .db-msg-customer {
            background: #FBF8F4;
            border: 1px solid var(--db-soft-beige);
            border-left: 4px solid var(--db-coffee-accent);
            border-radius: 8px;
            padding: 0.85rem 1rem;
            margin: 0.65rem 0 1rem 0;
            font-size: 0.92rem;
            line-height: 1.5;
            color: var(--db-coffee-dark);
        }
        .db-msg-label {
            font-size: 0.72rem;
            font-weight: 700;
            text-transform: uppercase;
            letter-spacing: 0.06em;
            color: var(--db-coffee-accent);
            margin-bottom: 0.35rem;
        }

        /* Clean Responsive Data Tables */
        .db-table-wrap {
            background: var(--db-white);
            border: 1px solid var(--db-soft-beige);
            border-radius: 10px;
            overflow: auto;
            margin-bottom: 1rem;
        }
        table.db-table {
            width: 100%;
            border-collapse: collapse;
            font-size: 0.85rem;
        }
        table.db-table th {
            text-align: left;
            padding: 0.68rem 0.85rem;
            background: #F4EFE8;
            color: var(--db-coffee-dark);
            font-weight: 600;
            font-size: 0.77rem;
            text-transform: uppercase;
            letter-spacing: 0.04em;
            border-bottom: 1px solid var(--db-soft-beige);
            position: sticky;
            top: 0;
            white-space: nowrap;
        }
        table.db-table td {
            padding: 0.65rem 0.85rem;
            border-bottom: 1px solid #F1ECE4;
            color: var(--db-charcoal);
            vertical-align: top;
        }
        table.db-table tbody tr:hover {
            background-color: #FAF7F2;
        }

        /* Chat message text */
        [data-testid="stChatMessage"] p,
        [data-testid="stChatMessage"] span,
        [data-testid="stChatMessage"] li,
        [data-testid="stChatMessage"] strong,
        [data-testid="stChatMessage"] [data-testid="stMarkdownContainer"] {
            color: #1F1A17 !important;
        }

        [data-testid="stChatInput"] textarea {
            color: #1F1A17 !important;
            caret-color: #1F1A17 !important;
        }

        [data-testid="stChatInput"] textarea::placeholder {
            color: #1F1A17 !important;
            opacity: 1 !important;
        }

        /* Primary Button Polish */
        .stButton > button[kind="primary"],
        .stFormSubmitButton > button {
            background-color: var(--db-coffee-dark);
            color: var(--db-white);
            border: 1px solid var(--db-coffee-dark);
            border-radius: 8px;
            font-weight: 600;
        }
        .stButton > button[kind="primary"]:hover,
        .stFormSubmitButton > button:hover {
            background-color: var(--db-coffee-accent);
            border-color: var(--db-coffee-accent);
            color: var(--db-white);
        }

        /* Hide Streamlit default chrome clutter while preserving sidebar toggle */
        #MainMenu {visibility: hidden;}
        footer {visibility: hidden;}
        </style>
        """,
        unsafe_allow_html=True,
    )
