import warnings
from datetime import datetime, timedelta
import pandas as pd
from statsmodels.tsa.arima.model import ARIMA
from statsmodels.tools.sm_exceptions import ConvergenceWarning

def generate_price_forecast(symbol: str, prices: list) -> list:
    df = pd.DataFrame(prices)
    if df.empty or "Symbol" not in df.columns:
        return []

    # Szűrés, időrend, tiszta numerikus sorozat (mesterséges ffill nélkül, hogy zárt piacnál ne fagyjon be)
    series = (
        df[df["Symbol"] == symbol]
        .assign(
            TimeStamp=lambda x: pd.to_datetime(x["TimeStamp"]),
            Price=lambda x: pd.to_numeric(x["Price"], errors="coerce"),
        )
        .dropna(subset=["TimeStamp", "Price"])
        .drop_duplicates("TimeStamp")
        .set_index("TimeStamp")["Price"]
        .sort_index()
    )

    # Ha zárva a piac és az összes utolsó ár ugyanaz, az ARIMA nem tud trendet számolni
    if len(series) < 10 or series.tail(10).nunique() == 1:
        last_price = round(float(series.iloc[-1]), 4) if not series.empty else 0.0
        return [{
            "Symbol": symbol,
            "TargetTimeStamp": (series.index[-1] + timedelta(minutes=15)) if not series.empty else datetime.now(),
            "PredictedPrice": last_price,
            "CurrentPrice": last_price,
            "LowerBound": last_price,
            "UpperBound": last_price,
            "GeneratedAt": datetime.now(),
        }]

    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", ConvergenceWarning)
            res = ARIMA(series.values, order=(1, 1, 1)).fit(method_kwargs={"maxiter": 200}).get_forecast(steps=1)

        pred = float(res.predicted_mean[0])
        low, high = map(float, res.conf_int(alpha=0.05)[0])

        return [{
            "Symbol": symbol,
            "TargetTimeStamp": series.index[-1] + timedelta(minutes=15),
            "PredictedPrice": round(pred, 4),
            "CurrentPrice": round(float(series.iloc[-1]), 4),
            "LowerBound": round(low, 4),
            "UpperBound": round(high, 4),
            "GeneratedAt": datetime.now(),
        }]
    except Exception as e:
        print(f"Hiba ({symbol}): {e}")
        return []