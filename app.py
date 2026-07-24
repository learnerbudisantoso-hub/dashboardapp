"""
Global Sales Intelligence Dashboard
------------------------------------
A professional, interactive multi-page Dash application featuring:
  - A login page (username / password) guarding access to the dashboard
  - KPI summary cards
  - A choropleth world map (click a country to cross-filter everything)
  - A drill-down bar chart (Category -> Product -> Sales Rep) with breadcrumb
  - A monthly revenue/profit trend line chart
  - A revenue-by-segment donut chart
  - A profit-margin vs revenue bubble scatter chart
  - A fully filterable / sortable / paginated data table
  - Global filters: date range, country, category, segment

Run:
    python app.py
Then open http://127.0.0.1:8050 in your browser.

Demo credentials (see USERS dict below):
    username: admin     password: admin123
    username: analyst   password: analyst123
"""

import json
from datetime import datetime

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import dash
from dash import dcc, html, Input, Output, State, ctx, dash_table
import dash_bootstrap_components as dbc
from dash.exceptions import PreventUpdate

# ---------------------------------------------------------------------------
# Auth configuration (demo only -- replace with a real user store / hashing
# such as werkzeug.security.generate_password_hash in production)
# ---------------------------------------------------------------------------
USERS = {
    "admin": "admin123",
    "analyst": "analyst123",
}

# ---------------------------------------------------------------------------
# Data loading
# ---------------------------------------------------------------------------
with open("sample_data.json", "r", encoding="utf-8") as f:
    RAW_DATA = json.load(f)

DF = pd.DataFrame(RAW_DATA)
DF["date"] = pd.to_datetime(DF["date"])
DF["month"] = DF["date"].dt.to_period("M").dt.to_timestamp()

MIN_DATE = DF["date"].min().date()
MAX_DATE = DF["date"].max().date()

COUNTRY_OPTIONS = sorted(DF["country"].unique())
CATEGORY_OPTIONS = sorted(DF["category"].unique())
SEGMENT_OPTIONS = sorted(DF["segment"].unique())

CURRENCY_FMT = "${:,.0f}"


def fmt_money(x):
    return CURRENCY_FMT.format(x)


# ---------------------------------------------------------------------------
# App init
# ---------------------------------------------------------------------------
app = dash.Dash(
    __name__,
    external_stylesheets=[dbc.themes.FLATLY, "https://use.fontawesome.com/releases/v5.15.4/css/all.css"],
    suppress_callback_exceptions=True,
    title="Global Sales Intelligence Dashboard",
)
server = app.server
server.secret_key = "replace-this-with-a-real-secret-key-in-production"

# ---------------------------------------------------------------------------
# Reusable layout fragments
# ---------------------------------------------------------------------------

def login_layout(error_message=""):
    return html.Div(
        className="login-wrapper",
        children=[
            html.Div(
                className="login-card",
                children=[
                    html.Div(className="login-title", children="📊 Sales Intelligence"),
                    html.Div(className="login-subtitle", children="Sign in to access the dashboard"),
                    dbc.Label("Username"),
                    dbc.Input(id="login-username", type="text", placeholder="Enter username", className="mb-3"),
                    dbc.Label("Password"),
                    dbc.Input(id="login-password", type="password", placeholder="Enter password", className="mb-2",
                               n_submit=0),
                    dbc.Button("Sign In", id="login-button", color="primary", className="w-100 mt-2", n_clicks=0),
                    html.Div(id="login-error", className="login-error", children=error_message),
                    html.Div(
                        className="login-hint",
                        children=[
                            html.Div("Demo credentials"),
                            html.Div("admin / admin123    |    analyst / analyst123"),
                        ],
                    ),
                ],
            )
        ],
    )


def navbar(username):
    return html.Div(
        className="top-navbar",
        children=[
            html.Div([
                html.P("Global Sales Intelligence Dashboard", className="brand-title"),
                html.P("Revenue, profitability & regional performance", className="brand-subtitle"),
            ]),
            html.Div([
                html.Span(f"👤 {username}", className="user-chip"),
                dbc.Button("Log out", id="logout-button", size="sm", color="light", outline=True, n_clicks=0),
            ], style={"display": "flex", "alignItems": "center"}),
        ],
    )


