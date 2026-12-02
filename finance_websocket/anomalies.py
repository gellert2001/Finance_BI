from datetime import datetime
import pandas as pd
from sklearn.ensemble import IsolationForest


def detect_anomalies_sklearn(prices_list, contamination=0.03):
    print("🔍 [Scikit-Learn] Anomália detektálás folyamatban...")
    symbol = "N/A"
    detected_anomalies = []

    if not prices_list:
        return detected_anomalies

    try:
        records = (
            prices_list.to_dict(orient="records")
            if isinstance(prices_list, pd.DataFrame)
            else prices_list
        )

        # Egyedi tickerek kigyűjtése (hogy ne fusson le ugyanarra a cégre 50x)
        unique_symbols = list(dict.fromkeys(r["Symbol"] for r in records if "Symbol" in r))

        for symbol in unique_symbols:
            # 1. Előzmények szűrése a memóriában lévő listából (legfrissebb 50 rekord)
            symbol_records = [r for r in records if r.get("Symbol") == symbol]
            historical_data = sorted(
                symbol_records, key=lambda x: x["TimeStamp"], reverse=True
            )[:50]

            if len(historical_data) < 20:
                continue

            # 2. DataFrame készítése és időrendbe rendezése
            hist_df = pd.DataFrame(historical_data).sort_values("TimeStamp")

            hist_df["Price_Pct_Change"] = hist_df["Price"].pct_change() * 100
            hist_df["Vol_Pct_Change"] = hist_df["Volume"].pct_change() * 100

            clean_df = hist_df.dropna(
                subset=["Price_Pct_Change", "Vol_Pct_Change"]
            ).copy()

            if len(clean_df) < 15:
                continue

            X = clean_df[["Price_Pct_Change", "Vol_Pct_Change"]]

            # 3. Scikit-Learn Isolation Forest modell tanítása
            model = IsolationForest(contamination=contamination, random_state=42)
            clean_df["Anomaly"] = model.fit_predict(X)
            clean_df["Score"] = model.decision_function(X)

            # 4. A legutolsó rekord ellenőrzése
            latest_record = clean_df.iloc[-1]

            if latest_record["Anomaly"] == -1:
                price_change = latest_record["Price_Pct_Change"]
                anomaly_type = "Spike" if price_change > 0 else "Drop"

                anomaly_doc = {
                    "Symbol": symbol,
                    "Price": float(latest_record["Price"]),
                    "Volume": float(latest_record["Volume"]),
                    "PriceChangePct": round(float(price_change), 2),
                    "AnomalyType": anomaly_type,
                    "AnomalyScore": round(float(latest_record["Score"]), 4),
                    "TimeStamp": datetime.now(),
                }

                print(
                    f"🚨 [Scikit-Learn] Anomália észlelt: {symbol} | "
                    f"Változás: {price_change:.2f}% | Típus: {anomaly_type}"
                )
                detected_anomalies.append(anomaly_doc)

    except Exception as e:
        print(f"An error occurred while processing {symbol}: {e}")

    return detected_anomalies