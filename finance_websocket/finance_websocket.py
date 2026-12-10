import os
import time
from datetime import datetime
from io import StringIO

import pandas as pd
import requests
import yfinance as yf
from pymongo import MongoClient, UpdateOne

from anomalies import detect_anomalies_sklearn
from db import MongoDBHandler
from forecast import generate_price_forecast
from SentimentPipeline import run_sentiment_pipeline
from SignalEngine import SignalEngine

def job(db, companies):
    print(f"[{datetime.now().strftime('%H:%M:%S')}] Starting job cycle...")
    prices = get_sp500_full_data(companies)
    if not prices:
        print("No price data fetched in this cycle.")
        return

    db.load_prices_to_mongo(prices)

    recent_prices = db.get_prices()

    db.load_anomalies_to_mongo(detect_anomalies_sklearn(recent_prices))

    engine = SignalEngine(db)
    # Csak azokra a tickerekre fusson, amelyekre ténylegesen frissítettük az árat
    symbols = [p["Symbol"] for p in prices]
    signal_operations = []

    for symbol in symbols:
        try:
            # 1. Először frissítjük az előrejelzést (Forecast)
            prices_by_symbol = db.get_all_prices_by_symbol(symbol)
            if len(prices_by_symbol) > 30:
                forecasts = generate_price_forecast(symbol, prices_by_symbol)
                if forecasts:
                    db.load_forecasts_to_mongo(forecasts)

            # 2. Másodszor letöltjük és elemezzük a híreket, és AZONNAL mentjük a DB-be,
            # hogy a SignalEngine már a friss híreket olvassa ki!
            company_name = db.getCompanyNameBySymbol(symbol)
            ticker_articles = run_sentiment_pipeline(ticker=symbol, company_name=company_name)
            if ticker_articles:
                db.save_analyzed_articles(ticker_articles)

            # 3. Harmadszor kiszámoljuk a signalt a már frissített price + forecast + news adatokból
            features = engine.extract_features(symbol)
            if features:
                signal_doc = engine.evaluate_signal(features)
                signal_operations.append(
                    UpdateOne(
                        {"Symbol": symbol},
                        {"$set": signal_doc},
                        upsert=True
                    )
                )
        except Exception as e:
            print(f"Error in job loop for {symbol}: {e}")

    if signal_operations:
        db.write_signals_to_mongo_bulk(signal_operations)
        print(f"[{datetime.now().strftime('%H:%M:%S')}] Updated {len(signal_operations)} signals.")

def get_companies():
    url = 'https://en.wikipedia.org/wiki/List_of_S%26P_500_companies'
    headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}

    response = requests.get(url, headers=headers)
    tables = pd.read_html(StringIO(response.text))
    sp500_table = tables[0]
    sp500_table['Symbol'] = sp500_table['Symbol'].str.replace('.', '-', regex=False)

    return sp500_table.head(50).copy()


def get_sp500_full_data(df):
    try:
        # A Yahoo Finance kötőjelet (-) használ pont (.) helyett (pl. BRK.B -> BRK-B)
        test_symbols = [s.replace('.', '-') for s in df['Symbol'].tolist()]
        data = yf.download(test_symbols, period="1d", group_by="ticker")
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        prices = []

        for orig_symbol, yf_ticker in zip(df['Symbol'].tolist(), test_symbols):
            try:
                if yf_ticker not in data or data[yf_ticker].empty:
                    continue

                last_row = data[yf_ticker].dropna(subset=['Close']).iloc[-1]
                close_val = last_row['Close']
                volume_val = last_row['Volume']

                if pd.isna(close_val):
                    continue

                prices.append({
                    "Symbol": orig_symbol,
                    "Price": float(close_val),
                    "Volume": int(volume_val) if pd.notna(volume_val) else 0,
                    "TimeStamp": timestamp
                })
            except Exception as inner_e:
                print(f"[{orig_symbol}] Skipping due to error: {inner_e}")
                continue

        return prices
    except Exception as e:
        print(f"An error occurred while fetching S&P 500 data: {e}")
        return []

if __name__ == "__main__":
    db = MongoDBHandler(MongoClient(os.getenv("MONGO_URI", "mongodb://localhost:27017/")))
    if not db.getSymbolsFromMongo():
        companies = get_companies()
        db.load_company_data_to_mongo(companies)
    else:
        companies = get_companies()

    while True:
        try:
            job(db, companies)
        except Exception as e:
            print(f"An error occurred: {e}")

        time.sleep(600)