def filter_bar():
    return html.Div(
        className="filter-bar",
        children=dbc.Row([
            dbc.Col([
                html.Div("Date Range", className="filter-label"),
                dcc.DatePickerRange(
                    id="f-date-range",
                    min_date_allowed=MIN_DATE,
                    max_date_allowed=MAX_DATE,
                    start_date=MIN_DATE,
                    end_date=MAX_DATE,
                    display_format="DD MMM YYYY",
                    style={"fontSize": "0.8rem"},
                ),
            ], width=12, md=4, lg=3),
            dbc.Col([
                html.Div("Country", className="filter-label"),
                dcc.Dropdown(id="f-country", options=[{"label": c, "value": c} for c in COUNTRY_OPTIONS],
                             multi=True, placeholder="All countries"),
            ], width=12, md=4, lg=3),
            dbc.Col([
                html.Div("Category", className="filter-label"),
                dcc.Dropdown(id="f-category", options=[{"label": c, "value": c} for c in CATEGORY_OPTIONS],
                             multi=True, placeholder="All categories"),
            ], width=12, md=4, lg=3),
            dbc.Col([
                html.Div("Segment", className="filter-label"),
                dcc.Dropdown(id="f-segment", options=[{"label": c, "value": c} for c in SEGMENT_OPTIONS],
                             multi=True, placeholder="All segments"),
            ], width=8, md=8, lg=2),
            dbc.Col([
                html.Div(" ", className="filter-label"),
                dbc.Button("Reset filters", id="reset-filters", color="secondary", outline=True, size="sm",
                           className="w-100"),
            ], width=4, md=4, lg=1),
        ], className="g-3 align-items-end"),
    )


def kpi_card(label, value_id, sub_id):
    return dbc.Col(
        html.Div(className="kpi-card", children=[
            html.Div(label, className="kpi-label"),
            html.Div(id=value_id, className="kpi-value"),
            html.Div(id=sub_id, className="kpi-sub"),
        ]),
        xs=12, sm=6, lg=True,
    )


def chart_card(title, subtitle, graph_id, extra_header=None, height=None):
    header_children = [
        html.Div(title, className="chart-card-title"),
        html.Div(subtitle, className="chart-card-subtitle"),
    ]
    if extra_header is not None:
        header_children.append(extra_header)
    style = {"height": f"{height}px"} if height else {}
    return html.Div(className="chart-card", children=[
        *header_children,
        dcc.Graph(id=graph_id, config={"displayModeBar": False}, style=style),
    ])


def dashboard_layout(username):
    return html.Div([
        navbar(username),
        filter_bar(),
        html.Div(id="breadcrumb-bar", className="breadcrumb-bar"),
        html.Div(className="dashboard-content", children=[

            dbc.Row([
                kpi_card("Total Revenue", "kpi-revenue", "kpi-revenue-sub"),
                kpi_card("Total Profit", "kpi-profit", "kpi-profit-sub"),
                kpi_card("Profit Margin", "kpi-margin", "kpi-margin-sub"),
                kpi_card("Units Sold", "kpi-units", "kpi-units-sub"),
                kpi_card("Avg Order Value", "kpi-aov", "kpi-aov-sub"),
            ], className="g-3 mb-1"),

            dbc.Row([
                dbc.Col(chart_card(
                    "Revenue by Country", "Click a country to cross-filter the whole dashboard",
                    "map-choropleth", height=380,
                ), width=12, lg=7),
                dbc.Col(chart_card(
                    "Revenue Drill-Down", "Click a bar to drill down: Category → Product → Sales Rep",
                    "bar-drilldown", height=380,
                ), width=12, lg=5),
            ]),

            dbc.Row([
                dbc.Col(chart_card(
                    "Monthly Revenue & Profit Trend", "Aggregated across current filters",
                    "line-trend", height=320,
                ), width=12, lg=7),
                dbc.Col(chart_card(
                    "Revenue by Segment", "Share of total revenue",
                    "donut-segment", height=320,
                ), width=12, lg=5),
            ]),

            dbc.Row([
                dbc.Col(chart_card(
                    "Profitability by Country", "Bubble size = units sold · Hover for details",
                    "scatter-profitability", height=380,
                ), width=12),
            ]),

            html.Div(className="table-card", children=[
                html.Div("Transaction Detail", className="chart-card-title"),
                html.Div("Sortable, filterable, paginated — reflects all active filters and drill-downs",
                          className="chart-card-subtitle mb-2"),
                dash_table.DataTable(
                    id="detail-table",
                    columns=[
                        {"name": "Order ID", "id": "order_id"},
                        {"name": "Date", "id": "date"},
                        {"name": "Country", "id": "country"},
                        {"name": "Category", "id": "category"},
                        {"name": "Product", "id": "product"},
                        {"name": "Segment", "id": "segment"},
                        {"name": "Sales Rep", "id": "sales_rep"},
                        {"name": "Channel", "id": "channel"},
                        {"name": "Status", "id": "order_status"},
                        {"name": "Units", "id": "units"},
                        {"name": "Revenue", "id": "revenue", "type": "numeric",
                         "format": {"specifier": "$,.2f"}},
                        {"name": "Profit", "id": "profit", "type": "numeric",
                         "format": {"specifier": "$,.2f"}},
                    ],
                    page_size=12,
                    sort_action="native",
                    filter_action="native",
                    style_table={"overflowX": "auto"},
                    style_cell={"fontFamily": "Inter, sans-serif", "fontSize": "0.82rem",
                                "padding": "8px", "textAlign": "left"},
                    style_header={"backgroundColor": "#1e3a5f", "color": "white", "fontWeight": "600"},
                    style_data_conditional=[
                        {"if": {"row_index": "odd"}, "backgroundColor": "#f7f9fc"},
                        {"if": {"filter_query": "{order_status} = 'Cancelled'"}, "color": "#d64545"},
                        {"if": {"filter_query": "{order_status} = 'Pending'"}, "color": "#c98a1e"},
                    ],
                ),
            ]),
        ]),
    ])


