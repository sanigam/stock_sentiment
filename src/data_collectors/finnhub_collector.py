"""
FinHub data collector for financial news and market data
Uses the free tier of FinHub API (60 calls per minute)
"""
import aiohttp
import asyncio
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
import logging
from . import BaseDataCollector, NewsItem

logger = logging.getLogger(__name__)

class FinHubCollector(BaseDataCollector):
    """Collect financial news from FinHub API"""
    
    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.api_key = None
        self.base_url = "https://finnhub.io/api/v1"
        self.news_limit = config.get('news_limit', 50)
        self.rate_limit = config.get('rate_limit', 60)  # calls per minute
        self.session = None
        self._last_call_time = 0
        self._call_count = 0
        
    def _initialize_api(self) -> bool:
        """Initialize FinHub API key"""
        import os
        self.api_key = os.getenv('FINNHUB_API_KEY')
        if not self.api_key:
            logger.warning("FinHub API key not found in environment variables. Set FINNHUB_API_KEY in .env file")
            logger.info("Get your free API key at: https://finnhub.io/register")
            return False
        logger.info("FinHub API key loaded successfully")
        return True
    
    async def _get_session(self) -> aiohttp.ClientSession:
        """Get or create HTTP session"""
        if not self.session:
            self.session = aiohttp.ClientSession()
        return self.session
    
    async def _rate_limit_request(self):
        """Implement rate limiting"""
        current_time = datetime.now().timestamp()
        
        # Reset counter every minute
        if current_time - self._last_call_time > 60:
            self._call_count = 0
            self._last_call_time = current_time
        
        # If we're at the rate limit, wait
        if self._call_count >= self.rate_limit:
            wait_time = 60 - (current_time - self._last_call_time)
            if wait_time > 0:
                await asyncio.sleep(wait_time)
                self._call_count = 0
                self._last_call_time = datetime.now().timestamp()
        
        self._call_count += 1
    
    async def _make_request(self, endpoint: str, params: Dict[str, Any]) -> Optional[Dict]:
        """Make API request with rate limiting"""
        if not self.api_key and not self._initialize_api():
            return None
        
        await self._rate_limit_request()
        
        session = await self._get_session()
        params['token'] = self.api_key
        
        try:
            async with session.get(f"{self.base_url}/{endpoint}", params=params) as response:
                if response.status == 200:
                    return await response.json()
                elif response.status == 429:  # Rate limit exceeded
                    logger.warning("FinHub rate limit exceeded, waiting...")
                    await asyncio.sleep(60)
                    return await self._make_request(endpoint, params)
                else:
                    logger.error(f"FinHub API error: {response.status}")
                    return None
        except Exception as e:
            logger.error(f"Error making FinHub request: {e}")
            return None
    
    async def collect_news(self, symbol: str, limit: int = 50) -> List[NewsItem]:
        """Collect FinHub company news for a specific stock symbol"""
        if not self.is_enabled():
            return []
        
        news_items = []
        
        try:
            # Get current date and date from 7 days ago
            to_date = datetime.now().strftime('%Y-%m-%d')
            from_date = (datetime.now() - timedelta(days=7)).strftime('%Y-%m-%d')
            
            # Make API request
            params = {
                'symbol': symbol,
                'from': from_date,
                'to': to_date
            }
            
            response = await self._make_request('company-news', params)
            
            if not response:
                return []
            
            for article in response[:min(limit, len(response))]:
                try:
                    # Parse timestamp
                    timestamp = datetime.fromtimestamp(article.get('datetime', 0))
                    
                    # Create news item
                    news_item = NewsItem(
                        title=article.get('headline', ''),
                        content=article.get('summary', ''),
                        source=f"FinHub - {article.get('source', 'Unknown')}",
                        url=article.get('url', ''),
                        timestamp=timestamp,
                        symbol=symbol,
                        author=None,
                        score=None,
                        comments_count=None
                    )
                    
                    # Only add if we have meaningful content
                    if news_item.title and len(news_item.title) > 10:
                        news_items.append(news_item)
                        
                except Exception as e:
                    logger.warning(f"Error parsing FinHub article: {e}")
                    continue
                    
        except Exception as e:
            logger.error(f"Error collecting FinHub news for {symbol}: {e}")
        
        return news_items
    
    async def collect_bulk_news(self, symbols: List[str], limit: int = 50) -> Dict[str, List[NewsItem]]:
        """Collect FinHub news for multiple symbols with rate limiting"""
        results = {}
        
        for symbol in symbols:
            try:
                results[symbol] = await self.collect_news(symbol, limit)
                # Small delay between requests to respect rate limits
                await asyncio.sleep(1)
            except Exception as e:
                logger.error(f"Error collecting FinHub news for {symbol}: {e}")
                results[symbol] = []
        
        return results
    
    async def get_market_news(self, category: str = 'general', limit: int = 50) -> List[NewsItem]:
        """Get general market news"""
        if not self.is_enabled():
            return []
        
        news_items = []
        
        try:
            params = {
                'category': category,
                'minId': 0
            }
            
            response = await self._make_request('news', params)
            
            if not response:
                return []
            
            for article in response[:min(limit, len(response))]:
                try:
                    timestamp = datetime.fromtimestamp(article.get('datetime', 0))
                    
                    news_item = NewsItem(
                        title=article.get('headline', ''),
                        content=article.get('summary', ''),
                        source=f"FinHub Market - {article.get('source', 'Unknown')}",
                        url=article.get('url', ''),
                        timestamp=timestamp,
                        symbol=None,  # General market news
                        author=None,
                        score=None,
                        comments_count=None
                    )
                    
                    if news_item.title and len(news_item.title) > 10:
                        news_items.append(news_item)
                        
                except Exception as e:
                    logger.warning(f"Error parsing FinHub market article: {e}")
                    continue
                    
        except Exception as e:
            logger.error(f"Error collecting FinHub market news: {e}")
        
        return news_items
    
    async def get_company_profile(self, symbol: str) -> Dict[str, Any]:
        """Get company profile information"""
        try:
            params = {'symbol': symbol}
            response = await self._make_request('stock/profile2', params)
            
            if response:
                return {
                    'symbol': symbol,
                    'name': response.get('name', ''),
                    'industry': response.get('finnhubIndustry', ''),
                    'sector': response.get('gsubIndustry', ''),
                    'country': response.get('country', ''),
                    'currency': response.get('currency', ''),
                    'market_cap': response.get('marketCapitalization'),
                    'website': response.get('weburl', ''),
                    'logo': response.get('logo', ''),
                    'description': response.get('description', '')
                }
            return {'symbol': symbol, 'error': 'No data available'}
            
        except Exception as e:
            logger.error(f"Error getting company profile for {symbol}: {e}")
            return {'symbol': symbol, 'error': str(e)}
    
    async def get_recommendation_trends(self, symbol: str) -> Dict[str, Any]:
        """Get analyst recommendation trends"""
        try:
            params = {'symbol': symbol}
            response = await self._make_request('stock/recommendation', params)
            
            if response and len(response) > 0:
                latest = response[0]  # Most recent recommendation
                return {
                    'symbol': symbol,
                    'period': latest.get('period', ''),
                    'strong_buy': latest.get('strongBuy', 0),
                    'buy': latest.get('buy', 0),
                    'hold': latest.get('hold', 0),
                    'sell': latest.get('sell', 0),
                    'strong_sell': latest.get('strongSell', 0),
                    'total_analysts': sum([
                        latest.get('strongBuy', 0),
                        latest.get('buy', 0),
                        latest.get('hold', 0),
                        latest.get('sell', 0),
                        latest.get('strongSell', 0)
                    ])
                }
            return {'symbol': symbol, 'error': 'No recommendation data available'}
            
        except Exception as e:
            logger.error(f"Error getting recommendations for {symbol}: {e}")
            return {'symbol': symbol, 'error': str(e)}
    
    async def close(self):
        """Close HTTP session"""
        if self.session:
            await self.session.close()
            self.session = None