import os
from fastapi import FastAPI
from pymongo import MongoClient
from bson.json_util import dumps
import json
from db import MongoDBHandler
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from google import genai
from pydantic import BaseModel


mongo_uri = os.getenv("MONGO_URI", "mongodb://localhost:27017/")
ai = genai.Client(api_key=os.getenv("GENAI_API_KEY"))
class ChatRequest(BaseModel):
    message: str


client = MongoClient(mongo_uri)
app = FastAPI()
MongoDBHandler = MongoDBHandler(client)

app.mount("/webSite", StaticFiles(directory="webSite"), name="webSite")
#
#frontend routes
##
@app.post("/api/chat")
def chat_with_bi(req: ChatRequest):
    user_msg = req.message.upper()
    symbols = MongoDBHandler.getSymbolsFromMongo()

    # Megnézzük, említett-e a felhasználó konkrét tickert (pl. ACGL, AAPL, MMM)
    mentioned = [s for s in symbols if s in user_msg.split()]

    # Kontextus összeállítása a MongoDB-ből
    context_lines = []
    target_symbols = mentioned if mentioned else symbols[:5]  # Ha nincs említve, top 5 áttekintés
    companies = MongoDBHandler.getCompaniesFromMongo()
    for sym in target_symbols:
        
        latest_price = MongoDBHandler.get_latest_price(sym)      # Írd át a saját DB metódusaidra!
        latest_forecast = MongoDBHandler.get_latest_forecast(sym)
        latest_signal = MongoDBHandler.get_latest_signal(sym)
        latest_sentiment = MongoDBHandler.get_latest_sentiment(sym)
        latest_anomalies = MongoDBHandler.get_latest_anomaly(sym)
        context_lines.append(
            f"- {sym}: Ár={latest_price}, Előrejelzés={latest_forecast}, Jelzés={latest_signal}, Anomália={latest_anomalies}, Érzelmek={latest_sentiment}"
        )

    db_context = "\n".join(context_lines)

    prompt = f"""Te egy pénzügyi BI elemző asszisztens vagy egy S&P 500 elemző dashboardon.
    Válaszolj röviden, magyarul és tényszerűen az alábbi élő adatbázis-adatok alapján!

    Aktuális MongoDB adatok:
    {db_context}

    Felhasználó kérdése: {req.message}"""

    available_models = [
        m.name for m in ai.models.list()
        if "generateContent" in (m.supported_actions or []) and "gemini" in m.name.lower()

    ]
    for model in available_models:
        print(f"Elérhető modell: {model}")

    for model_name in available_models:
        try:
            response = ai.models.generate_content(
                model=model_name,
                contents=prompt,
            )
            if response.text:
                return {"reply": response.text}
        except Exception:
            continue

    return {
        "reply": f"Az élő adatbázis alapján a következő aktuális értékek érhetők el:\n\n{db_context}"
    }

@app.get("/", include_in_schema=False)
def serve_dashboard():
    return FileResponse("webSite/index.html")




#
#backend API endpoints
##


@app.get("/api/signals")
def get_trading_signals():
    # A MongoDB 'signals' kollekcióból visszaadja a legfrissebb értékeléseket
    signals = list(MongoDBHandler.db["signals"].find({}, {"_id": 0}).sort("CompositeScore", -1))
    return signals
@app.get("/api/prices")
def get_prices():
    try:
        db = MongoDBHandler.db
        collection = db["prices"]
        documents = list(collection.find({}, {"_id": 0}))
        return json.loads(dumps(documents))
    except Exception as e:
        return {"error": str(e)}

@app.get("/api/companies")
def get_companies():
    try:
        db = MongoDBHandler.db
        collection = db["company_data"]
        documents = list(collection.find({}, {"_id": 0}))
        return json.loads(dumps(documents))
    except Exception as e:
        return {"error": str(e)}

@app.get("/api/anomalies")
def get_anomalies():
    try:
        db = MongoDBHandler.db
        collection = db["anomalies"]
        documents = list(collection.find({}, {"_id": 0}))
        return json.loads(dumps(documents))
    except Exception as e:
        return {"error": str(e)}

@app.get("/api/forecasts")
def get_forecasts():
    try:
        db = MongoDBHandler.db
        collection = db["forecasts"]
        documents = list(collection.find({}, {"_id": 0}))
        return json.loads(dumps(documents))
    except Exception as e:
        return {"error": str(e)}

@app.get("/api/news")
def get_news():
    try:
        db = MongoDBHandler.db
        collection = db["news_sentiment"]
        documents = list(collection.find({}, {"_id": 0}))
        return json.loads(dumps(documents))
    except Exception as e:
        return {"error": str(e)}