# ---------------------------------------------------------------------------
# Root app layout (client-side session + routing)
# ---------------------------------------------------------------------------
app.layout = html.Div([
    dcc.Location(id="url", refresh=False),
    dcc.Store(id="session-store", storage_type="session"),
    dcc.Store(id="drill-store", storage_type="session", data={"path": [], "country": None}),
    html.Div(id="page-content"),
])


# ---------------------------------------------------------------------------
# Routing / auth callbacks
# ---------------------------------------------------------------------------
@app.callback(
    Output("page-content", "children"),
    Input("url", "pathname"),
    State("session-store", "data"),
)
def route(pathname, session_data):
    authed = bool(session_data and session_data.get("authed"))
    if not authed:
        return login_layout()
    return dashboard_layout(session_data.get("user", "user"))


@app.callback(
    Output("session-store", "data"),
    Output("login-error", "children"),
    Output("url", "pathname"),
    Input("login-button", "n_clicks"),
    Input("login-password", "n_submit"),
    Input("logout-button", "n_clicks"),
    State("login-username", "value"),
    State("login-password", "value"),
    State("session-store", "data"),
    prevent_initial_call=True,
)
def handle_auth(n_login, n_submit_enter, n_logout, username, password, session_data):
    trigger = ctx.triggered_id

    if trigger == "logout-button":
        return None, "", "/"

    if trigger in ("login-button", "login-password"):
        if username in USERS and USERS[username] == password:
            return {"authed": True, "user": username}, "", "/dashboard"
        return dash.no_update, "Invalid username or password. Please try again.", dash.no_update

    raise PreventUpdate


# ---------------------------------------------------------------------------
# Filtering helper
# ---------------------------------------------------------------------------
def apply_filters(start_date, end_date, countries, categories, segments, drill_data):
    df = DF.copy()

    if start_date:
        df = df[df["date"] >= pd.to_datetime(start_date)]
    if end_date:
        df = df[df["date"] <= pd.to_datetime(end_date)]
    if countries:
        df = df[df["country"].isin(countries)]
    if categories:
        df = df[df["category"].isin(categories)]
    if segments:
        df = df[df["segment"].isin(segments)]

    drill_data = drill_data or {}
    drill_country = drill_data.get("country")
    if drill_country:
        df = df[df["country"] == drill_country]

    drill_path = drill_data.get("path") or []
    if len(drill_path) >= 1:
        df = df[df["category"] == drill_path[0]]
    if len(drill_path) >= 2:
        df = df[df["product"] == drill_path[1]]

    return df


