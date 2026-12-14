# Beyond the Ticker | EGX Insights

**Egyptian Exchange research for investors and listed companies** · DEPI Graduation Project

[Project on GitHub](https://github.com/nhahub/NHA-5-224/tree/main/EGX_Project) · [Quick start](#quick-start) · [Video guide](#video-guide) · [Investor demo](#investor-demo) · [Company demo](#company-demo) · [Model results](#model-results) · [Run locally](#run-locally) · [Team](#team)

**What does a rising stock price leave out?** At the close on 29 October 2026, **134 of 177 stocks** in our dataset were above their year-earlier prices. Only **27** were above their month-earlier prices. Even a simple question like “How did the market perform?” depends on the time horizon.

EGX Insights connects prices with financial statements, dividends, sector benchmarks and economic indicators. Investors can screen stocks against their own criteria. Company teams can compare their results with peers and test how changes in revenue, costs or cash flow would affect their financial position.

| Companies | Sectors | Daily price records | Trading sessions | Observed trading dates |
|---:|---:|---:|---:|---|
| 177 | 19 | 335,946 | 1,898 | 2 Jan 2019 – 29 Oct 2026 |

## Quick start

Download the file you want to explore. For HTML files, open the downloaded copy in a browser rather than viewing its source on GitHub. The website and exported dashboard run without a local Python environment or SQL Server connection.

| Start with | File | What you can do |
|---|---|---|
| Interactive website | `EGX_Insights_Navigation.html` | Choose the Investor or Company desk. Try the examples below. |
| Project presentation | `Beyond_The_Ticker_Full.mp4` | Follow the full walkthrough in Egyptian Arabic with English on-screen titles. |
| Documentation | `Beyond_The_Ticker_Documentation_Updated.html` | Trace a metric to its calculation, inspect the data model or explore the Website chapter. |
| Python dashboard | `EGX_Dashboard.html` | Explore market breadth, drawdowns, model comparisons and archived predictions. |
| Analysis notebook | `EGX.ipynb` | Inspect the analysis or [reproduce it locally](#run-locally). |

## Video guide

**Beyond the Ticker** · 18:03 · Full HD (1920 × 1080) · 24 fps · 17 chapters

<!-- When a public video URL is available, turn the title above into a link. -->
Jump to **04:41** for the dashboards, **09:30** for SQL and Python, or **12:45** for the website. The investor walkthrough starts at **13:55** and the company walkthrough at **15:21**.

<details>
<summary><strong>Browse all 17 chapters</strong></summary>

Times are rounded down to the start of each second.

| Start | Chapter | What to look for |
|---:|---|---|
| 00:00 | Introduction | Why prices alone leave important questions unanswered |
| 02:02 | Data preparation | Collection, reduction, cleaning and the Galaxy Schema |
| 04:41 | Power BI | Trace a sector move to individual stocks, tooltips and company details |
| 06:57 | Tableau | Compare trading activity with corporate financial performance |
| 08:06 | Excel | Explore sectors, macroeconomic conditions and company fundamentals |
| 09:30 | SQL Server | Turn business questions into reusable queries |
| 10:27 | SQL Explorer | Search, edit, run and build queries; inspect charts and export results |
| 10:53 | Python | Connect to SQL Server and examine market breadth and drawdowns |
| 11:33 | Machine learning | Compare models for next-month closing price direction |
| 12:02 | Predictions | Filter the archived signals by sector and probability |
| 12:45 | EGX Insights website | See why an investor and a company need different views |
| 13:55 | Investor desk | Build a shortlist with a hypothetical EGP 50,000 budget |
| 15:01 | Portfolio Lab | Test a 10% price shock on the invested amount |
| 15:21 | Company desk | Compare peers and identify financial review priorities |
| 16:21 | Scenario Lab | Compare reported figures with simulated outcomes |
| 16:59 | Closing | Return to the question that started the project |
| 17:38 | Beyond the Ticker | The people and businesses behind the numbers |

</details>

## Explore the website

Use **Ctrl + K** or **⌘ + K** to search for a company or tool. Switch between light and dark themes, save notes and build a watchlist. Preferences and saved research stay in the current browser.

### Investor demo

**Which stocks match my criteria, and why?** Reproduce the shortlist shown in the presentation:

1. Open **Investor → Discover → Find my stocks**. Enter **EGP 50,000** and choose **Balanced**.
2. Select **Moderate relative** risk, a **Medium** research horizon and **Any liquidity**.
3. Leave all sectors available, select no individual tickers and enable **Require a dated dividend record in last 12 months**.
4. Generate the shortlist. The saved dataset returns **51 matches**. Turn off the dividend filter to see how that single choice changes the result to **118**.

| Ticker | Company | Preference fit |
|---|---|---:|
| ZMID | Zahraa Maadi Investment & Development | 80/100 |
| COMI | Commercial International Bank – Egypt | 76/100 |
| HELI | Heliopolis Housing | 75/100 |

Open **ZMID** to inspect its net margin, traded value and volatility. At the recorded close of **EGP 6.63**, the full budget would cover up to **7,541 whole shares** before fees. That is an affordability calculation, not a suggested allocation.

**Compare stocks** shows up to three companies side by side. **Dividends** estimates historical cash distributions for a chosen share count. **Portfolio risk** compares a hypothetical portfolio with EGX30 and shows drawdowns and correlations.

<details>
<summary><strong>Reproduce the Portfolio Lab example</strong></summary>

In **Portfolio → Portfolio lab**, enter the same EGP 50,000 budget, set fees to zero and add the following hypothetical positions.

| Ticker | Shares | Historical close (EGP) | Position value (EGP) |
|---|---:|---:|---:|
| ZMID | 1,700 | 6.63 | 11,271.00 |
| COMI | 180 | 120.47 | 21,684.60 |
| HELI | 950 | 6.47 | 6,146.50 |
| **Total invested** | | | **39,102.10** |

The remaining **EGP 10,897.90** is unallocated. A uniform 10% fall reduces the value of the positions by **EGP 3,910.21**, not EGP 5,000, because the unallocated cash is not exposed to the price shock.

</details>

### Company demo

**Can a profitable company still face cash pressure?** Open **Company → Company overview** and select **ASCM — ASEC Co. for Mining**. For the reporting period ending 30 June 2026, the company recorded **EGP 73.61 million in net income** and **negative EGP 199.75 million in operating cash flow**.

| Tool | Question to investigate |
|---|---|
| **Peer comparison** | How do margins, liquidity and leverage compare with other companies in the sector? |
| **Strategic review** | Could collection timing, working capital or one-off cash uses explain the gap between profit and operating cash flow? |
| **Dividends** | Are the dated distribution and cash-flow records sufficient to assess payout coverage? |
| **Scenario Lab** | What happens to net income and net margin if revenue and costs change? How much operating cash remains under stress? |

In **Planning → Scenario lab**, change one assumption at a time and compare the result with the reported figures. The simulator approximates costs as revenue minus net income and applies cash-flow stress separately. It is a sensitivity test, not a full accounting forecast.

> **Three different outputs:** A website fit score measures how closely a stock matches selected preferences. The Python model estimates next-month price direction. A scenario shows the arithmetic effect of chosen assumptions. An 80/100 match does not mean an 80% chance of profit.

## Market findings

| Lookback at 29 Oct 2026 | Stocks with price gains | Share of sample | Median price change |
|---|---:|---:|---:|
| 1 month | 27 of 177 | 15.3% | −10.31% |
| 12 months | 134 of 177 | 75.7% | +24.86% |

The median stock gained over the year but declined over the latest month. To investigate whether a short-term fall was specific to one company, compare its return with its sector and the share of the market that rose over the same period.

Each company counts once, regardless of market capitalization. These figures come from the exported company returns and exclude dividends. They are not index returns.

## How the project fits together

```mermaid
flowchart TD
    A["Prices, statements, dividends and economic releases"] --> B["Python collection, reduction and cleaning"]
    B --> C["Prepared datasets"]
    C --> D["Power Query and Power BI"]
    C --> E["Tableau and Excel"]
    C --> F["SQL Server: EGX_DB"]
    F --> G["SQL Explorer"]
    F --> H["Python analysis and machine learning"]
    H --> I["Interactive Python dashboard"]
    H --> J["EGX Insights website"]
    C --> J
```

| Component | What it contributes |
|---|---|
| **Python and Power Query** | Remove redundant fields, standardize symbols, dates and data types, and check duplicates and missing values. |
| **Power BI** | 79 DAX measures and 10 report pages: six main pages, three detail views and one tooltip page. |
| **Tableau** | A landing page connects market activity with corporate financial performance. |
| **Excel** | Three analytical views cover markets and sectors, economic indicators and company fundamentals. |
| **SQL Server** | 30 documented queries across seven areas: overview, prices, financials, dividends, indices, macroeconomics and data quality. |
| **SQL Explorer** | A desktop query library, SQL editor and visual query builder with tables, charts and CSV export. |
| **Python and Plotly** | Monthly features, classifier comparisons, historical evaluation and interactive market research. |
| **Website** | A self-contained HTML, CSS and JavaScript application with separate investor and company workspaces. |

## Data sources

The project uses a fixed historical snapshot. Coverage and publication dates vary by series.

| Data domain | Sources documented by the team |
|---|---|
| Daily stock prices and trading volume | TradingView and TradeGlob |
| Company profiles and industry classifications | TradingView Scanner API |
| Index benchmarks | EGX and market data providers: EGX30, EGX70 EWI and EGX100 EWI |
| Financial statements | Leviathan API |
| Dividends and corporate actions | FoudaLens |
| Economic indicators | Central Bank of Egypt, CAPMAS and the World Bank |

## Data model

The **Galaxy Schema** connects seven fact tables through four shared dimensions. Company identifiers link stock prices, dividends and the three financial statements. A common date dimension lets analysts compare those series with market indices and economic observations.

<details>
<summary><strong>View the 11 SQL tables and prepared row counts</strong></summary>

| Table in `EGX_DB` | Rows | What one record represents |
|---|---:|---|
| `Dim_Company` | 177 | A company, ticker, sector, industry and quotation currency |
| `Dim_Date` | 2,861 | A calendar date and its reporting attributes |
| `Dim_Index` | 3 | A market benchmark |
| `Dim_Macro` | 20 | An economic indicator, unit and publication frequency |
| `Fact_Prices` | 335,946 | A stock's daily open, high, low, close and volume |
| `Fact_Indices` | 5,363 | An index observation on a trading date |
| `Fact_Dividends` | 639 | A distribution record with its amount and available dates |
| `Fact_FinIS` | 5,236 | A company's income statement for a reporting period |
| `Fact_FinBS` | 5,255 | A company's balance sheet at a reporting date |
| `Fact_FinCF` | 5,188 | A company's cash flows for a reporting period |
| `Fact_Macro` | 8,429 | An economic observation and its availability date |

Counts refer to the prepared CSV files, excluding headers. The calendar includes non-trading dates, so its row count differs from the 1,898 trading sessions.

</details>

**Why dates matter:** a reporting period can end before a company publishes its results. The website uses dated statements available by the snapshot cutoff. The most recent income statement, balance sheet and cash flow report can therefore cover different periods.

## Model results

**Will a stock close higher next month?** The notebook builds one row per company and month, combining price momentum, volatility, trading activity, financial ratios, dividends, market benchmarks and macroeconomic indicators.

| Chronological split | Period | Company-months |
|---|---|---:|
| Training | July 2019 – December 2024 | 11,682 |
| Testing | January 2025 – September 2026 | 3,717 |
| Archived scoring snapshot | October 2026, targeting November 2026 | 177 |

The notebook compares individual classifiers, tuned variants, soft voting and stacking. **LightGBM** achieved the highest observed test ROC AUC.

| ROC AUC | Accuracy | Always-up baseline | Precision | Recall | F1 score |
|---:|---:|---:|---:|---:|---:|
| 0.603 | 56.7% | 54.9% | 60.1% | 63.4% | 61.7% |

Accuracy exceeded the baseline by **1.8 percentage points**. The team selected the model using test-period performance. A later, untouched period would be needed to evaluate the selected model independently.

The October snapshot classified **30 strong** signals (above 55% probability of a higher close), **66 neutral** signals (above 45% through 55%) and **81 weak** signals (45% or below). These labels do not predict corporate earnings or the size of a price move.

## Run locally

<details>
<summary><strong>Reproduce the Python analysis with SQL Server</strong></summary>

Clone the parent repository and enter the project folder:

```bash
git clone https://github.com/nhahub/NHA-5-224.git
cd NHA-5-224/EGX_Project
python -m venv .venv
```

Activate the environment with `.venv\Scripts\activate.bat` in Windows Command Prompt or `source .venv/bin/activate` on macOS/Linux. Then install the notebook dependencies and launch JupyterLab:

```bash
python -m pip install jupyterlab numpy pandas matplotlib plotly sqlalchemy pyodbc scikit-learn xgboost lightgbm joblib
jupyter lab
```

1. Prepare a local SQL Server database named `EGX_DB` or use an existing project database. Load the 11 tables under the `dbo` schema. The notebook reads SQL tables, not CSV files directly.
2. Install a compatible Microsoft SQL Server ODBC driver. The notebook defaults to `ODBC Driver 17 for SQL Server`.
3. Open `EGX.ipynb`. Review `Settings` for the server, database, driver, authentication and output folder. Keep credentials out of version control.
4. Run the setup and loading cells. Compare table counts and date ranges with the prepared data before training.
5. Run the remaining cells in order. Training and tuning results can vary across software versions.

> **Before exporting:** the notebook uses `if_exists="replace"` for `ML_Predictions` and `ML_Model_Metrics`. Use a development database or disable those writes to preserve existing results.

The notebook exports model metrics, predictions, feature importance, backtest data, interactive dashboards and a serialized model. Running it does not automatically rebuild the standalone website.

</details>

## Reading the results responsibly

- **Coverage:** The 177 companies represent the project's research universe, not every security on the exchange. EGP affordability filters exclude the one USD-quoted stock.
- **Dividends:** Historical yield estimates use dated coupons and closing prices. A missing record does not establish that no dividend was paid.
- **Comparability:** Check statement periods, currencies and business structures before interpreting a gap against a sector median.
- **Portfolio risk:** Historical simulations use fixed share quantities and common trading dates. Costs, dividends and taxes are excluded unless explicitly stated.
- **Scope:** This educational project does not provide live quotes, execute trades or offer personalized investment advice.

## Team

| Contributor | Role and contributions |
|---|---|
| **Jana Elhossen Mostafa Mohamed** | **Team Lead** · Data sourcing, scraping and collection; Power BI cleaning, modeling, DAX and visualization; SQL Server and SQL Explorer; Python, machine learning and dashboard development; Excel; **website design and development for both investor and company workspaces**; documentation, infographic and video presentation. |
| **Asmaa Elshahat Othman Elsaid** | Project concept, Power BI data preparation, modeling and visualization, and Python data reduction. |
| **Mariam Medhat Moawad Hussien** | Tableau analysis, dashboard development and visual storytelling. |

**Instructor:** Eng. Ammar Mostafa
