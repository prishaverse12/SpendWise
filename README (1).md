# 💰 SpendWise – Personal Expense Analyzer

SpendWise is a simple personal expense tracker with a dashboard, charts and
rule-based insights. It runs locally on your computer, stores everything in a
SQLite file, and needs no accounts, internet connection or paid services.

> The "Smart Insights" page uses fixed, rule-based calculations (for example
> "which category has the largest total"). It does **not** use AI or machine learning.

## Features

- **Dashboard** – total expenses, this month's spending, transaction count, average daily spending and the 10 most recent transactions.
- **Add Expense** – amount (₹), category, date, description and payment method (Cash, UPI, Card, Other) with input validation.
- **Expense History** – filter by category and date range, edit or delete a transaction, download the filtered list as CSV.
- **Analytics** – interactive donut chart (category share), monthly bar chart, daily spending trend with a 7-day average, and a highlighted top category.
- **Smart Insights** – highest category, largest share, average expense, most expensive transaction, and this month vs last month.
- **Settings** – optional demo-data button and a "delete all data" option (with confirmation).
- **Permanent storage** – the database `spendwise.db` is created automatically and keeps your data after restarts.

Categories: Food, Travel, Shopping, Education, Entertainment, Bills, Healthcare, Other.

## Project structure

```
SpendWise/
├── app.py            # Streamlit user interface (pages, layout, styling)
├── database.py       # SQLite: create table, add / read / update / delete, demo data
├── analytics.py      # Metrics, Plotly charts and rule-based insights
├── requirements.txt  # Python packages
└── README.md
```

`spendwise.db` appears next to `app.py` the first time you run the app.

## Requirements

- Python 3.9 or newer
- Packages in `requirements.txt` (Streamlit, Pandas, Plotly)

## Installation

1. Open a terminal in the `SpendWise` folder.
2. Create a virtual environment (recommended):

   **Windows**
   ```
   python -m venv venv
   venv\Scripts\activate
   ```

   **macOS / Linux**
   ```
   python3 -m venv venv
   source venv/bin/activate
   ```

3. Install the packages:
   ```
   pip install -r requirements.txt
   ```

## Run the app

```
streamlit run app.py
```

Your browser opens at `http://localhost:8501`. If it does not, open that address yourself.
Press `Ctrl + C` in the terminal to stop the app.

## How to use it

1. Open **Add Expense** and save a few transactions, **or** open **Settings → Load demo data** to try the app with sample data.
2. Check the **Dashboard** for your totals and recent transactions.
3. Use **Expense History** to filter, edit or delete entries.
4. Open **Analytics** and **Smart Insights** to understand your spending.

## Testing checklist

- [ ] App starts with no errors and `spendwise.db` is created.
- [ ] Dashboard shows a friendly empty message when there is no data.
- [ ] Adding an expense with amount `0` shows an error and saves nothing.
- [ ] Adding a valid expense shows a success message and it appears on the Dashboard.
- [ ] A future date cannot be selected / saved.
- [ ] Stop the app, start it again – your expenses are still there.
- [ ] History: category filter and date range filter change the table and the total.
- [ ] History: editing a transaction updates it everywhere.
- [ ] History: deleting needs the confirmation tick and removes the transaction.
- [ ] Analytics: pie, bar and line charts display and show tooltips on hover.
- [ ] Insights: all five insights appear; "no data for last month" shows if only one month exists.
- [ ] Settings: "Load demo data" adds 60 expenses; "Delete all" clears them after confirmation.
- [ ] Amounts are shown in ₹ with Indian digit grouping (e.g. ₹1,23,456.00).

## Troubleshooting

| Problem | Fix |
|---|---|
| `streamlit: command not found` | Activate your virtual environment, or run `python -m streamlit run app.py` |
| `ModuleNotFoundError` | Run `pip install -r requirements.txt` again inside the activated environment |
| Port already in use | Run `streamlit run app.py --server.port 8502` |
| Want to start fresh | Stop the app and delete `spendwise.db` (or use Settings → Delete all) |
| `width="stretch"` error | Your Streamlit is old – run `pip install --upgrade streamlit` |

## Tech stack

Python · Streamlit · SQLite · Pandas · Plotly
