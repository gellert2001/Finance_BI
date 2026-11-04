+from newsapi import NewsApiClient
from typing import List, Dict, Any
from datetime import datetime
class NewsFetcher:
    def __init__(self, key='8e9d2956078f496ca07f70fae384f704'):
        self.newsapi = NewsApiClient(api_key=key)

    def fetch_articles(self, query: str, page_size: int = 5, language: str = 'en') -> List[Dict[str, Any]]:
        """
        Lekéri a legfrissebb cikkeket a megadott keresőszóra, 
        és egy letisztult, egységes adatszerkezetben adja vissza őket.
        """
        try:
            response = self.newsapi.get_everything(
                q=query,
                language=language,
                sort_by='publishedAt',
                page_size=page_size
            )
            
            raw_articles = response.get('articles', [])
            print(f"[NewsFetcher] {len(raw_articles)} cikk sikeresen letöltve a(z) '{query}' keresésre.")
            
            # Adatok kinyerése és tisztítása (Data Cleaning)
            cleaned_articles = []
            for art in raw_articles:
                cleaned_articles.append({
                    "source_name": art.get('source', {}).get('name'),
                    "author": art.get('author'),
                    "title": art.get('title'),
                    "description": art.get('description'),
                    "url": art.get('url'),
                    "published_at": art.get('publishedAt'),
                    "fetched_at": datetime.utcnow().isoformat()
                })
                
            return cleaned_articles

        except Exception as e:
            print(f"[NewsFetcher] Hiba a hírek lekérése során: {e}")
            return []