# ---------------------------------------------------------------------------
# Breadcrumb bar (drill path + country chip + clear-all)
# ---------------------------------------------------------------------------
@app.callback(
    Output("breadcrumb-bar", "children"),
    Input("drill-store", "data"),
)
def render_breadcrumb(drill_data):
    drill_data = drill_data or {}
    path = drill_data.get("path") or []
    country = drill_data.get("country")

    if not path and not country:
        return html.Span("Showing all data. Click the map or the drill-down chart to explore details.",
                          style={"color": "#6b7280"})

    children = [html.Span("Active filters:", style={"fontWeight": 600, "marginRight": "6px"})]

    if country:
        children.append(html.Span(f"📍 {country}  ✕", id="clear-country-chip", className="filter-chip"))

    if path:
        crumbs = ["All"] + path
        for i, label in enumerate(crumbs):
            is_last = i == len(crumbs) - 1
            children.append(
                html.A(label, id={"type": "breadcrumb-item", "index": i - 1}, className="breadcrumb-item-link",
                       n_clicks=0, style={"fontWeight": 700 if is_last else 600,
                                          "textDecoration": "none" if is_last else "underline",
                                          "pointerEvents": "none" if is_last else "auto",
                                          "color": "#1e3a5f" if is_last else "#2f80ed"})
            )
            if not is_last:
                children.append(html.Span(" › ", className="breadcrumb-sep"))

    children.append(html.Span("Clear all ✕", id="clear-all-drill", className="filter-chip",
                               style={"marginLeft": "10px", "background": "#fde2e2", "color": "#b33", "border": "1px solid #f3b8b8"}))
    return children


# ---------------------------------------------------------------------------
# Drill-store update callbacks (map click, bar click, breadcrumb / chip clears)
# ---------------------------------------------------------------------------
@app.callback(
    Output("drill-store", "data"),
    Input("map-choropleth", "clickData"),
    Input("bar-drilldown", "clickData"),
    Input("clear-country-chip", "n_clicks"),
    Input("clear-all-drill", "n_clicks"),
    Input({"type": "breadcrumb-item", "index": dash.ALL}, "n_clicks"),
    State("drill-store", "data"),
    prevent_initial_call=True,
)
def update_drill(map_click, bar_click, clear_country_clicks, clear_all_clicks, breadcrumb_clicks, drill_data):
    drill_data = dict(drill_data or {"path": [], "country": None})
    trigger = ctx.triggered_id

    if trigger == "clear-all-drill":
        return {"path": [], "country": None}

    if trigger == "clear-country-chip":
        drill_data["country"] = None
        return drill_data

    if trigger == "map-choropleth" and map_click:
        clicked_country = map_click["points"][0].get("hovertext") or map_click["points"][0].get("location")
        # toggle: clicking the same country again clears the filter
        if drill_data.get("country") == clicked_country:
            drill_data["country"] = None
        else:
            drill_data["country"] = clicked_country
        return drill_data

    if trigger == "bar-drilldown" and bar_click:
        clicked_label = bar_click["points"][0]["y"] if "y" in bar_click["points"][0] else bar_click["points"][0]["x"]
        path = list(drill_data.get("path") or [])
        if len(path) < 2:
            path.append(clicked_label)
        drill_data["path"] = path
        return drill_data

    if isinstance(trigger, dict) and trigger.get("type") == "breadcrumb-item":
        idx = trigger.get("index")
        path = list(drill_data.get("path") or [])
        if idx < 0:
            drill_data["path"] = []
        else:
            drill_data["path"] = path[: idx + 1]
        return drill_data

    raise PreventUpdate


@app.callback(
    Output("f-country", "value"),
    Output("f-category", "value"),
    Output("f-segment", "value"),
    Output("f-date-range", "start_date"),
    Output("f-date-range", "end_date"),
    Input("reset-filters", "n_clicks"),
    prevent_initial_call=True,
)
def reset_filters(n_clicks):
    return None, None, None, MIN_DATE, MAX_DATE


# ---------------------------------------------------------------------------
# KPI callback
# ---------------------------------------------------------------------------
@app.callback(
    Output("kpi-revenue", "children"),
    Output("kpi-revenue-sub", "children"),
    Output("kpi-profit", "children"),
    Output("kpi-profit-sub", "children"),
    Output("kpi-margin", "children"),
    Output("kpi-margin-sub", "children"),
    Output("kpi-units", "children"),
    Output("kpi-units-sub", "children"),
    Output("kpi-aov", "children"),
    Output("kpi-aov-sub", "children"),
    Input("f-date-range", "start_date"),
    Input("f-date-range", "end_date"),
    Input("f-country", "value"),
    Input("f-category", "value"),
    Input("f-segment", "value"),
    Input("drill-store", "data"),
)
def update_kpis(start_date, end_date, countries, categories, segments, drill_data):
    df = apply_filters(start_date, end_date, countries, categories, segments, drill_data)

    total_revenue = df["revenue"].sum()
    total_profit = df["profit"].sum()
    total_units = int(df["units"].sum())
    margin = (total_profit / total_revenue * 100) if total_revenue else 0
    order_count = len(df)
    aov = (total_revenue / order_count) if order_count else 0

    return (
        fmt_money(total_revenue), f"{order_count:,} orders",
        fmt_money(total_profit), "profit after cost of goods",
        f"{margin:,.1f}%", "of total revenue",
        f"{total_units:,}", "units across all products",
        fmt_money(aov), "revenue per order",
    )


