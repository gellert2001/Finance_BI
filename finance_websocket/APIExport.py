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
from datetime import datetime, timezone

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
   ## target_symbols = mentioned if mentioned else symbols[:5]  # Ha nincs említve, top 5 áttekintés
    companies = MongoDBHandler.getCompaniesFromMongo()
    for sym in symbols:
        
        latest_price = MongoDBHandler.get_latest_price(sym)      
        latest_forecast = MongoDBHandler.get_latest_forecast(sym)
        latest_signal = MongoDBHandler.get_latest_signal(sym)
        latest_sentiment = MongoDBHandler.get_latest_sentiment(sym)
        latest_anomalies = MongoDBHandler.get_latest_anomaly(sym)
        company_name = MongoDBHandler.getCompanyNameBySymbol(sym)  
        context_lines.append(
            f"- {company_name} {sym}: Ár={latest_price}, Előrejelzés={latest_forecast}, Jelzés={latest_signal}, Anomália={latest_anomalies}, Érzelmek={latest_sentiment}"
        )
    db_context = "\n".join(context_lines)
    db_context = "\n".join(companies)

    prompt = f"""Te a rendszer beépített kvantitatív kereskedési és döntéstámogató asszisztense vagy.
    A feladatod, hogy a felhasználó kérdésére konkrét befektetési és kereskedési javaslatot (VÉTEL / TARTÁS / ELADÁS) fogalmazz meg kizárólag az alábbi élő MongoDB algoritmus-eredmények alapján!

    SZIGORÚ SZABÁLYOK:
    1. SOHA ne írd le, hogy „nem adhatok befektetési tanácsot”! Ehelyett adj határozott, számszerűen indokolt javaslatot a rendszer modelljei (ARIMA célár, FinBERT szentiment, CompositeScore) alapján.
    2. Kizárólag az alábbi listában szereplő részvényekből válassz!
    3. Válassz ki 2–3 konkrét részvényt ajánlásként, és indokold meg, miért érdemes most venni vagy kerülni őket (pl. várható hozam az ARIMA célár alapján, magas CompositeScore, pozitív hírszentiment).
    4. Használd pontosan ezt a tagolt formátumot, üres sorokkal elválasztva:

    Rövid 1 mondatos összefoglaló javaslat (pl. melyik 1-2 részvény tűnik most a legjobb vételnek).

    **1. TICKER (Cégnév) – AJÁNLÁS: VÉTEL / TARTÁS / ELADÁS**
    • Jelenlegi ár: $XX.XX (időszaki változás%)
    • ARIMA 15p célár: $XX.XX (várható elmozdulás%)
    • Rendszer jelzés: BUY / HOLD / SELL (CompositeScore: X.XX)
    • Indoklás: 1 mondatos konkrét magyarázat a számok alapján.

    **2. TICKER (Cégnév) – AJÁNLÁS: VÉTEL / TARTÁS / ELADÁS**
    • Jelenlegi ár: $XX.XX (időszaki változás%)
    • ARIMA 15p célár: $XX.XX (várható elmozdulás%)
    • Rendszer jelzés: BUY / HOLD / SELL (CompositeScore: X.XX)
    • Indoklás: 1 mondatos konkrét magyarázat a számok alapján.

    Élő MongoDB adatok:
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
        if not documents:
            return [
                {
                    "Symbol": "N/A",
                    "Price": 0.0,
                    "Volume": 0,
                    "PriceChangePct": 0.0,
                    "AnomalyType": "None",
                    "AnomalyScore": 0.0,
                    "TimeStamp": {"$date": datetime.now(timezone.utc).isoformat()}
                }
            ]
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
