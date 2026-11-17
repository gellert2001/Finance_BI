from NewsFetcher import NewsFetcher  # A korábban megírt modulod
from SentimentAnalyzer import SentimentAnalyzer

def run_sentiment_pipeline(ticker: str, company_name: str):
    # 1. Modulok inicializálása
    fetcher = NewsFetcher()
    analyzer = SentimentAnalyzer()

    # 2. Hírek lekérése (NewsFetcher)
    if len(ticker)>=3:
        query = f'("{company_name}" OR "{ticker}") AND (stock OR earnings OR market)'
    else:
        query = f'("{company_name}") AND (stock OR earnings OR market)'
    

    articles = fetcher.fetch_articles(query=query, page_size=5)

    if not articles:
        print("Minden cikk lekérése meghiúsult vagy nem volt találat.")
        return

    # 3. AI Szentiment Elemzés (SentimentAnalyzer)
    print("\n[Pipeline] FinBERT elemzés futtatása a cikkeken...")
    for art in articles:

        # Cím és leírás összefűzése a kontextus miatt
        full_text = f"{art['title'] or ''}. {art['description'] or ''}"
        
        art["ticker"] = ticker
        art["company_name"] = company_name
        art["sentiment"] = analyzer.analyze_text(full_text)

    # 4. Mentés a MongoDB-be (NewsRepository)
   ## repo.save_analyzed_articles(articles)
    return articles  # Visszatér a feldolgozott cikkek listájával

