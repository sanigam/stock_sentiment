"""
Reddit data collector using PRAW (Python Reddit API Wrapper)
Collects posts and comments from financial subreddits
"""
import praw
import asyncio
from typing import List, Dict, Any, Optional
from datetime import datetime
import logging
from . import BaseDataCollector, NewsItem

logger = logging.getLogger(__name__)

class RedditCollector(BaseDataCollector):
    """Collect financial discussions from Reddit"""
    
    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.reddit = None
        self.subreddits = config.get('subreddits', ['stocks', 'investing'])
        self.post_limit = config.get('post_limit', 100)
        self.time_filter = config.get('time_filter', 'day')
        
    def _initialize_reddit(self) -> bool:
        """Initialize Reddit API connection"""
        try:
            import os
            
            client_id = os.getenv('REDDIT_CLIENT_ID')
            client_secret = os.getenv('REDDIT_CLIENT_SECRET')
            
            if not client_id or not client_secret:
                logger.warning("Reddit API credentials not found in environment variables")
                return False
            
            self.reddit = praw.Reddit(
                client_id=client_id,
                client_secret=client_secret,
                user_agent=os.getenv('REDDIT_USER_AGENT', 'StockSentimentApp/1.0')
            )
            
            # Test connection with read-only access
            try:
                # Test with a simple subreddit access
                test_subreddit = self.reddit.subreddit('stocks')
                list(test_subreddit.hot(limit=1))  # Try to fetch one post
                logger.info("Reddit API connection successful")
                return True
            except Exception as test_error:
                logger.error(f"Reddit API test failed: {test_error}")
                return False
                
        except Exception as e:
            logger.error(f"Failed to initialize Reddit API: {e}")
            return False
    
    async def collect_news(self, symbol: str, limit: int = 50) -> List[NewsItem]:
        """Collect Reddit posts mentioning a specific stock symbol"""
        if not self.is_enabled():
            return []
            
        if not self.reddit and not self._initialize_reddit():
            return []
        
        news_items = []
        
        try:
            # Search across multiple subreddits
            for subreddit_name in self.subreddits:
                try:
                    subreddit = self.reddit.subreddit(subreddit_name)
                    
                    # Search for posts mentioning the symbol
                    search_queries = [f"${symbol}", symbol, f"{symbol} stock"]
                    
                    for query in search_queries:
                        posts = subreddit.search(
                            query, 
                            sort='new', 
                            time_filter=self.time_filter,
                            limit=limit // len(search_queries)
                        )
                        
                        for post in posts:
                            # Skip if symbol not actually mentioned
                            if not self._contains_symbol(post.title + " " + post.selftext, symbol):
                                continue
                                
                            news_item = NewsItem(
                                title=post.title,
                                content=post.selftext or post.title,
                                source=f"Reddit r/{subreddit_name}",
                                url=f"https://reddit.com{post.permalink}",
                                timestamp=datetime.fromtimestamp(post.created_utc),
                                symbol=symbol,
                                author=str(post.author) if post.author else None,
                                score=float(post.score),
                                comments_count=post.num_comments
                            )
                            news_items.append(news_item)
                            
                        # Add rate limiting
                        await asyncio.sleep(0.1)
                        
                except Exception as e:
                    logger.warning(f"Error collecting from r/{subreddit_name}: {e}")
                    continue
                    
        except Exception as e:
            logger.error(f"Error collecting Reddit news for {symbol}: {e}")
        
        return self._deduplicate_posts(news_items)
    
    async def collect_bulk_news(self, symbols: List[str], limit: int = 50) -> Dict[str, List[NewsItem]]:
        """Collect Reddit posts for multiple symbols"""
        results = {}
        
        for symbol in symbols:
            results[symbol] = await self.collect_news(symbol, limit)
            await asyncio.sleep(0.2)  # Rate limiting
            
        return results
    
    def collect_trending_discussions(self, limit: int = 100) -> List[NewsItem]:
        """Collect trending posts from financial subreddits"""
        if not self.is_enabled() or not self.reddit:
            return []
        
        news_items = []
        
        try:
            for subreddit_name in self.subreddits:
                try:
                    subreddit = self.reddit.subreddit(subreddit_name)
                    posts = subreddit.hot(limit=limit // len(self.subreddits))
                    
                    for post in posts:
                        # Extract any mentioned symbols
                        mentioned_symbols = self.extract_symbols_from_text(
                            post.title + " " + post.selftext
                        )
                        
                        if mentioned_symbols:  # Only include if symbols are mentioned
                            news_item = NewsItem(
                                title=post.title,
                                content=post.selftext or post.title,
                                source=f"Reddit r/{subreddit_name}",
                                url=f"https://reddit.com{post.permalink}",
                                timestamp=datetime.fromtimestamp(post.created_utc),
                                symbol=mentioned_symbols[0] if mentioned_symbols else None,
                                author=str(post.author) if post.author else None,
                                score=float(post.score),
                                comments_count=post.num_comments
                            )
                            news_items.append(news_item)
                            
                except Exception as e:
                    logger.warning(f"Error collecting trending from r/{subreddit_name}: {e}")
                    continue
                    
        except Exception as e:
            logger.error(f"Error collecting trending Reddit discussions: {e}")
        
        return self._deduplicate_posts(news_items)
    
    def _contains_symbol(self, text: str, symbol: str) -> bool:
        """Check if text contains the stock symbol"""
        text_upper = text.upper()
        symbol_upper = symbol.upper()
        
        # Check for $SYMBOL, SYMBOL:, or SYMBOL as standalone word
        import re
        patterns = [
            f"\\${symbol_upper}\\b",
            f"\\b{symbol_upper}:",
            f"\\b{symbol_upper}\\s+stock",
            f"\\b{symbol_upper}\\s+shares"
        ]
        
        for pattern in patterns:
            if re.search(pattern, text_upper):
                return True
        return False
    
    def _deduplicate_posts(self, news_items: List[NewsItem]) -> List[NewsItem]:
        """Remove duplicate posts based on title similarity"""
        if not news_items:
            return []
        
        unique_items = []
        seen_titles = set()
        
        for item in news_items:
            # Create a normalized title for comparison
            normalized_title = item.title.lower().strip()
            if normalized_title not in seen_titles:
                seen_titles.add(normalized_title)
                unique_items.append(item)
        
        # Sort by score (Reddit upvotes) and timestamp
        return sorted(unique_items, key=lambda x: (x.score or 0, x.timestamp), reverse=True)