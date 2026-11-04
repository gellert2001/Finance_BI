import os
from pymongo import MongoClient
import NewsFetcher


def load_data_to_mongo(df, client):
    db = client["finance_data"]
    collection = db["company_data"]

    for company in df.to_dict(orient='records'):
        collection.insert_one(
            company
        )
    return collection

def getSymbolsFromMongo(client):
    try:
        
        db = client["finance_data"]
        collection = db["company_data"]
        symbols = list(collection.distinct("Symbol"))
        return symbols
    except Exception as e:
        print(f"Error fetching symbols from MongoDB: {e}")
        return []

def getCompanyNamesFromMongo(client):
    try:
        
        db = client["finance_data"]
        collection = db["company_data"]
        names = list(collection.distinct("Security"))
        return names
    except Exception as e:
        print(f"Error fetching names from MongoDB: {e}")
        return []

def getCompanyNameBySymbol(client, symbol):
    try:
        db = client["finance_data"]
        collection = db["company_data"]
        company = collection.find_one({"Symbol": symbol})
        if company:
            return company["Security"]
    except Exception as e:
        print(f"Error fetching company name from MongoDB: {e}")
    return None