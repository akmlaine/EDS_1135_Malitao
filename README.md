# Corby · Effluent temperature archive

**How often was the next sample cooler, and how quickly did the temperature change between visits?** This Flask research app follows the final effluent outlet at Corby Sewage Treatment Works. Explore the readings, replay sampling visits and download the data behind each chart.

**Alaine Kate Malitao** · BSECE1C · Computer Programming 1 · IND-03

![Home page of the Corby effluent research app](docs/screenshots/home.jpg)

## Explore the archive

| View | What you can do |
| --- | --- |
| **Home** | Try the two-visit rate calculator and switch between source and calculated fields. |
| **Dashboard** | Refresh the approved dataset, review retained readings and compare the three interval groups. |
| **Analysis** | Inspect monthly means, read chart findings, replay both animations and export the results. |
| **Methodology** | Check the study filter, equations and statistical conventions. |

![Temperature explorer with the monthly temperature curve and cooling and warming interval counts](docs/screenshots/explorer.jpg)

## Three views of one outlet

The bundled study covers **646 readings** from **7 January 2000 to 27 October 2026**. They form **645 intervals**. Of these, **314 cooled**, **316 warmed** and **15 had the same recorded temperature**. Teal marks cooling, violet marks warming and slate marks unchanged intervals in the rate histogram and playback.

![Temperature trend with the lowest and highest observations marked](docs/screenshots/temperature-trend.png)

| Where do the interval rates cluster? | Which months have warmer readings? |
| --- | --- |
| [![Histogram of signed rates across all intervals](docs/screenshots/interval-rates.png)](docs/screenshots/interval-rates.png) | [![Monthly temperature distributions with medians and outliers](docs/screenshots/seasonal-spread.png)](docs/screenshots/seasonal-spread.png) |

> [!NOTE]
> Each rate is the difference between two recorded temperatures divided by the elapsed time in days. A short gap can produce a large rate. The outlet temperature between visits is unknown.

## Dataset and tools

