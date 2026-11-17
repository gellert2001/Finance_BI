import os
from fastapi import FastAPI
from pymongo import MongoClient
from bson.json_util import dumps
import json
from db import MongoDBHandler

mongo_uri = os.getenv("MONGO_URI", "mongodb://localhost:27017/")
client = MongoClient(mongo_uri)
app = FastAPI()
MongoDBHandler = MongoDBHandler(client)
@app.get("/api/prices")
def get_prices():
	try:
		db = client["finance_data"]
		collection = db["prices"]
		documents = list(collection.find({}, {"_id": 0}))
		return json.loads(dumps(documents))
	except Exception as e:
		return {"error": str(e)}

@app.get("/api/companies")
def get_companies():
	try:
		db = client["finance_data"]
		collection = db["company_data"]
		documents = list(collection.find({}, {"_id": 0}))
		return json.loads(dumps(documents))
	except Exception as e:
		return {"error": str(e)}

@app.get("/api/anomalies")
def get_anomalies():
	try:
		db = client["finance_data"]
		collection = db["anomalies"]
		documents = list(collection.find({}, {"_id": 0}))
		return json.loads(dumps(documents))
	except Exception as e:
		return {"error": str(e)}

@app.get("/api/forecasts")
def get_forecasts():
	try:
		db = client["finance_data"]
		collection = db["forecasts"]
		documents = list(collection.find({}, {"_id": 0}))
		return json.loads(dumps(documents))
	except Exception as e:
		return {"error": str(e)}

@app.get("/api/news")
def get_news():
	try:
		db = client["finance_data"]
		collection = db["news_sentiment"]
		documents = list(collection.find({}, {"_id": 0}))
		return json.loads(dumps(documents))
	except Exception as e:
		return {"error": str(e)}
