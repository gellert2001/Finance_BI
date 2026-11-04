import os
from fastapi import FastAPI
from pymongo import MongoClient
from bson.json_util import dumps
import json

app = FastAPI()

@app.get("/api/data")
def APIExport():
	try:
		mongo_uri = os.getenv("MONGO_URI", "mongodb://localhost:27017/")
		client = MongoClient(mongo_uri)
		db = client["finance_data"]
		collection = db["company_data"]
		documents = list(collection.find({}, {"_id": 0}))
		return json.loads(dumps(documents))
	except Exception as e:
		return {"error": str(e)}

@app.get("/api/anomalies")
def get_anomalies():
	try:
		mongo_uri = os.getenv("MONGO_URI", "mongodb://localhost:27017/")
		client = MongoClient(mongo_uri)
		db = client["finance_data"]
		collection = db["anomalies"]
		documents = list(collection.find({}, {"_id": 0}))
		return json.loads(dumps(documents))
	except Exception as e:
		return {"error": str(e)}

@app.get("/api/forecasts")
def get_forecasts():
	try:
		mongo_uri = os.getenv("MONGO_URI", "mongodb://localhost:27017/")
		client = MongoClient(mongo_uri)
		db = client["finance_data"]
		collection = db["forecasts"]
		documents = list(collection.find({}, {"_id": 0}))
		return json.loads(dumps(documents))
	except Exception as e:
		return {"error": str(e)}

@app.get("/api/news")
def get_news():
	try:
		mongo_uri = os.getenv("MONGO_URI", "mongodb://localhost:27017/")
		client = MongoClient(mongo_uri)
		db = client["finance_data"]
		collection = db["news_sentiment"]
		documents = list(collection.find({}, {"_id": 0}))
		return json.loads(dumps(documents))
	except Exception as e:
		return {"error": str(e)}
