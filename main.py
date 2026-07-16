"""
IW-16 YahooSearch — Yahoo SERP Results
Iron Warrior #16 — Marché japonais + legacy.
Attaque : Search API ($5/10K)
"""
from fastapi import FastAPI, Query, HTTPException
from pydantic import BaseModel
from typing import List, Optional
from bs4 import BeautifulSoup
from urllib.parse import quote_plus
import sys
sys.path.insert(0, '/home/user/iron_warriors/shared')
from base import (
    create_app, fetch_html, SearchResult, SERPResponse,
    clean_text, get_timestamp, measure_latency
)
import time

app = create_app("IW-16 YahooSearch", "Yahoo SERP results — marché japonais + legacy")

@app.get("/search", response_model=SERPResponse)
async def yahoo_search(
    q: str = Query(..., description="Search query"),
    num: int = Query(10, ge=1, le=50),
    cc: str = Query("us", description="Country (us, jp, fr, uk...)"),
    vl: str = Query("lang_en", description="Language (lang_en, lang_ja, lang_fr...)"),
):
    start = time.time()
    domain = "search.yahoo.co.jp" if cc == "jp" else "search.yahoo.com"
    url = f"https://{domain}/search?p={quote_plus(q)}&n={num}&vl={vl}"
    try:
        html = await fetch_html(url)
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Yahoo fetch failed: {e}")

    soup = BeautifulSoup(html, 'html.parser')
    results = []
    seen = set()

    # Yahoo organic results
    for div in soup.find_all('div', class_='algo') or soup.find_all('div', class_='algo-sr'):
        h3 = div.find('h3') or div.find('a', class_='ac-1st')
        link = div.find('a', href=True)
        snippet_tag = div.find('div', class_='compText') or div.find('p', class_='fz-15px')

        if link and link.get('href'):
            href = link['href']
            # Yahoo wraps URLs in redirect
            if '/RU=' in href:
                href = href.split('/RU=')[1].split('/R')[0]
            if href in seen or not href.startswith('http'):
                continue
            seen.add(href)
            results.append(SearchResult(
                title=clean_text(h3.get_text()) if h3 else clean_text(link.get_text()),
                url=href,
                snippet=clean_text(snippet_tag.get_text()) if snippet_tag else "",
                position=len(results) + 1,
            ))
            if len(results) >= num:
                break

    return SERPResponse(
        query=q, engine="yahoo", results=results,
        timestamp=get_timestamp(), latency_ms=measure_latency(start),
    )
