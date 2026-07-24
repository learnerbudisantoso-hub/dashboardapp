# Global Sales Intelligence Dashboard

A single-project, professional-looking, interactive analytics dashboard built with
**Python + Plotly Dash**. It includes a login page, KPI cards, a choropleth map, a
drill-down bar chart, a trend line chart, a donut chart, a bubble scatter chart, and a
fully filterable/sortable data table — all driven by a generated JSON sample dataset.

## ✨ Features

- **Login page** — username/password authentication gate before the dashboard is reachable.
  Demo accounts are in `app.py` (`USERS` dict): `admin / admin123` and `analyst / analyst123`.
- **Global filters** — date range, country (multi-select), category (multi-select), segment
  (multi-select), plus a one-click "Reset filters" button. Every chart and the table react
  live to these filters.
- **Choropleth world map** — revenue by country. Click a country to cross-filter the entire
  dashboard (click again to clear).
- **Drill-down bar chart** — starts at **Category**, click a bar to drill into **Product**,
  click again to drill into **Sales Rep**. A breadcrumb trail (`All › Electronics › Laptop`)
  lets you jump back to any level, or use "Clear all" to reset.
- **KPI cards** — total revenue, total profit, profit margin %, units sold, average order
  value — all recalculated from the currently filtered data.
- **Trend line chart** — monthly revenue vs. profit.
- **Donut chart** — revenue share by customer segment.
- **Bubble scatter chart** — profit margin vs. revenue by country, bubble size = units sold,
  colored by region.
- **Interactive data table** — native column sorting, per-column filtering, and pagination,
  always reflecting the active filters/drill-down.
- **Sample data** — 2,400 randomly generated but realistic transactions (2024–2026) across
  22 countries, 5 categories, 21 products, 4 segments, 15 sales reps, and 4 sales channels,
  written to `sample_data.json`.

## 📁 Project structure

```
dashboard_app/
├── app.py               # Main Dash application (login, layout, all callbacks)
├── data_generator.py     # Generates sample_data.json
├── sample_data.json      # Generated sample dataset (2,400 records)
├── requirements.txt       # Python dependencies
├── assets/
│   └── style.css          # Custom professional styling (auto-loaded by Dash)
└── README.md
```

## 🚀 Getting started

1. **Install dependencies** (Python 3.9+ recommended):

   ```bash
   pip install -r requirements.txt
   ```

2. **(Optional) Regenerate the sample data** — a copy is already included, but you can
   regenerate it (e.g. after tweaking the ranges/products in `data_generator.py`):

   ```bash
   python data_generator.py
   ```

3. **Run the app**:

   ```bash
   python app.py
   ```

4. Open **http://127.0.0.1:8050** in your browser and log in with one of the demo accounts:

   | Username | Password    |
   |----------|-------------|
   | admin    | admin123    |
   | analyst  | analyst123  |

## 🔐 About authentication

This app ships with a simple, self-contained login page backed by an in-memory
`USERS` dictionary in `app.py` for demo purposes — no external auth service required.

For production use, consider:
- Hashing passwords with `werkzeug.security.generate_password_hash` /
  `check_password_hash` instead of storing them in plaintext.
- Backing `USERS` with a real database or identity provider.
- Setting a strong, random `server.secret_key` (currently a placeholder in `app.py`).
- Serving over HTTPS and adding rate limiting to the login endpoint.
- If you specifically need HTTP Basic Auth (the browser's native username/password
  popup) instead of a custom login page, the `dash-auth` package's `BasicAuth` class
  can be dropped in as an alternative — the custom login page here was chosen for a
  more polished, on-brand look.

## 🧩 Customizing

- **Change the data**: edit `COUNTRIES`, `PRODUCTS_BY_CATEGORY`, `SEGMENTS`,
  `SALES_REPS`, or the date range in `data_generator.py`, then re-run it.
- **Change the theme**: swap `dbc.themes.FLATLY` in `app.py` for any other
  [Bootstrap theme](https://www.dash-bootstrap-components.opensource.faculty.ai/docs/themes/),
  and adjust the CSS variables at the top of `assets/style.css`.
- **Add more drill-down levels or filters**: the `apply_filters()` function and the
  `drill-store` (`dcc.Store`) pattern in `app.py` are written to be easy to extend.

## 🛠 Tech stack

- [Dash](https://dash.plotly.com/) + [Plotly Express](https://plotly.com/python/plotly-express/)
- [Dash Bootstrap Components](https://www.dash-bootstrap-components.opensource.faculty.ai/) for layout/theming
- [Pandas](https://pandas.pydata.org/) for data wrangling
- Plain Flask session (via Dash's `server`) for the login state
