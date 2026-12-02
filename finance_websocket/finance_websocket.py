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
    prices = get_sp500_full_data(companies)
    if not prices:
        print("No price data fetched in this cycle.")
        return

    db.load_prices_to_mongo(prices)
    db.load_anomalies_to_mongo(detect_anomalies_sklearn(prices))

    engine = SignalEngine(db)
    symbols = db.getSymbolsFromMongo()
    articles = []
    signal_operations = []

    for symbol in symbols:
        try:
            prices_by_symbol = db.get_all_prices_by_symbol(symbol)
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

            if len(prices_by_symbol) > 30:      
                print(f"[{symbol}] Generating forecast for {len(prices_by_symbol)} price points.")
                forecasts = generate_price_forecast(symbol, prices_by_symbol)
                if forecasts:
                    db.load_forecasts_to_mongo(forecasts)

            company_name = db.getCompanyNameBySymbol(symbol)
           # articles.extend(run_sentiment_pipeline(ticker=symbol, company_name=company_name))
        except Exception as e:
            print(f"Error in job loop for {symbol}: {e}")

    if signal_operations:
        db.write_signals_to_mongo_bulk(signal_operations)
    if articles:
        db.save_analyzed_articles(articles)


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
        test_symbols = df['Symbol'].tolist()
        data = yf.download(test_symbols, period="1d", group_by="ticker")
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        prices = []
        for ticker in test_symbols:
            if ticker in data and not data[ticker].empty:
                prices.append({
                    "Symbol": ticker,
                    "Price": float(data[ticker]['Close'].iloc[-1]),
                    "Volume": int(data[ticker]['Volume'].iloc[-1]),
                    "TimeStamp": timestamp
                })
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