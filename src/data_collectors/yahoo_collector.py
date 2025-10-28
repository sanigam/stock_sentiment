"""
Yahoo Finance data collector using yfinance library
Collects news articles and financial data for stocks
"""
import yfinance as yf
import asyncio
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
import logging
from . import BaseDataCollector, NewsItem

logger = logging.getLogger(__name__)

class YahooFinanceCollector(BaseDataCollector):
    """Collect financial news from Yahoo Finance"""
    
    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.news_limit = config.get('news_limit', 20)
        
    async def collect_news(self, symbol: str, limit: int = 50) -> List[NewsItem]:
        """Collect Yahoo Finance news for a specific stock symbol"""
        if not self.is_enabled():
            return []
        
        news_items = []
        
        try:
            # Create ticker object
            ticker = yf.Ticker(symbol)
            
            # Get news
            news = ticker.news
            
            if not news:
                logger.warning(f"No news found for symbol {symbol}")
                return []
            
            for article in news[:min(limit, len(news))]:
                try:
                    # Handle new Yahoo Finance API structure
                    if 'content' in article:
                        # New structure: data is nested in 'content'
                        content = article['content']
                        title = content.get('title', '')
                        summary = content.get('summary', '') or content.get('description', '')
                        publisher = content.get('provider', {}).get('displayName', 'Yahoo Finance')
                        url = content.get('canonicalUrl', {}).get('url', '') or content.get('clickThroughUrl', {}).get('url', '')
                        pub_time = content.get('pubDate', '')
                        
                        # Parse timestamp from ISO format
                        if pub_time:
                            try:
                                from datetime import datetime
                                timestamp = datetime.fromisoformat(pub_time.replace('Z', '+00:00'))
                                timestamp = timestamp.replace(tzinfo=None)  # Remove timezone for consistency
                            except:
                                timestamp = datetime.now()
                        else:
                            timestamp = datetime.now()
                    else:
                        # Legacy structure (fallback)
                        title = article.get('title', '')
                        summary = article.get('summary', '')
                        publisher = article.get('publisher', 'Yahoo Finance')
                        url = article.get('link', '')
                        timestamp = datetime.fromtimestamp(article.get('providerPublishTime', 0))
                    
                    # Create news item
                    news_item = NewsItem(
                        title=title,
                        content=summary,
                        source=f"Yahoo Finance - {publisher}",
                        url=url,
                        timestamp=timestamp,
                        symbol=symbol,
                        author=None,  # Yahoo Finance doesn't provide author
                        score=None,
                        comments_count=None
                    )
                    
                    # Add if we have at least a title (content is optional)
                    if news_item.title.strip():
                        news_items.append(news_item)
                        
                except Exception as e:
                    logger.warning(f"Error parsing Yahoo Finance article: {e}")
                    continue
                    
        except Exception as e:
            logger.error(f"Error collecting Yahoo Finance news for {symbol}: {e}")
        
        return news_items
    
    async def collect_bulk_news(self, symbols: List[str], limit: int = 50) -> Dict[str, List[NewsItem]]:
        """Collect Yahoo Finance news for multiple symbols"""
        results = {}
        
        # Process symbols in batches to avoid overwhelming the API
        batch_size = 5
        for i in range(0, len(symbols), batch_size):
            batch = symbols[i:i + batch_size]
            
            # Collect news for each symbol in the batch
            batch_tasks = []
            for symbol in batch:
                batch_tasks.append(self.collect_news(symbol, limit))
            
            # Execute batch concurrently
            batch_results = await asyncio.gather(*batch_tasks, return_exceptions=True)
            
            # Process results
            for symbol, result in zip(batch, batch_results):
                if isinstance(result, Exception):
                    logger.error(f"Error collecting news for {symbol}: {result}")
                    results[symbol] = []
                else:
                    results[symbol] = result
            
            # Rate limiting between batches
            await asyncio.sleep(1)
        
        return results
    
    async def get_stock_info(self, symbol: str) -> Dict[str, Any]:
        """Get basic stock information"""
        try:
            ticker = yf.Ticker(symbol)
            info = ticker.info
            
            return {
                'symbol': symbol,
                'company_name': info.get('longName', info.get('shortName', symbol)),
                'sector': info.get('sector', 'Unknown'),
                'industry': info.get('industry', 'Unknown'),
                'market_cap': info.get('marketCap'),
                'current_price': info.get('currentPrice'),
                'previous_close': info.get('previousClose'),
                'volume': info.get('volume'),
                'avg_volume': info.get('averageVolume'),
                'pe_ratio': info.get('trailingPE'),
                'beta': info.get('beta'),
                'dividend_yield': info.get('dividendYield'),
                'currency': info.get('currency', 'USD')
            }
        except Exception as e:
            logger.error(f"Error getting stock info for {symbol}: {e}")
            return {'symbol': symbol, 'error': str(e)}
    
    async def get_price_data(self, symbol: str, period: str = "1mo") -> Dict[str, Any]:
        """Get historical price data"""
        try:
            ticker = yf.Ticker(symbol)
            hist = ticker.history(period=period)
            
            if hist.empty:
                return {'symbol': symbol, 'error': 'No price data available'}
            
            # Calculate basic metrics
            current_price = hist['Close'].iloc[-1]
            price_change = current_price - hist['Close'].iloc[0]
            price_change_pct = (price_change / hist['Close'].iloc[0]) * 100
            
            # Calculate volatility (standard deviation of daily returns)
            daily_returns = hist['Close'].pct_change().dropna()
            volatility = daily_returns.std() * (252 ** 0.5)  # Annualized volatility
            
            return {
                'symbol': symbol,
                'current_price': float(current_price),
                'price_change': float(price_change),
                'price_change_pct': float(price_change_pct),
                'volatility': float(volatility),
                'volume_avg': float(hist['Volume'].mean()),
                'high_52w': float(hist['High'].max()),
                'low_52w': float(hist['Low'].min()),
                'data_points': len(hist)
            }
            
        except Exception as e:
            logger.error(f"Error getting price data for {symbol}: {e}")
            return {'symbol': symbol, 'error': str(e)}
    
    def validate_symbol(self, symbol: str) -> bool:
        """Validate if a stock symbol exists"""
        try:
            ticker = yf.Ticker(symbol)
            info = ticker.info
            return bool(info.get('symbol') or info.get('shortName'))
        except:
            return False
    
    async def search_symbols(self, query: str) -> List[Dict[str, str]]:
        """Search for stock symbols (basic implementation)"""
        # This is a simplified implementation
        # In a production app, you might want to use a dedicated symbol search API
        common_symbols = [
            'AAPL', 'GOOGL', 'MSFT', 'AMZN', 'TSLA', 'META', 'NVDA', 'NFLX',
            'BABA', 'V', 'JPM', 'JNJ', 'WMT', 'PG', 'UNH', 'HD', 'MA', 'BAC'
        ]
        
        query_upper = query.upper()
        matches = []
        
        for symbol in common_symbols:
            if query_upper in symbol:
                try:
                    info = await self.get_stock_info(symbol)
                    matches.append({
                        'symbol': symbol,
                        'name': info.get('company_name', symbol),
                        'sector': info.get('sector', 'Unknown')
                    })
                except:
                    continue
        
        return matches[:10]  # Return top 10 matches