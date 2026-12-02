from typing import Dict, Any
from transformers import AutoTokenizer, AutoModelForSequenceClassification
import torch

class SentimentAnalyzer:
    def __init__(self, model_name: str = "ProsusAI/finbert"):
        print(f"[SentimentAnalyzer] {model_name} modell betöltése...")
        self.device = torch.device("cuda") if torch.cuda.is_available() else torch.device("cpu")
        self.tokenizer = AutoTokenizer.from_pretrained(model_name)
        self.model = AutoModelForSequenceClassification.from_pretrained(model_name).to(self.device)
        self.model.eval()  # A modell kiértékelési módba állítása
        self.labels = ["positive", "negative", "neutral"]

    def analyze_text(self, text: str) -> Dict[str, float]:
        """
        Kiszámolja a bemeneti szöveg szentiment valószínűségeit és a compound score-t.
        """
        if not text or not text.strip():
            return {"positive": 0.0, "negative": 0.0, "neutral": 1.0, "compound_score": 0.0}

        inputs = self.tokenizer(text, return_tensors="pt", padding=True, truncation=True, max_length=512).to(self.device)
        
        with torch.no_grad():
            outputs = self.model(**inputs)
        
        predictions = torch.nn.functional.softmax(outputs.logits, dim=-1)[0].tolist()
        
        scores = {self.labels[i]: round(predictions[i], 4) for i in range(len(self.labels))}
        # Compound score: +1.0 (nagyon pozitív) és -1.0 (nagyon negatív) között
        scores["compound_score"] = round(scores["positive"] - scores["negative"], 4)
        
        return scores