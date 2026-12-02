from NewsFetcher import NewsFetcher
from SentimentAnalyzer import SentimentAnalyzer

_fetcher = None
_analyzer = None


def _get_modules():
    global _fetcher, _analyzer
    if _fetcher is None:
        _fetcher = NewsFetcher()
    if _analyzer is None:
        _analyzer = SentimentAnalyzer()
    return _fetcher, _analyzer


def run_sentiment_pipeline(ticker: str, company_name: str):
    fetcher, analyzer = _get_modules()

    if len(ticker) >= 3:
        query = f'("{company_name}" OR "{ticker}") AND (stock OR earnings OR market)'
    else:
        query = f'("{company_name}") AND (stock OR earnings OR market)'

    articles = fetcher.fetch_articles(query=query, page_size=5)

    if not articles:
        print(f"[Pipeline] Nincs találat vagy hiba a lekérésnél: {ticker}")
        return []

    print(f"[Pipeline] FinBERT elemzés futtatása {len(articles)} cikken ({ticker})...")
    for art in articles:
        full_text = f"{art.get('title') or ''}. {art.get('description') or ''}"

        art["ticker"] = ticker
        art["company_name"] = company_name
        art["sentiment"] = analyzer.analyze_text(full_text)

    return articles