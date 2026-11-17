import os

import pandas as pd
import yfinance as yf
import requests
from datetime import datetime
import time
from io import StringIO
from db import MongoDBHandler
from pymongo import MongoClient
from anomalies import detect_anomalies_sklearn
from forecast import generate_price_forecast
from SentimentPipeline import run_sentiment_pipeline

def job(db, companies):
    prices = get_sp500_full_data(companies)
   

    db.load_prices_to_mongo(prices)
    db.load_anomalies_to_mongo(detect_anomalies_sklearn(prices))

    symbols = db.getSymbolsFromMongo()
    print(symbols)
    articles = []
    for symbol in symbols:
        print(f"Generating forecast for {symbol}...")
        prices_by_symbol = db.get_prices_by_symbol(symbol)
        if len(prices_by_symbol)>30:
            forecasts = generate_price_forecast(symbol, prices_by_symbol, steps_ahead=15)
        else:
            continue
        if forecasts:
            db.load_forecasts_to_mongo(forecasts)

        articles.extend(run_sentiment_pipeline(ticker=symbol, company_name=db.getCompanyNameBySymbol(symbol)))

    db.save_analyzed_articles(articles)


def get_companies():
    url = 'https://en.wikipedia.org/wiki/List_of_S%26P_500_companies'
    headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}
    
    response = requests.get(url, headers=headers)
    tables = pd.read_html(StringIO(response.text))
    sp500_table = tables[0]
    sp500_table['Symbol'] = sp500_table['Symbol'].str.replace('.', '-')
    
    df = sp500_table.head(50).copy()
    return df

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
        return pd.DataFrame()  # Return an empty DataFrame in case of error

if __name__ == "__main__":

    while True:
        try:
            db = MongoDBHandler(MongoClient(os.getenv("MONGO_URI", "mongodb://localhost:27017/")))
            companies = get_companies()

            db.load_company_data_to_mongo(companies)

            job(db, companies)
        except Exception as e:
            print(f"An error occurred: {e}")


        time.sleep(60)  # Wait for 1 mintute before running the job again