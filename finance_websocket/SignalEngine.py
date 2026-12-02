from datetime import datetime, timedelta, timezone
import numpy as np


class SignalEngine:
    def __init__(self, db):
        self.db = db

    def extract_features(self, symbol: str, lookback_hours: int = 24) -> dict | None:
        now = datetime.now(timezone.utc)
        since_dt = now - timedelta(hours=lookback_hours)
        since_iso = since_dt.strftime("%Y-%m-%dT%H:%M:%SZ")
        since_str = since_dt.strftime("%Y-%m-%d %H:%M:%S")

        # 1. Legfrissebb árfolyam ('prices' kollekció)
        latest_price_doc = self.db["prices"].find_one(
            {"Symbol": symbol}, sort=[("TimeStamp", -1)]
        )

        # 2. Legfrissebb ARIMA előrejelzés ('forecasts' kollekció - többes szám!)
        latest_forecast = self.db["forecasts"].find_one(
            {"Symbol": symbol}, sort=[("GeneratedAt", -1), ("_id", -1)]
        )

        if not latest_price_doc or not latest_forecast:
            return None

        current_price = float(latest_price_doc["Price"])
        pred_price = float(latest_forecast.get("PredictedPrice") or latest_forecast.get("ForecastPrice") or current_price)
        lower = float(latest_forecast.get("LowerBound", pred_price * 0.99))
        upper = float(latest_forecast.get("UpperBound", pred_price * 1.01))

        expected_return = (pred_price - current_price) / current_price
        uncertainty = (upper - lower) / current_price

        # 3. Hírek és FinBERT szentiment ('news_sentiment' kollekció)
        news_cursor = self.db["news_sentiment"].find(
            {"ticker": symbol, "published_at": {"$gte": since_iso}}
        )

        sentiments = []
        raw_news_count = 0

        for article in news_cursor:
            raw_news_count += 1
            company = (article.get("company_name") or "").lower()
            title = (article.get("title") or "").lower()
            desc = (article.get("description") or "").lower()
            combined_text = f"{title} {desc}"

            # Relevancia szűrő: cégnév első szava VAGY maga a ticker szerepeljen a szövegben
            company_keyword = company.split()[0] if company else ""
            ticker_lower = symbol.lower()
            if (
                len(company_keyword) > 2
                and company_keyword not in combined_text
                and ticker_lower not in combined_text
            ):
                continue

            sent_obj = article.get("sentiment") or {}
            if isinstance(sent_obj, dict):
                if "positive" in sent_obj and "negative" in sent_obj:
                    net_score = float(sent_obj["positive"]) - float(sent_obj["negative"])
                    sentiments.append(net_score)
                elif "score" in sent_obj and "label" in sent_obj:
                    lbl = str(sent_obj["label"]).lower()
                    sign = 1.0 if lbl == "positive" else (-1.0 if lbl == "negative" else 0.0)
                    sentiments.append(sign * float(sent_obj["score"]))

        relevant_news_count = len(sentiments)
        avg_sentiment = float(np.mean(sentiments)) if relevant_news_count > 0 else 0.0

        # 4. Friss anomália ellenőrzése (string és datetime TimeStamp támogatással is)
        recent_anomaly = self.db["anomalies"].find_one({
            "Symbol": symbol,
            "IsAnomaly": True,
            "$or": [
                {"TimeStamp": {"$gte": since_dt}},
                {"TimeStamp": {"$gte": since_str}},
            ],
        })

        return {
            "Symbol": symbol,
            "CurrentPrice": round(current_price, 4),
            "PredictedPrice": round(pred_price, 4),
            "ExpectedReturnPct": round(expected_return * 100, 4),
            "UncertaintyPct": round(uncertainty * 100, 4),
            "AvgSentiment": round(avg_sentiment, 4),
            "RelevantNewsCount": relevant_news_count,
            "RawNewsCount": raw_news_count,
            "HasRecentAnomaly": bool(recent_anomaly),
        }

    def evaluate_signal(self, features: dict) -> dict:
        ret = features["ExpectedReturnPct"]
        sent = features["AvgSentiment"]
        uncert = features["UncertaintyPct"]
        news_cnt = features["RelevantNewsCount"]
        anomaly = features["HasRecentAnomaly"]

        news_weight = min(news_cnt / 5.0, 1.0)
        effective_sentiment = sent * news_weight

        tech_weight = 1.0 - (0.45 * news_weight)
        sent_weight = 0.45 * news_weight

        risk_adjusted_return = np.tanh((ret / max(uncert, 0.1)) * 1.5)
        composite_score = (tech_weight * risk_adjusted_return) + (sent_weight * effective_sentiment)

        reasons = []
        if news_cnt == 0 and features["RawNewsCount"] > 0:
            reasons.append("No company-specific news found (noisy matches filtered out)")

        if anomaly and composite_score > 0:
            composite_score *= 0.4
            reasons.append("Signal dampened due to recent price anomaly")

        if composite_score >= 0.25 and ret > 0 and sent >= -0.1:
            action = "BUY"
            reasons.append(f"Positive ARIMA return ({ret:+.2f}%) and supportive sentiment ({sent:+.2f})")
        elif composite_score <= -0.25 and ret < 0:
            action = "SELL"
            reasons.append(f"Negative ARIMA trend ({ret:+.2f}%) and weak sentiment ({sent:+.2f})")
        else:
            action = "HOLD"
            reasons.append("Neutral or low-conviction signals")

        return {
            **features,
            "Action": action,
            "CompositeScore": round(float(composite_score), 4),
            "ConfidencePct": round(min(abs(composite_score) * 100, 99.0), 1),
            "Reason": "; ".join(reasons),
            "EvaluatedAt": datetime.now(timezone.utc),
        }