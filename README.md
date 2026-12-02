# Meridian · Merchandise Intelligence

Meridian is a five-page Streamlit dashboard for the supplied women’s clothing review catalogue. It helps merchandising and QA teams identify underperforming products, compare sizing and quality concerns, inspect customer evidence, and evaluate whether age segments warrant separate action.

![Executive Overview with catalogue metrics](docs/screenshots/overview.png)

## Run locally

Use Python 3.11 or newer. From the project directory on Windows, run these PowerShell commands. Calling the environment’s interpreter directly also works when activation scripts are restricted.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
```

On macOS or Linux use the following commands.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
streamlit run app.py
```

Keep `Women Dresses Reviews Dataset .csv` in the root or in `data/`. The filename includes a space before the extension. The application reads the existing copy, validates its columns, and caches the cleaned reviews and theme flags. Source file changes invalidate the ingestion cache. The proposal PDF accompanies the project as its research specification.

## Investigate the catalogue

| Workspace | What to do |
|---|---|
| Executive Overview | Read catalogue KPIs, the three-star recommendation split and the lowest eligible adjusted product rating. |
| Class Health | Sort class metrics, compare two classes, inspect uncertainty, and use the class and topic selectors beneath the heatmap to open matching reviews. |
| Product Radar | Compare raw and adjusted ratings, click a point or select an ID, read helpful reviews, and export a session watchlist. |
| Voice of Customer | Compare topic prevalence and severity, explore unigrams and bigrams, isolate three-star reviews and export reproducible annotation samples. |
| About the Data | Inspect the data dictionary, cleaning audit, benchmark checks, statistical assumptions and limitations. |

Global filters combine across fields using AND and within each multiselect using OR. Division, department and class choices cascade as you edit. **Apply filters** commits the draft across all pages. Summary chips remove individual applied constraints. The About page always reports full-source validation. Product ID and review searches use literal substrings. Evidence controls further narrow the selected population. Topic prevalence always uses review bodies with text.

**Example investigation.** Select Dresses in the global class filter and apply it. In Product Radar choose Sizing complaint under Products mentioning, keep 30 minimum reviews, and rank lowest first. The first three IDs are 1084, 1079 and 1087. This ranks each product across its selected reviews and requires at least one sizing mention. A global sizing-topic filter would instead rank only reviews mentioning sizing.

**Class evidence.** At the default 300-review heatmap threshold, Blouses, Lounge and Knits have the highest sheerness shares, respectively 8.58%, 6.88% and 5.75% of eligible review bodies. Select a class and the sheerness theme to inspect the matches.

**Three-star evidence.** In Voice of Customer choose Three-star reviews to compare the recommendation groups. In Review evidence choose Not recommended to read or download that subset. Change Prior strength in the sidebar to inspect sensitivity of the product ranking. Reset catalogue filters to recover all 23,465 reviews.

## Methods and validation

Pandas and NumPy prepare the catalogue. Plotly renders the charts. SciPy and Statsmodels provide uncertainty estimates and association analysis. Scikit-learn builds a cached sparse document-term index. All review processing runs locally on the Streamlit host.

The supplied CSV has 23,486 rows and eleven columns. Removing 21 substantive duplicates yields 23,465 reviews of 1,206 products. Mean rating is 4.19535478 stars, 82.2203% recommend, and 10.2578% give one or two stars. Median age is 41. There are 139 products with 30 or more reviews, 825 missing bodies, 3,789 missing titles and 14 missing classifications.

With 20 prior reviews and a 30-review minimum, the five lowest adjusted product IDs are 1084, 986, 1079, 838 and 870. Rating shrinkage always uses the full cleaned mean. Changing the comparison baseline changes the reference and benchmark gaps.

The dictionary flags sizing in 4,075 of 22,640 text reviews (18.0%, mean 4.05 stars) and quality in 689 (3.0%, mean 2.81). The proposal reports 12.3% sizing and approximately 3.17 stars for quality. Its exact expressions are unavailable. This implementation includes size-up/down advice, uses explicit local negation and measures prevalence among nonblank bodies. Exact attribution of the difference would require the original flags. Human annotation remains pending. Dates, prices, product names, reviewer IDs and verified returns are unavailable. [Detailed methodology](docs/methodology.md)

## Project files

| Path | Contents |
|---|---|
| `app.py` | Entry point, navigation and persistent analysis settings |
| `views/` | Five analytical workspaces |
| `components/` | Cascading filters, shared charts, KPI cards and review evidence |
| `utils/` | Cleaning, aggregation, theme dictionary, cached language analysis and statistics |
| `.streamlit/config.toml`, `assets/styles.css` | Theme, typography and layout |
| `tests/` | Numeric, text, export and Streamlit interaction tests |
| `docs/` | Methods and screenshots of each page |

## Verify the installation

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m pip check
```

On macOS or Linux, use `python -m pytest -q` and `python -m pip check` inside the activated environment. Tests use the supplied CSV for the proposal benchmarks. Additional synthetic edge cases cover missing text, duplicate identifiers, invalid ratings, negation and single-review intervals.

## Streamlit Community Cloud

Place the project and its distributable CSV in a GitHub repository accessible to your Streamlit account. In the Community Cloud workspace create an app, select the repository and branch, specify `app.py` as the entry point and select a compatible Python version in Advanced settings. The root requirements file supplies dependencies. After deployment, open About the Data to verify the baseline. No application secrets or external database are required. [Streamlit deployment guide](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy)
