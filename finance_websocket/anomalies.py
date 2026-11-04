from datetime import datetime
import pandas as pd
from sklearn.ensemble import IsolationForest


def detect_anomalies_sklearn(df, client, contamination=0.03):
  db = client["finance_data"]
  data = db["company_data"]
  anomalies = db["anomalies"]

  for company in df.to_dict(orient="records"):
    symbol = company["Symbol"]
    current_price = company["Price"]
    current_volume = company["Volume"]

    # 1. Előzmények lekérése a MongoDB-ből (pl. utolsó 50 rekord)
    historical_data = list(
        data.find({"Symbol": symbol}).sort("TimeStamp", -1).limit(50)
    )

    # A gépi tanulási modell betanításához legalább ~15-20 adatpontra van szükség
    if len(historical_data) < 20:
      continue

    # 2. DataFrame készítése az előzményekből
    hist_df = pd.DataFrame(historical_data)

    # Rendezzük időrendbe a helyes százalékos számításokhoz
    hist_df = hist_df.sort_values("TimeStamp")

    # Feature Engineering: Százalékos árelmozdulás és volumen elmozdulás
    hist_df["Price_Pct_Change"] = hist_df["Price"].pct_change() * 100
    hist_df["Vol_Pct_Change"] = hist_df["Volume"].pct_change() * 100

    # Az első sor NaN értékeinek eltávolítása
    clean_df = hist_df.dropna(
        subset=["Price_Pct_Change", "Vol_Pct_Change"]
    ).copy()

    if len(clean_df) < 15:
      continue

    X = clean_df[["Price_Pct_Change", "Vol_Pct_Change"]]

    # 3. Scikit-Learn Isolation Forest modell tanítása
    # contamination: az anomáliák becsült aránya (0.03 = 3%)
    model = IsolationForest(contamination=contamination, random_state=42)
    clean_df["Anomaly"] = model.fit_predict(X)
    clean_df["Score"] = model.decision_function(X)

    # 4. A legutolsó (aktuális) rekord ellenőrzése
    latest_record = clean_df.iloc[-1]

    # Ha a modell -1-et ad vissza, az anomáliát jelent
    if latest_record["Anomaly"] == -1:
      price_change = latest_record["Price_Pct_Change"]
      anomaly_type = "Spike" if price_change > 0 else "Drop"

      anomaly_doc = {
          "Symbol": symbol,
          "Price": current_price,
          "Volume": current_volume,
          "PriceChangePct": round(price_change, 2),
          "AnomalyType": anomaly_type,
          "AnomalyScore": round(float(latest_record["Score"]), 4),
          "Method": "scikit-learn IsolationForest",
          "TimeStamp": datetime.now(),
      }

      # Mentés MongoDB-be (duplikáció elkerülése ugyanarra a percre)
      anomalies.update_one(
          {"Symbol": symbol, "TimeStamp": latest_record.get("TimeStamp")},
          {"$set": anomaly_doc},
          upsert=True,
      )

      print(
          f"🚨 [Scikit-Learn] Anomália észlelt: {symbol} |"
          f" Változás: {price_change:.2f}% | Típus: {anomaly_type}"
      )