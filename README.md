# Beyond the Ticker | EGX Insights

**An end-to-end analysis of the Egyptian Exchange, from daily trading records to interactive investor and company workspaces.**

[Project on GitHub](https://github.com/nhahub/NHA-5-224/tree/main/EGX_Project) · [Explore the website](#explore-the-website) · [Data model](#data-model) · [Model results](#model-results) · [Run locally](#run-locally) · [Team](#team)

| Companies | Sectors | Daily price records | Trading sessions | Market data coverage |
|---:|---:|---:|---:|---|
| 177 | 19 | 335,946 | 1,898 | 2 Jan 2019 – 29 Oct 2026 |

## What did the market look like?

At the 29 October 2026 close, **134 of 177 stocks were above their year-earlier prices, but only 27 were above their month-earlier prices**. The median stock gained 24.86% over twelve months and lost 10.31% over one month.

| Lookback | Stocks with positive price changes | Share of companies | Median price change |
|---|---:|---:|---:|
| 1 month | 27 of 177 | 15.3% | −10.31% |
| 12 months | 134 of 177 | 75.7% | +24.86% |

The annual gains and the recent decline tell different stories. EGX Insights lets users check whether the pattern was widespread, compare a company with its sector, and investigate whether earnings and operating cash flow moved together.

*Source: the project's exported company returns. Each company counts once, regardless of market capitalization. These are price changes, not total returns including dividends.*

## Explore the website

The website offers two ways into the same historical dataset.

| Investor workspace | Company workspace |
|---|---|
| Screen shares by budget, sector, liquidity, risk preferences and research goals. | Compare reported earnings, liquidity and leverage with sector medians. |
| Compare up to three stocks using rebased prices and financial ratios. | Review profitability, cash generation, dividend coverage and capital structure. |
| Explore dated dividends and estimate historical income for a chosen share count. | Test how changes in revenue, costs and operating cash flow affect illustrative results. |
| Build a hypothetical portfolio, compare it with EGX30 and inspect drawdowns and correlations. | Export review questions and their supporting figures for management discussion. |

**Try it:** Open **Investor → Discover → Find my stocks**, set a hypothetical EGP budget and choose a research goal. Open a result, compare its net margin with the sector median, then switch to **Company → Planning → Scenario lab** and select the same ticker to test your assumptions.

Use **Ctrl + K** or **⌘ + K** to search for a company or tool. Watchlists, notes and preferences are stored locally in the browser, not in a shared account.

> The website's **preference fit score** ranks historical characteristics against the user's choices. It is separate from the Python classification experiment and does not estimate the chance of making a profit.

## How the project fits together

```mermaid
flowchart LR
    A[Market and company sources] --> B[Python collection and cleaning]
    B --> C[Prepared datasets]
    C --> D[SQL Server: EGX_DB]
    C --> E[Power BI, Tableau and Excel]
    D --> F[SQL Explorer]
    D --> G[Python analysis and ML]
    G --> H[Interactive Python dashboard]
    H --> I[EGX Insights website]
    C --> I
```

| Component | What it contributes |
|---|---|
| **Data collection** | Python scripts collect and organize prices, index levels, company profiles, statements, dividends and economic releases. |
| **SQL Server** | A relational database and 30 analytical queries covering market activity, fundamentals, distributions, indices, macroeconomics and data quality. |
| **SQL Explorer** | A desktop interface for selecting or editing queries, inspecting results, visualizing data and exporting CSV files. |
| **Power BI** | Power Query transformations, a relational model and DAX measures support market, stock, company, dividend and valuation analysis. |
| **Tableau** | A landing page connects market performance with corporate financial performance. |
| **Excel** | Three dashboard views cover markets and sectors, macroeconomic conditions, and company fundamentals. |
| **Python** | Exploratory analysis, monthly feature engineering, classification, time-based evaluation and interactive Plotly reports. |
| **Website** | A standalone HTML, CSS and JavaScript application brings the research tools together without requiring a database connection at runtime. |

## Data sources

The project documentation identifies the following sources. The market snapshot is fixed; coverage and publication dates differ by series.

| Data domain | Sources |
|---|---|
| Daily stock prices and trading volume | TradingView and TradeGlob |
| Company profiles and industry classifications | TradingView Scanner API |
| Index benchmarks | EGX and market data providers: EGX30, EGX70 EWI and EGX100 EWI |
| Financial statements | Leviathan API |
| Dividends and corporate actions | FoudaLens |
| Economic indicators | Central Bank of Egypt, CAPMAS and the World Bank |

## Data model

The Python notebook reads **four dimension tables and seven fact tables** from the SQL Server database `EGX_DB`.

| SQL table | What one record represents |
|---|---|
| `Dim_Company` | A company, its symbol, sector, industry and quotation currency |
| `Dim_Date` | A calendar date and its reporting attributes |
| `Dim_Index` | A market benchmark |
| `Dim_Macro` | An economic indicator, unit and publication frequency |
| `Fact_Prices` | A stock's daily open, high, low, close and volume |
| `Fact_Indices` | An index's daily trading observation |
| `Fact_Dividends` | A distribution record with its amount and available dates |
| `Fact_FinIS` | A company's income statement for a reporting period |
| `Fact_FinBS` | A company's balance sheet at a reporting date |
| `Fact_FinCF` | A company's cash flows for a reporting period |
| `Fact_Macro` | An economic observation and its availability date |

**Why dates matter:** a reporting period can end before the figures are published. The website uses dated statements released by the snapshot cutoff. The latest available income statement, balance sheet and cash flow report may therefore cover different periods.

## Model results

The research question was whether a stock's next monthly closing price would be higher than its current monthly close. The notebook builds one row per company and month, combining price momentum, volatility, trading activity, financial ratios, dividends, market benchmarks and macroeconomic indicators.

| Chronological split | Period | Company-months |
|---|---|---:|
| Training | July 2019 – December 2024 | 11,682 |
| Testing | January 2025 – September 2026 | 3,717 |
| Archived scoring snapshot | October 2026, targeting November 2026 | 177 |

The notebook compares individual classifiers, tuned variants and ensembles. **LightGBM** achieved the highest observed test ROC AUC.

| Metric | Reported result |
|---|---:|
| ROC AUC | 0.603 |
| Accuracy | 56.7% |
| Always-up baseline accuracy | 54.9% |
| Precision | 60.1% |
| Recall | 63.4% |
| F1 score | 61.7% |

Accuracy exceeded the baseline by about **1.8 percentage points**. The model was selected using test performance, so these results are not an independent evaluation of the selected model on a new period. The archived outputs concern **price direction**, not future corporate earnings, return size or current investment opportunities.

## Run locally

### 1. Explore the finished outputs

Download the relevant file before opening it. GitHub's HTML source view does not run the application.

| File | How to use it |
|---|---|
| `EGX_Insights_Navigation.html` | Open the standalone investor and company website in a modern browser. The data, charts and fonts are embedded. |
| `EGX_Dashboard.html` | Open the Python-generated market and machine-learning dashboard in a browser. |
| `EGX.ipynb` | Inspect the analytical workflow in Jupyter. Re-running the database cells requires the setup below. |

The website and exported dashboard can be used without running Python or SQL Server. External links require internet access.

### 2. Reproduce the Python analysis

Clone the parent repository and enter the project folder:

```bash
git clone https://github.com/nhahub/NHA-5-224.git
cd NHA-5-224/EGX_Project
```

Create a virtual environment:

```bash
python -m venv .venv
```

Activate it with `.venv\Scripts\activate.bat` in Windows Command Prompt or `source .venv/bin/activate` in macOS/Linux. Then install the notebook dependencies:

```bash
python -m pip install jupyterlab numpy pandas matplotlib plotly sqlalchemy pyodbc scikit-learn xgboost lightgbm joblib
jupyter lab
```

1. Prepare a local SQL Server database named `EGX_DB` or use an existing project database. Load the 11 tables above under the `dbo` schema. The notebook reads SQL tables, not the CSV filenames directly.
2. Install a compatible Microsoft SQL Server ODBC driver. The supplied notebook defaults to `ODBC Driver 17 for SQL Server`.
3. Open `EGX.ipynb`. Review `Settings` for server, database, driver, authentication and output folder. Keep credentials out of version control.
4. Run the setup and loading cells first. Check the table names, record counts and date ranges before training.
5. Run the remaining cells in order to regenerate analysis outputs. Training and tuning results can differ across software versions.

> **Before running the export cell:** the notebook uses `if_exists="replace"` for `ML_Predictions` and `ML_Model_Metrics`. Use a development database or disable those writes if you need to preserve existing results.

The notebook exports model metrics, predictions, feature importance, backtest data, interactive dashboards and a serialized model. Re-running it does not automatically rebuild the standalone website.

## Reading the results responsibly

- **Coverage:** The 177 companies are the research universe, not necessarily every security listed on the exchange. EGP affordability filters exclude the USD-quoted stock.
- **Dividends:** The historical yield proxy uses dated coupon amounts and closing prices. Missing records do not establish that no dividend was paid.
- **Comparability:** Broad sector medians can combine different business structures. Check statement periods, currencies and reporting conventions before interpreting a gap.
- **Portfolio risk:** Simulations use fixed share quantities and common historical trading dates. They exclude trading costs, dividends and taxes unless explicitly noted.
- **Scope:** This is an educational research project, not a live trading service or personalized investment advice.

## Team

| Contributor | Role and contributions |
|---|---|
| **Jana Elhossen Mostafa Mohamed** | Team Lead · Data sourcing and scraping, Power BI, DAX, SQL Server and SQL Explorer, Python, machine learning, Excel, documentation and presentation |
| **Asmaa Elshahat Othman Elsaid** | Project concept, Power BI data preparation, modeling and visualization, Python data reduction |
| **Mariam Medhat Moawad Hussien** | Tableau analysis, dashboards and visual storytelling |

**Instructor:** Eng. Ammar Mostafa
