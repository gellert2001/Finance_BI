from datetime import datetime, timedelta
import pandas as pd
from pymongo import MongoClient
from statsmodels.tsa.arima.model import ARIMA


def generate_price_forecast(
    symbol: str, client: MongoClient, steps_ahead: int = 15
):
  db = client["finance_data"]
  company_col = db["company_data"]
  forecast_col = db["forecasts"]

  # 1. Utolsó 60-120 perc adatainak lekérése
  cursor = company_col.find({"Symbol": symbol}).sort("TimeStamp", -1).limit(100)
  historical_data = list(cursor)

  if len(historical_data) < 30:
    print(f"⚠️ Nincs elég adat a(z) {symbol} előrejelzéséhez.")
    return

  # DataFrame összeállítása és időrendbe rendezése
  df = pd.DataFrame(historical_data)
  # 2. Időbélyegek konvertálása és index beállítása
  df["TimeStamp"] = pd.to_datetime(df["TimeStamp"])
  df = df.sort_values("TimeStamp")

# Duplikált időbélyegek kiszűrése
  df = df.drop_duplicates(subset=["TimeStamp"])

# BIZTOSÍTÁS: A Price oszlop átalakítása számmá (float)
  df["Price"] = pd.to_numeric(df["Price"], errors="coerce")

# Index beállítása
  df.set_index("TimeStamp", inplace=True)

# 3. Kifejezetten CSAL A 'Price' OSZLOP resample-elése
  prices = df["Price"].resample("1min").mean().ffill().bfill()

  try:
    # 2. ARIMA(1,1,1) Modell illesztése az áradatokra
    model = ARIMA(prices, order=(1, 1, 1))
    model_fit = model.fit()

    # 3. Előrejelzés a következő X percre konfidencia-intervallummal
    forecast_res = model_fit.get_forecast(steps=steps_ahead)
    predicted_means = forecast_res.predicted_mean
    conf_int = forecast_res.conf_int(alpha=0.05)  # 95%-os megbízhatósági sáv

    last_timestamp = prices.index[-1]

    # 4. Eredmények elmentése a MongoDB-be
    for i in range(steps_ahead):
      future_time = last_timestamp + timedelta(minutes=i + 1)
      pred_val = float(predicted_means.iloc[i])
      lower_val = float(conf_int.iloc[i, 0])
      upper_val = float(conf_int.iloc[i, 1])
      print(prices.tail(20))
      forecast_doc = {
          "Symbol": symbol,
          "TargetTimeStamp": future_time,
          "PredictedPrice": round(pred_val, 4),
          "LowerBound": round(lower_val, 4),
          "UpperBound": round(upper_val, 4),
          "Model": "ARIMA(1,1,1)",
          "GeneratedAt": datetime.now(),
      }

      # Frissítés vagy beszúrás a célidőpont szerint
      forecast_col.update_one(
          {"Symbol": symbol, "TargetTimeStamp": future_time},
          {"$set": forecast_doc},
          upsert=True,
      )

    print(f"🔮 Sikeres előrejelzés: {symbol} ({steps_ahead} perccel előre)")

  except Exception as e:
    print(f"❌ Hiba a modelltáplálás során ({symbol}): {e}")