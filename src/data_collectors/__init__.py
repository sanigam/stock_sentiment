"""
Base data collector interface and common utilities
"""
from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
import asyncio
import logging
from dataclasses import dataclass

logger = logging.getLogger(__name__)

@dataclass
class NewsItem:
    """Standardized news item structure"""
    title: str
    content: str
    source: str
    url: Optional[str]
    timestamp: datetime
    symbol: Optional[str]
    author: Optional[str] = None
    score: Optional[float] = None
    comments_count: Optional[int] = None

class BaseDataCollector(ABC):
    """Base class for all data collectors"""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.enabled = config.get('enabled', True)
        self.rate_limiter = None
        
    @abstractmethod
    async def collect_news(self, symbol: str, limit: int = 50) -> List[NewsItem]:
        """Collect news for a specific stock symbol"""
        pass
    
    @abstractmethod
    async def collect_bulk_news(self, symbols: List[str], limit: int = 50) -> Dict[str, List[NewsItem]]:
        """Collect news for multiple stock symbols"""
        pass
    
    def is_enabled(self) -> bool:
        """Check if this collector is enabled"""
        return self.enabled
    
    def filter_by_timeframe(self, news_items: List[NewsItem], hours: int = 24) -> List[NewsItem]:
        """Filter news items by timeframe"""
        cutoff_time = datetime.now() - timedelta(hours=hours)
        return [item for item in news_items if item.timestamp >= cutoff_time]
    
    def extract_symbols_from_text(self, text: str) -> List[str]:
        """Extract stock symbols from text using regex"""
        import re
        # Match $SYMBOL or SYMBOL: patterns
        pattern = r'\$([A-Z]{1,5})\b|([A-Z]{1,5}):'
        matches = re.findall(pattern, text.upper())
        symbols = []
        for match in matches:
            symbol = match[0] if match[0] else match[1]
            if symbol and len(symbol) <= 5:  # Valid stock symbol length
                symbols.append(symbol)
        return list(set(symbols))

# Import the specific collector classes
try:
    from .reddit_collector import RedditCollector
except ImportError:
    RedditCollector = None

try:
    from .yahoo_collector import YahooFinanceCollector
except ImportError:
    YahooFinanceCollector = None
    
try:
    from .finnhub_collector import FinHubCollector
except ImportError:
    FinHubCollector = None

# Export classes that were successfully imported
__all__ = ['BaseDataCollector', 'NewsItem']
if RedditCollector:
    __all__.append('RedditCollector')
if YahooFinanceCollector:
    __all__.append('YahooFinanceCollector')
if FinHubCollector:
    __all__.append('FinHubCollector')