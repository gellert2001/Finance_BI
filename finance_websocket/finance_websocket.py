import os

import pandas as pd
import yfinance as yf
import requests
from datetime import datetime
import time
from io import StringIO
from APIExport import APIExport
from db import load_data_to_mongo
from db import getSymbolsFromMongo, getCompanyNameBySymbol
from pymongo import MongoClient
from anomalies import detect_anomalies_sklearn
from forecast import generate_price_forecast
from SentimentPipeline import run_sentiment_pipeline
def job():
    print("Job is running...")

    print("Fetching S&P 500 data...")
    df = get_sp500_full_data()
    print("Data fetched successfully.")
    print("Connecting to MongoDB and inserting data...")

    try:
        mongo_uri = os.getenv("MONGO_URI", "mongodb://localhost:27017/")
        client = MongoClient(mongo_uri)

        print("Connected to MongoDB successfully.")
    except Exception as e:
        print(f"Failed to connect to MongoDB. Please check your connection. {e}")
        return

    load_data_to_mongo(df, client)

    print("Data inserted into MongoDB successfully.")

    print("load json to localhost:8000/api/data")

    print("detect anolaies")
    detect_anomalies_sklearn(df, client)
    print("Anomaly detection completed.")

    print("forecast and sentiments")
    symbols = getSymbolsFromMongo(client)
    
    for symbol in symbols:
        print(f"Generating forecast for {symbol}...")
        generate_price_forecast(symbol, client, steps_ahead=15)
        run_sentiment_pipeline(ticker=symbol, company_name=getCompanyNameBySymbol(client, symbol))
    print("Job completed.")
   
def get_sp500_full_data():
    try:
        url = 'https://en.wikipedia.org/wiki/List_of_S%26P_500_companies'
        headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}
    
        response = requests.get(url, headers=headers)
        tables = pd.read_html(StringIO(response.text))
        sp500_table = tables[0]
        sp500_table['Symbol'] = sp500_table['Symbol'].str.replace('.', '-')
    
        test_df = sp500_table.head(50).copy()
        test_symbols = test_df['Symbol'].tolist()
    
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
            
        df_prices = pd.DataFrame(prices)
    
        final_df = pd.merge(test_df, df_prices, on='Symbol', how='left')
    
        pd.set_option('display.max_columns', None)
    
       # print("\nBI table:")
       # print(final_df.to_string())
    
        return final_df
    except Exception as e:
        print(f"An error occurred while fetching S&P 500 data: {e}")
        return pd.DataFrame()  # Return an empty DataFrame in case of error

if __name__ == "__main__":

    while True:
        try:
            job()
        except Exception as e:
            print(f"An error occurred: {e}")


        time.sleep(60)  # Wait for 1 mintute before running the job again