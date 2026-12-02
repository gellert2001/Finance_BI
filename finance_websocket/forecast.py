from datetime import datetime, timedelta
import pandas as pd
from pymongo import MongoClient
from statsmodels.tsa.arima.model import ARIMA

from datetime import datetime, timedelta
import pandas as pd
from statsmodels.tsa.arima.model import ARIMA


def generate_price_forecast(symbol: str, prices: list) -> list:
    df = pd.DataFrame(prices)
    if df.empty or "Symbol" not in df.columns:
        return []

    # Szűrés, időrend, 15 perces sűrítés egyetlen láncolt lépésben
    series = (
        df[df["Symbol"] == symbol]
        .assign(
            TimeStamp=lambda x: pd.to_datetime(x["TimeStamp"]),
            Price=lambda x: pd.to_numeric(x["Price"], errors="coerce"),
        )
        .drop_duplicates("TimeStamp")
        .set_index("TimeStamp")["Price"]
        .sort_index()
        .resample("15min")
        .mean()
        .ffill()
        .bfill()
    )

    if len(series) < 5:
        return []

    try:
        res = ARIMA(series, order=(1, 1, 1)).fit().get_forecast(steps=1)
        pred = float(res.predicted_mean.iloc[0])
        low, high = map(float, res.conf_int(alpha=0.05).iloc[0])

        return [{
            "Symbol": symbol,
            "TargetTimeStamp": series.index[-1] + timedelta(minutes=15),
            "PredictedPrice": round(pred, 4),
            "LowerBound": round(low, 4),
            "UpperBound": round(high, 4),
            "GeneratedAt": datetime.now(),
        }]
    except Exception as e:
        print(f"Hiba ({symbol}): {e}")
        return []
