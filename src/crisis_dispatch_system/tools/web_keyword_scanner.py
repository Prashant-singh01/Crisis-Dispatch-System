"""Web keyword scanner tool for discovering crisis-related content."""

from __future__ import annotations

import re
from typing import Any

import requests
from bs4 import BeautifulSoup

from crisis_dispatch_system.models import IncidentSignal


class WebKeywordScannerTool:
    """
    Scans web for crisis-related keywords like 'crisis', 'disaster', 'storm', 'fire', etc.
    
    Uses DuckDuckGo instant search API (no authentication required).
    Extracts and parses results to identify potential crisis locations and types.
    """

    name: str = "web_keyword_scanner"
    description: str = (
        "Scans the web for crisis-related keywords (disaster, crisis, storm, fire, flood, etc.) "
        "and returns the latest results from news and alert sources. "
        "Input: crisis_keywords (comma-separated), location (optional). "
        "Output: List of matching articles with titles and URLs."
    )

    def _run(
        self,
        crisis_keywords: str = "crisis,disaster,emergency,storm,fire,flood",
        location: str = "India",
        limit: int = 10,
    ) -> str:
        """
        Scan web for crisis-related keywords.
        
        Args:
            crisis_keywords: Comma-separated keywords to search for (e.g., "crisis,disaster,storm")
            location: Geographic location to focus search (e.g., "India", "USA")
            limit: Maximum results to return (default 10)
            
        Returns:
            JSON string with discovered incidents
        """
        keywords = [k.strip() for k in crisis_keywords.split(",") if k.strip()]
        if not keywords:
            keywords = ["crisis", "disaster", "emergency"]

        all_results = []
        for keyword in keywords[:5]:  # Limit to first 5 keywords per call
            try:
                results = self._search_keyword(keyword, location, limit=3)
                all_results.extend(results)
            except Exception:
                pass

        return self._format_results(all_results[:limit])

    def _search_keyword(self, keyword: str, location: str, limit: int = 5) -> list[dict[str, Any]]:
        """Search for keyword using DuckDuckGo API."""
        query = f"{keyword} {location}" if location else keyword
        url = "https://api.duckduckgo.com/"
        params = {
            "q": query,
            "format": "json",
            "t": "crisis_dispatch_system",
            "no_redirect": 1,
        }

        try:
            response = requests.get(url, params=params, timeout=8)
            response.raise_for_status()
            data = response.json()
        except Exception as exc:
            return []

        results = []
        
        # Parse instant results
        if data.get("AbstractText"):
            results.append({
                "title": data.get("AbstractTitle", f"Result for {keyword}"),
                "url": data.get("AbstractURL", ""),
                "snippet": data.get("AbstractText", ""),
                "source": "DuckDuckGo",
                "keyword": keyword,
            })

        # Parse related topics
        for topic in data.get("RelatedTopics", [])[:3]:
            if "Text" in topic and "FirstURL" in topic:
                results.append({
                    "title": topic.get("Text", "").split(" - ")[0][:80],
                    "url": topic.get("FirstURL", ""),
                    "snippet": topic.get("Text", ""),
                    "source": "DuckDuckGo Related",
                    "keyword": keyword,
                })

        return results[:limit]

    def _format_results(self, results: list[dict[str, Any]]) -> str:
        """Format results as JSON string."""
        formatted = []
        for result in results:
            formatted.append({
                "title": result.get("title", ""),
                "url": result.get("url", ""),
                "snippet": result.get("snippet", "")[:200],
                "keyword": result.get("keyword", ""),
                "source": result.get("source", "web"),
            })

        if not formatted:
            return '{"results": [], "error": "No results found for the given keywords"}'

        return str({
            "results": formatted,
            "total": len(formatted),
            "keywords_searched": list(set(r["keyword"] for r in formatted)),
        }).replace("'", '"')


def scan_web_for_keywords(
    crisis_keywords: str = "crisis,disaster,emergency,storm,fire,flood",
    location: str = "India",
    limit: int = 10,
) -> dict[str, Any]:
    """
    Public API for web keyword scanning.
    
    Usage:
        results = scan_web_for_keywords(
            crisis_keywords="crisis,disaster,wildfire",
            location="India",
            limit=15
        )
    """
    tool = WebKeywordScannerTool()
    result_str = tool._run(crisis_keywords, location, limit)
    
    # Parse result string to dict
    try:
        result_dict = eval(result_str)
        return result_dict
    except Exception:
        return {
            "results": [],
            "error": f"Failed to scan web for keywords: {result_str}",
        }
