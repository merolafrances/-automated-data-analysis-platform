# Automated Data Analysis & Visualization Platform

A web application that takes any CSV or Excel dataset and runs the whole analysis
workflow on it without changing a single line of code: quality checks, cleaning,
exploratory analysis, charts, preprocessing and export.

Built with Python, Pandas and Streamlit.

## What it does

The app has seven sections:

| Section | What it gives you |
| --- | --- |
| Dashboard | Dataset dimensions, numeric/text column counts, missing cells, duplicate rows, memory use, an automatic quality report and a per-column quality table |
| Data Explorer | First and last rows, detected column types, numeric-looking text columns, descriptive statistics |
| Data Cleaning | Whitespace stripping, case normalisation, numeric conversion, duplicate removal, IQR outlier capping, negative-value fixing, missing-value handling, with a log of every decision |
| Exploratory Analysis | Descriptive statistics (mean, median, mode, standard deviation, min, max), frequency distributions, group-by aggregation, correlation matrix |
| Visualization | Histogram, bar chart, pie chart, box plot, scatter plot, line chart and correlation heatmap, each with a PNG download |
| Preprocessing | Label encoding, one-hot encoding, StandardScaler and MinMaxScaler on a separate numeric copy |
| Export & Download | Cleaned data as CSV or Excel, generated charts as PNG, and a full PDF analysis report |

## How it works with any dataset

Nothing about the columns is hard-coded. Column types are detected at load time,
numeric-looking text columns are recognised, categorical columns are found by their
number of distinct values, and every control in the app is populated from whatever
the uploaded file actually contains.

## Requirements

Python 3.10 or newer.

```
pip install -r requirements.txt
```

## How to run

```
python -m streamlit run app.py
```

Then open the address Streamlit prints, upload a CSV or Excel file from the sidebar
and press **Load dataset**.

## Project structure

```
project/
  app.py                  the Streamlit application, one block per section
  core/
    loading.py            reading CSV/Excel, column type detection
    quality.py            dataset summary, quality checks, per-column report
    cleaning.py           every cleaning operation plus the missing-value rules
    eda.py                descriptive statistics, frequency tables, group-by, correlation
    charts.py             the seven chart types
    preprocessing.py      encoding and scaling
    report.py             the PDF report builder
  requirements.txt
```

## Testing on a new dataset

The application was tested on a dataset it had never seen during development,
as required by the project brief. A different dataset was uploaded with no code
change, and every section, chart and export worked on it directly.

## Notes on missing values

Missing numeric values are filled with the column median, missing categorical values
with the column mode, and a flag column is kept for every column that was imputed so
the original state can be traced. Outlier capping uses the IQR rule and can be applied
per column.
