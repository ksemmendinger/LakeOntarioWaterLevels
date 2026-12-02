#!/usr/bin/env python3
import io

import pandas as pd
import requests
from bs4 import BeautifulSoup

URL = "https://www.waterlevels.gc.ca/en/water-levels-forecast"

r = requests.get(URL)

# ensure that status code is ok
if r.status_code != 200:
    raise requests.ConnectionError("received {} status code".format(r.status_code))

soup = BeautifulSoup(r.text, features="lxml")

sibbling_el = soup.find(id="lake-ontario")
if sibbling_el is None:
    raise ValueError("no element with id 'lake-ontario' on the page")

table = next(sibbling_el.parents)

# read html into DataFrame
df = pd.read_html(io.StringIO(str(table)))[0]

# convert month data into datetime objects
df.Month = pd.to_datetime(df.Month)


rename_cols = {"5%": "0.05", "Most probable": "0.5", "95%": "0.95"}
new_col_names = list(rename_cols.values())

df = df.rename(columns=rename_cols)

df[new_col_names] = (
    df[new_col_names]
    .apply(lambda s: s.str.replace(r"\s*\(.*$", "", regex=True))
    .apply(pd.to_numeric, downcast="float")
)

next_month = pd.Timestamp.now().to_period("M") + 1
next_month_df = df[df["Month"].dt.to_period("M") == next_month]
if len(next_month_df) != 1:
    raise ValueError(f"expected one row for {next_month}, found {len(next_month_df)}")

next_month_df["Month"] = next_month_df.Month.dt.month_name().str.upper()

next_month_df.columns = next_month_df.columns.str.upper()

output_json = next_month_df.squeeze().to_json(double_precision=2)


with open("lake_ontario_water_level_forecast.json", "w") as f:
    f.write(output_json)
