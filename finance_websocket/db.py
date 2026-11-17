import os
from pymongo import MongoClient
import NewsFetcher
from typing import List, Dict, Any
class MongoDBHandler:
    def __init__(self, client):
        self.client = client


    def get_all_prices_by_symbol(self, symbol: str) -> List[Dict[str, Any]]:
        """
        Lekéri az összes áradatot a megadott szimbólumhoz a MongoDB-ből.
        """
        db = self.client["finance_data"]
        collection = db["prices"]
        prices = list(collection.find({"Symbol": symbol}))
        return prices


    def save_analyzed_articles(self, articles: List[Dict[str, Any]]) -> int:
        """
        Elmenti a szentimenttel kiegészített cikkeket a MongoDB-be.
        Visszatér az új/frissített dokumentumok számával.
        """
        saved_count = 0
        db = self.client["finance_data"]
        collection = db["news_sentiment"]
        for article in articles:
            if not article.get("url"):
                continue
                
            result = collection.insert_one(
                {"url": article["url"]},
                {"$set": article}
            )
            if result.upserted_id or result.modified_count > 0:
                saved_count += 1

        print(f"[NewsRepository] {saved_count} cikk sikeresen elmentve/frissítve a MongoDB-ben.")
        return saved_count

    def load_forecasts_to_mongo(self, forecasts):
        db = self.client["finance_data"]
        collection = db["forecasts"]
        for forecast in forecasts:
            collection.insert_one(
                forecast
            )
    def load_anomalies_to_mongo(self, anomalies):
        db = self.client["finance_data"]
        collection = db["anomalies"]
        for anomaly in anomalies:
            collection.insert_one(
                anomaly
            )
    def load_prices_to_mongo(self, prices):
        db = self.client["finance_data"]
        collection = db["prices"]
        for price in prices:
            collection.insert_one(
                price
            )
    def load_company_data_to_mongo(self,df):
        db = self.client["finance_data"]
        collection = db["company_data"]

        for company in df.to_dict(orient='records'):
            collection.insert_one(
                company
            )
        return collection

    def getSymbolsFromMongo(self):
        try:
        
            db = self.client["finance_data"]
            collection = db["company_data"]
            symbols = list(collection.distinct("Symbol"))
            return symbols
        except Exception as e:
            print(f"Error fetching symbols from MongoDB: {e}")
            return []

    def getCompanyNamesFromMongo(self):
        try:
        
            db = self.client["finance_data"]
            collection = db["company_data"]
            names = list(collection.distinct("Security"))
            return names
        except Exception as e:
            print(f"Error fetching names from MongoDB: {e}")
            return []

    def getCompanyNameBySymbol(self, symbol):
        try:
            db = self.client["finance_data"]
            collection = db["company_data"]
            company = collection.find_one({"Symbol": symbol})
            if company:
                return company["Security"]
        except Exception as e:
            print(f"Error fetching company name from MongoDB: {e}")
        return None