The Environment Agency Water Quality Archive supplies the observations for **AN-CORBY** under the Open Government Licence. The project uses Python, Flask, Jinja, SQLite, Flask-Login, Flask-WTF and Flask-SQLAlchemy. NumPy and pandas compute the statistics. Matplotlib renders the figures, and Plotly produces the self-contained HTML players. [Dataset and licence](https://environment.data.gov.uk/dataset/8034d47a-ba8a-4978-aca0-bd5d6e870536)

The Activity 10 foundation supplies the account model, shared templates, registration and sign-in. The research application adds optional profile pictures, protected analysis, versioned exports and chart playback.

## Run locally

1. Open a terminal in the project directory. On macOS or Linux, create the project environment and install the dependencies.

   ```bash
   python3 -m venv .venv
   ./.venv/bin/python -m pip install -r requirements.txt
   ```

2. On first setup, generate a private signing key in a local `.env` file. Skip this step if your project already has a configured key. Flask uses the same key across restarts to validate sessions and form submissions.

   ```bash
   (
     umask 077
     set -C
     ./.venv/bin/python -c 'import secrets; print("SECRET_KEY=" + secrets.token_hex(32))' > .env
   )
   ```

   The application also accepts `SECRET_KEY` from the process environment. Keep the key private and exclude `.env` and `eds_database.db` from submissions. Changing the key signs users out.

3. In each new terminal, activate the project's virtual environment. Start or restart the app with `python app.py`.

   ```bash
   source .venv/bin/activate
   python app.py
   ```

4. Open [the local app](http://127.0.0.1:5000/). Press **Control + C** in the same terminal to stop the server. The app initializes the SQLite account tables on startup. Select **Create account** to register, then sign in to open the dashboard. Select **Sign Out** in the navigation to end the session and open the confirmation page.

The tested environment uses Python 3.14. The versions in `requirements.txt` were checked in a separate virtual environment.

## Refresh and verify the research results

Sign in, open **Dashboard**, and select **Refresh Results**. The action reads the archived Environment Agency CSV in `data/original/Corby_Final_Effluent_Temperature.csv`. It works offline. The earlier project copy remains in `data/`. If setting up without the archive, run `./.venv/bin/python verify_dataset.py` once to acquire it from the provider. The acquisition script preserves source values and leaves an existing archive in place.

The IND-03 study selects AN-CORBY final sewage effluent, water temperature in Celsius, from 7 January 2000 through 27 October 2026 inclusive. Conversion counts cover the input. Rows are then excluded in order for missing required values, failed conversions, filter mismatches, exact duplicates, conflicting observation IDs, and ambiguous timestamps. Distinct records sharing a timestamp are excluded together to avoid arbitrarily ordering them. Valid readings are sorted before computing °C/day. The first reading contributes to temperature statistics and has no interval.

**Analysis → Data & downloads** shows the cleaning counts, the first eight retained readings, numerical tables, three static charts, and two playable charts. With the bundled source, expect 646 readings, 645 intervals, 314 cooling, 316 warming, and 15 unchanged. Compare the downloadable cleaned CSV and cleaning summary with the page. Open a download link after signing out to verify access protection.

The submission snapshot in `data/cleaned/Corby_Final_Effluent_Temperature.csv` matches the cleaned CSV used for the paper. For a new run, use **Analysis → Data & downloads → Cleaned readings and rates** to obtain that run’s cleaned CSV.

Each successful refresh publishes the CSVs, PNGs, and playable HTML under matching version folders in `outputs/tables/`, `outputs/static/`, and `outputs/animations/`. The app switches `outputs/current.json` only after the complete set is available. Identical results reuse the same files. A failed refresh keeps the previous results available.

The three static graphs are a temperature trend line, a rate histogram and a January–December boxplot of individual temperatures. In **Analysis → Animations**, each frame adds up to 20 chronological readings or intervals. The date axis covers the full study period throughout playback. Use the HTML download below each player for the two self-contained, offline playable exports.

## Statistical conventions

Temperature summaries use every retained reading. Elapsed time, temperature change, and rate summaries use consecutive readings with strictly positive elapsed time at the same final-effluent outlet in Celsius. Each interval counts once. Group temperatures use the ending reading of each interval. Monthly and yearly means use the reading counts for each period.

NumPy computes the arithmetic mean, median, sample standard deviation and sample variance. For n valid values, the mean uses n and the sample variance uses n − 1 (ddof = 1). Standard deviation has the original unit. Variance uses °C², days² or (°C/day)². Skewness is the unitless adjusted Fisher–Pearson coefficient from Pandas Series.skew(), reported for at least three nonconstant values. Pearson correlation uses complete pairs for each two variables. The matrix shows each pair count and explains undefined coefficients for insufficient pairs or constant paired values. Undefined statistics are blank in the CSV exports.

## Project structure

```text
EDS_1135_Malitao/
│
├── analysis/
│   ├── pipeline.py
│   ├── visualizations.py
│   ├── animations.py
│   └── interactive_animations.py
│
├── data/
│   └── Corby_Final_Effluent_Temperature.csv
│
├── outputs/
│   ├── static/
│   ├── animations/
│   └── tables/
│
├── static/
│   ├── css/
│   └── images/
│
├── templates/
│   ├── index.html
│   ├── signup.html
│   ├── signin.html
│   ├── signed_out.html
│   ├── dashboard.html
│   ├── about.html
│   └── analysis.html
│
├── app.py
├── models.py
├── forms.py
├── config.py
├── requirements.txt
├── convert_animations.py
└── README.md

```

## Interface assets

Home, the Dashboard header, Sign In and Create Account use an AI-generated clarifier illustration (`static/images/clarifier-hero.webp`). The sign-out photograph shows clarifiers at the Kailua Regional Wastewater Treatment Plant in Hawaiʻi. The Corby dataset is the source for the research results. The photograph is displayed with a responsive crop. [Wastewater Clarifiers by Roen Wainscoat](https://commons.wikimedia.org/wiki/File:Wastewater_Clarifiers.jpg) · [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)

The interface bundles Geist Sans and Geist Mono locally from Vercel’s geist 1.9.2 package. Their licence is included in `static/fonts/Geist-LICENSE.txt`. The sidebar and study icons use a local SVG sprite.
