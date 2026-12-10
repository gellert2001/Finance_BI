import os
from pymongo import MongoClient
from typing import List, Dict, Any


class MongoDBHandler:
    def __init__(self, client: MongoClient, db_name: str = "finance_data"):
        self.client = client
        self.db = self.client[db_name]

    def __getitem__(self, collection_name: str):
        """Lehetővé teszi a handler['collection_name'] indexelést."""
        return self.db[collection_name]

    ####FOR GEMINIIIIII

    def get_latest_forecast(self, symbol: str) -> Dict[str, Any] | None:
        collection = self.db["forecasts"]
        return collection.find_one({"Symbol": symbol}, sort=[("Timestamp", -1)])
    def get_latest_price(self, symbol: str) -> Dict[str, Any] | None:
        collection = self.db["prices"]
        return collection.find_one({"Symbol": symbol}, sort=[("TimeStamp", -1)])
    def get_latest_anomaly(self, symbol: str) -> Dict[str, Any] | None:
        collection = self.db["anomalies"]
        return collection.find_one({"Symbol": symbol}, sort=[("TimeStamp", -1)])
    def get_latest_sentiment(self, symbol: str) -> Dict[str, Any] | None:
        collection = self.db["news_sentiment"]
        return collection.find_one({"ticker": symbol}, sort=[("published_at", -1)])
    def get_latest_signal(self, symbol: str) -> Dict[str, Any] | None:
        collection = self.db["signals"]
        return collection.find_one({"Symbol": symbol}, sort=[("GeneratedAt", -1)])
  
    def get_prices(self):
        print("Fetching recent prices from MongoDB...")
        collection = self.db["prices"]
        
        return list(collection.find().sort("TimeStamp", -1))

    def get_collection(self, collection_name: str):
        return self.db[collection_name]

    def write_signals_to_mongo_bulk(self, signal_operations):
        """
        Bulk inserts or updates trading signals in the MongoDB 'signals' collection.
        """
        collection = self.db["signals"]
        if signal_operations:
            return collection.bulk_write(signal_operations)

    def get_all_prices_by_symbol(self, symbol: str) -> List[Dict[str, Any]]:
        """
        Lekéri az összes áradatot a megadott szimbólumhoz a MongoDB-ből (Python listaként).
        """
        collection = self.db["prices"]
        return list(collection.find({"Symbol": symbol}))

    def save_analyzed_articles(self, articles: List[Dict[str, Any]]) -> int:
        """
        Elmenti a szentimenttel kiegészített cikkeket a MongoDB-be (upsert).
        Visszatér az új/frissített dokumentumok számával.
        """
        saved_count = 0
        collection = self.db["news_sentiment"]
        for article in articles:
            if not article.get("url"):
                continue

            result = collection.update_one(
                {"url": article["url"]},
                {"$set": article},
                upsert=True
            )
            if result.upserted_id or result.modified_count > 0:
                saved_count += 1

        return saved_count
    def getCompaniesFromMongo(self) -> List[str]:
        """
        Lekéri az összes céget a MongoDB 'company_data' kollekcióból.
        """
        try:
            return list(self.db["company_data"].distinct("Security"))
        except Exception as e:
            print(f"Error fetching companies from MongoDB: {e}")
            return []
    def load_forecasts_to_mongo(self, forecasts):
        if forecasts:
            self.db["forecasts"].insert_many(forecasts)

    def load_anomalies_to_mongo(self, anomalies):
        print(f"🔍 [Scikit-Learn] {len(anomalies)} anomália detektálva és mentésre kerül a MongoDB-be.")
        collection = self.db["anomalies"]
        collection.delete_many({})
        if anomalies:
            collection.insert_many(anomalies)

    def load_prices_to_mongo(self, prices):
        if prices:
            self.db["prices"].insert_many(prices)

    def load_company_data_to_mongo(self, df):

        collection = self.db["company_data"]
        if collection.count_documents({}) > 0:
            return
        records = df.to_dict(orient="records")
        if records:
            collection.insert_many(records)
        return collection

    def getSymbolsFromMongo(self):
        try:
            return list(self.db["company_data"].distinct("Symbol"))
        except Exception as e:
            print(f"Error fetching symbols from MongoDB: {e}")
            return []

    def getCompanyNamesFromMongo(self):
        try:
            return list(self.db["company_data"].distinct("Security"))
        except Exception as e:
            print(f"Error fetching names from MongoDB: {e}")
            return []

    def getCompanyNameBySymbol(self, symbol):
        try:
            company = self.db["company_data"].find_one({"Symbol": symbol})
            if company:
                return company["Security"]
        except Exception as e:
            print(f"Error fetching company name from MongoDB: {e}")
        return None