# ---------------------------------------------------------------------------
# Choropleth map
# ---------------------------------------------------------------------------
@app.callback(
    Output("map-choropleth", "figure"),
    Input("f-date-range", "start_date"),
    Input("f-date-range", "end_date"),
    Input("f-country", "value"),
    Input("f-category", "value"),
    Input("f-segment", "value"),
    Input("drill-store", "data"),
)
def update_map(start_date, end_date, countries, categories, segments, drill_data):
    df = apply_filters(start_date, end_date, countries, categories, segments, drill_data)
    agg = df.groupby(["country", "country_code"], as_index=False)["revenue"].sum()

    fig = px.choropleth(
        agg,
        locations="country_code",
        color="revenue",
        hover_name="country",
        color_continuous_scale="Blues",
        labels={"revenue": "Revenue"},
    )
    selected_country = (drill_data or {}).get("country")
    if selected_country and selected_country in agg["country"].values:
        row = agg[agg["country"] == selected_country]
        fig.add_trace(go.Choropleth(
            locations=row["country_code"], z=[1] * len(row), showscale=False,
            colorscale=[[0, "#ff9800"], [1, "#ff9800"]], marker_line_color="#ff9800", marker_line_width=3,
            hoverinfo="skip",
        ))
    fig.update_layout(
        margin=dict(l=0, r=0, t=0, b=0),
        geo=dict(showframe=False, showcoastlines=False, projection_type="natural earth",
                 bgcolor="rgba(0,0,0,0)"),
        coloraxis_colorbar=dict(title="Revenue", thickness=12),
        paper_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Inter, sans-serif", size=11),
    )
    return fig


# ---------------------------------------------------------------------------
# Drill-down bar chart (Category -> Product -> Sales Rep)
# ---------------------------------------------------------------------------
@app.callback(
    Output("bar-drilldown", "figure"),
    Input("f-date-range", "start_date"),
    Input("f-date-range", "end_date"),
    Input("f-country", "value"),
    Input("f-category", "value"),
    Input("f-segment", "value"),
    Input("drill-store", "data"),
)
def update_bar(start_date, end_date, countries, categories, segments, drill_data):
    drill_data = drill_data or {}
    path = drill_data.get("path") or []

    # base filters WITHOUT the bar-chart's own drill path (country + dropdown filters still apply)
    df = apply_filters(start_date, end_date, countries, categories, segments, {"country": drill_data.get("country")})

    if len(path) == 0:
        group_field, title = "category", "by Category"
    elif len(path) == 1:
        df = df[df["category"] == path[0]]
        group_field, title = "product", f"by Product — {path[0]}"
    else:
        df = df[(df["category"] == path[0]) & (df["product"] == path[1])]
        group_field, title = "sales_rep", f"by Sales Rep — {path[0]} / {path[1]}"

    agg = df.groupby(group_field, as_index=False)["revenue"].sum().sort_values("revenue", ascending=True)

    fig = px.bar(
        agg, x="revenue", y=group_field, orientation="h",
        color="revenue", color_continuous_scale="Tealgrn",
        text=agg["revenue"].apply(lambda v: f"${v:,.0f}"),
    )
    fig.update_traces(textposition="outside", cliponaxis=False)
    fig.update_layout(
        margin=dict(l=0, r=10, t=10, b=0),
        showlegend=False,
        coloraxis_showscale=False,
        xaxis_title=None,
        yaxis_title=None,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Inter, sans-serif", size=11),
    )
    return fig


