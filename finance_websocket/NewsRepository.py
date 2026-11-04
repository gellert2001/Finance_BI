from typing import Dict, Any, List
from pymongo import MongoClient
import os
class NewsRepository:
    def __init__(self, mongo_uri, db_name: str = "finance_data"):
        if mongo_uri is None:
            mongo_uri = os.getenv("MONGO_URI","mongodb://localhost:27017/")
        self.client = MongoClient(mongo_uri)
        self.db = self.client[db_name]
        self.collection = self.db["news_sentiment"]
        
        # Egyedi index létrehozása az URL-re a duplikációk megelőzésére
        self.collection.create_index("url", unique=True)

    def save_analyzed_articles(self, articles: List[Dict[str, Any]]) -> int:
        """
        Elmenti a szentimenttel kiegészített cikkeket a MongoDB-be.
        Visszatér az új/frissített dokumentumok számával.
        """
        saved_count = 0
        for article in articles:
            if not article.get("url"):
                continue
                
            result = self.collection.update_one(
                {"url": article["url"]},
                {"$set": article},
                upsert=True
            )
            if result.upserted_id or result.modified_count > 0:
                saved_count += 1

        print(f"[NewsRepository] {saved_count} cikk sikeresen elmentve/frissítve a MongoDB-ben.")
        return saved_count