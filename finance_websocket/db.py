import os
from pymongo import MongoClient

def load_data_to_mongo(df, client):
    db = client["finance_data"]
    collection = db["company_data"]

    for company in df.to_dict(orient='records'):
        collection.insert_one(
            company
        )
    return collection