# ---------------------------------------------------------------------------
# Monthly trend line chart
# ---------------------------------------------------------------------------
@app.callback(
    Output("line-trend", "figure"),
    Input("f-date-range", "start_date"),
    Input("f-date-range", "end_date"),
    Input("f-country", "value"),
    Input("f-category", "value"),
    Input("f-segment", "value"),
    Input("drill-store", "data"),
)
def update_trend(start_date, end_date, countries, categories, segments, drill_data):
    df = apply_filters(start_date, end_date, countries, categories, segments, drill_data)
    agg = df.groupby("month", as_index=False)[["revenue", "profit"]].sum().sort_values("month")

    fig = go.Figure()
    fig.add_trace(go.Scatter(x=agg["month"], y=agg["revenue"], mode="lines+markers", name="Revenue",
                              line=dict(color="#2f80ed", width=3), fill="tozeroy",
                              fillcolor="rgba(47,128,237,0.08)"))
    fig.add_trace(go.Scatter(x=agg["month"], y=agg["profit"], mode="lines+markers", name="Profit",
                              line=dict(color="#27ae60", width=3, dash="dot")))
    fig.update_layout(
        margin=dict(l=0, r=0, t=10, b=0),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Inter, sans-serif", size=11),
        xaxis_title=None, yaxis_title=None,
        hovermode="x unified",
    )
    return fig


# ---------------------------------------------------------------------------
# Segment donut chart
# ---------------------------------------------------------------------------
@app.callback(
    Output("donut-segment", "figure"),
    Input("f-date-range", "start_date"),
    Input("f-date-range", "end_date"),
    Input("f-country", "value"),
    Input("f-category", "value"),
    Input("f-segment", "value"),
    Input("drill-store", "data"),
)
def update_donut(start_date, end_date, countries, categories, segments, drill_data):
    df = apply_filters(start_date, end_date, countries, categories, segments, drill_data)
    agg = df.groupby("segment", as_index=False)["revenue"].sum()

    fig = px.pie(
        agg, values="revenue", names="segment", hole=0.55,
        color_discrete_sequence=["#1e3a5f", "#2f80ed", "#56ccf2", "#27ae60"],
    )
    fig.update_traces(textinfo="percent+label", textfont_size=11)
    fig.update_layout(
        margin=dict(l=0, r=0, t=10, b=0),
        showlegend=False,
        paper_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Inter, sans-serif", size=11),
    )
    return fig


# ---------------------------------------------------------------------------
# Profitability bubble scatter
# ---------------------------------------------------------------------------
@app.callback(
    Output("scatter-profitability", "figure"),
    Input("f-date-range", "start_date"),
    Input("f-date-range", "end_date"),
    Input("f-country", "value"),
    Input("f-category", "value"),
    Input("f-segment", "value"),
    Input("drill-store", "data"),
)
def update_scatter(start_date, end_date, countries, categories, segments, drill_data):
    df = apply_filters(start_date, end_date, countries, categories, segments, drill_data)
    agg = df.groupby(["country", "region"], as_index=False).agg(
        revenue=("revenue", "sum"), profit=("profit", "sum"), units=("units", "sum")
    )
    agg["margin_pct"] = (agg["profit"] / agg["revenue"] * 100).round(1)

    fig = px.scatter(
        agg, x="revenue", y="margin_pct", size="units", color="region",
        hover_name="country", size_max=45,
        labels={"revenue": "Revenue", "margin_pct": "Profit Margin (%)"},
        color_discrete_sequence=px.colors.qualitative.Safe,
    )
    fig.update_layout(
        margin=dict(l=0, r=0, t=10, b=0),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Inter, sans-serif", size=11),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
    )
    return fig


# ---------------------------------------------------------------------------
# Data table
# ---------------------------------------------------------------------------
@app.callback(
    Output("detail-table", "data"),
    Input("f-date-range", "start_date"),
    Input("f-date-range", "end_date"),
    Input("f-country", "value"),
    Input("f-category", "value"),
    Input("f-segment", "value"),
    Input("drill-store", "data"),
)
def update_table(start_date, end_date, countries, categories, segments, drill_data):
    df = apply_filters(start_date, end_date, countries, categories, segments, drill_data)
    df = df.sort_values("date", ascending=False).copy()
    df["date"] = df["date"].dt.strftime("%Y-%m-%d")
    cols = ["order_id", "date", "country", "category", "product", "segment",
            "sales_rep", "channel", "order_status", "units", "revenue", "profit"]
    return df[cols].to_dict("records")


if __name__ == "__main__":
    app.run(debug=True, host="127.0.0.1", port=8050)
