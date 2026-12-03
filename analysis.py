import pandas as pd
from scipy.stats import t as t_dist
import numpy as np 

def trendline(values, degree=1):
    # polynomial of the given degree, fitted to the values in day order
    x = np.linspace(0, 1, len(values))
    return pd.Series(np.polyval(np.polyfit(x, values, degree), x), index=values.index)


def chart_table(daily, anomalies, name, degree):
    # what the chart needs for one column: output, trend, anomaly yes/no, and the tests that found it
    found = anomalies[anomalies["mine"] == name].drop(columns=["mine", "output"])
    table = pd.DataFrame({"output": daily[name], "trend": trendline(daily[name], degree)})
    table["anomaly"] = table.index.isin(found.index)
    table["tests"] = [", ".join(found.columns[found.loc[day]]) if day in found.index else "none" for day in table.index]
    return table.reset_index()

def summary_stats(daily):
    #one row per mine (total too) mean, standard deviation, median, IQR
    q1 = daily.quantile(0.25)
    q3 = daily.quantile(0.75)
    stats = pd.DataFrame({
        "Mean": daily.mean(),
        "Std dev": daily.std(),
        "Median": daily.median(),
        "IQR": q3 - q1,
    })
    return stats.round(2)

def iqr_outliers(values, k=1.5):
    #IQR:value is an outlier if it is below Q1 - k*IQR or above Q3 + k*IQR
    q1 = values.quantile(0.25)
    q3 = values.quantile(0.75)
    iqr = q3 - q1
    return (values < q1 - k * iqr) | (values > q3 + k * iqr)


def zscore_outliers(values, limit=3.0):
    #z score: how many standard deviations a value is away from the mean
    z = (values - values.mean()) / values.std()
    return z.abs() > limit


def find_anomalies(daily, iqr_k, z_limit, ma_window, ma_percent, alpha):
    #run every test on every column (each mine and Total), keep the days where a test says "outlier"
    found = []
    for name in daily.columns:
        values = daily[name]
        table = pd.DataFrame({
            "mine": name,
            "output": values,
            "IQR": iqr_outliers(values, iqr_k),
            "Z-score": zscore_outliers(values, z_limit),
            "Z-score": zscore_outliers(values, z_limit),
            "Moving avg": moving_average_outliers(values, ma_window, ma_percent),
            "Grubbs": grubbs_outliers(values, alpha)
        })
        flagged = table.drop(columns=["mine", "output"]).any(axis=1)
        found.append(table[flagged])
    return pd.concat(found)

def moving_average_outliers(values, window=7, percent=50.0):
    # distance between a value and the average of the last `window` days, in percent of that average
    average = values.rolling(window, min_periods=1).mean()
    distance = (values - average).abs() / average * 100
    return distance > percent


def grubbs_outliers(values, alpha=0.05):
    #Grubbs' test checks one value at a time: the one farthest from the mean
    is_outlier = pd.Series(False, index=values.index)
    rest = values
    while len(rest) > 2 and rest.std() > 0:
        n = len(rest)
        distance = (rest - rest.mean()).abs()
        g = distance.max() / rest.std()
        t = t_dist.ppf(1 - alpha / (2 * n), n - 2)
        g_critical = (n - 1) / n ** 0.5 * (t ** 2 / (n - 2 + t ** 2)) ** 0.5
        if g <= g_critical:
            break
        farthest = distance.idxmax()
        is_outlier[farthest] = True
        rest = rest.drop(farthest)
    return is_outlier

def stack_table(daily, mines, limit=8):
    # tall table for the stacked chart; with more mines than colors, the last ones are added up as "Other"
    parts = daily[mines]
    if len(mines) > limit:
        parts = parts[mines[:limit - 1]].assign(Other=parts[mines[limit - 1:]].sum(axis=1))
    tall = parts.reset_index().melt("date", var_name="mine", value_name="output")
    tall["order"] = tall["mine"].map({name: i for i, name in enumerate(parts.columns)})
    return tall

def day_details(values, ma_window):
    #numbers behind the tests for every day:z-score, moving average and the distance from it in percent
    average = values.rolling(ma_window, min_periods=1).mean()
    return pd.DataFrame({
        "z_score": (values - values.mean()) / values.std(),
        "average": average,
        "distance": (values - average) / average * 100,
    })