"""
Real API integration test script
Tests actual API connections and data collection
"""
import sys
import os
import asyncio
from datetime import datetime

# Add src to path
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

def test_environment_variables():
    """Test that environment variables are set up correctly"""
    print("🔍 Checking Environment Variables...")
    
    # Load environment variables
    from dotenv import load_dotenv
    load_dotenv()
    
    reddit_client_id = os.getenv('REDDIT_CLIENT_ID')
    reddit_client_secret = os.getenv('REDDIT_CLIENT_SECRET')
    finnhub_api_key = os.getenv('FINNHUB_API_KEY')
    
    print(f"   Reddit Client ID: {'✅ Set' if reddit_client_id else '❌ Missing'}")
    print(f"   Reddit Client Secret: {'✅ Set' if reddit_client_secret else '❌ Missing'}")
    print(f"   FinHub API Key: {'✅ Set' if finnhub_api_key else '❌ Missing'}")
    
    if not reddit_client_id or not reddit_client_secret:
        print("   ⚠️  Reddit API will be disabled")
    
    if not finnhub_api_key:
        print("   ⚠️  FinHub API will be disabled")
    
    return bool(reddit_client_id and reddit_client_secret), bool(finnhub_api_key)

async def test_yahoo_finance():
    """Test Yahoo Finance data collection"""
    print("\n📊 Testing Yahoo Finance API...")
    
    try:
        from src.data_collectors import YahooFinanceCollector
        
        config = {'enabled': True, 'news_limit': 5}
        collector = YahooFinanceCollector(config)
        
        # Test with AAPL
        print("   Collecting news for AAPL...")
        news_items = await collector.collect_news('AAPL', limit=5)
        
        print(f"   ✅ Collected {len(news_items)} news items")
        
        if news_items:
            latest = news_items[0]
            print(f"   📰 Latest: {latest.title[:50]}...")
            print(f"   🕒 Published: {latest.timestamp}")
            print(f"   🔗 Source: {latest.source}")
        
        # Test stock info
        stock_info = await collector.get_stock_info('AAPL')
        if 'error' not in stock_info:
            print(f"   💰 Current Price: ${stock_info.get('current_price', 'N/A')}")
            print(f"   🏢 Company: {stock_info.get('company_name', 'N/A')}")
        
        return True
        
    except Exception as e:
        print(f"   ❌ Yahoo Finance error: {e}")
        return False

async def test_reddit_api(reddit_available: bool):
    """Test Reddit API connection"""
    print("\n🔴 Testing Reddit API...")
    
    if not reddit_available:
        print("   ⏭️  Skipping Reddit test (API keys not configured)")
        return False
    
    try:
        from src.data_collectors import RedditCollector
        
        config = {
            'enabled': True,
            'subreddits': ['stocks'],
            'post_limit': 5,
            'time_filter': 'day'
        }
        
        collector = RedditCollector(config)
        
        # Test connection
        print("   Connecting to Reddit API...")
        if not collector._initialize_reddit():
            print("   ❌ Reddit API connection failed")
            return False
        
        print("   ✅ Reddit API connected successfully")
        
        # Test data collection
        print("   Collecting posts mentioning AAPL...")
        news_items = await collector.collect_news('AAPL', limit=3)
        
        print(f"   ✅ Collected {len(news_items)} posts from Reddit")
        
        if news_items:
            for i, item in enumerate(news_items[:2], 1):
                print(f"   📱 Post {i}: {item.title[:40]}...")
                print(f"      👆 Score: {item.score}, Comments: {item.comments_count}")
        
        return True
        
    except Exception as e:
        print(f"   ❌ Reddit API error: {e}")
        return False

async def test_finnhub_api(finnhub_available: bool):
    """Test FinHub API connection"""
    print("\n🟡 Testing FinHub API...")
    
    if not finnhub_available:
        print("   ⏭️  Skipping FinHub test (API key not configured)")
        return False
    
    try:
        from src.data_collectors import FinHubCollector
        
        config = {
            'enabled': True,
            'news_limit': 5,
            'rate_limit': 60
        }
        
        collector = FinHubCollector(config)
        
        # Test API key
        if not collector._initialize_api():
            print("   ❌ FinHub API key validation failed")
            return False
        
        print("   ✅ FinHub API key validated")
        
        # Test data collection
        print("   Collecting company news for AAPL...")
        news_items = await collector.collect_news('AAPL', limit=3)
        
        print(f"   ✅ Collected {len(news_items)} news items from FinHub")
        
        if news_items:
            for i, item in enumerate(news_items[:2], 1):
                print(f"   📰 Article {i}: {item.title[:40]}...")
                print(f"      🏢 Source: {item.source}")
        
        # Test company profile
        profile = await collector.get_company_profile('AAPL')
        if 'error' not in profile:
            print(f"   🏢 Company: {profile.get('name', 'N/A')}")
            print(f"   🌐 Website: {profile.get('website', 'N/A')}")
        
        return True
        
    except Exception as e:
        print(f"   ❌ FinHub API error: {e}")
        return False

async def test_sentiment_analysis():
    """Test sentiment analysis with real text"""
    print("\n🧠 Testing Sentiment Analysis...")
    
    try:
        from src.sentiment import FinBERTAnalyzer
        
        config = {
            'model': 'ProsusAI/finbert',
            'batch_size': 2,
            'max_length': 512,
            'confidence_threshold': 0.7
        }
        
        analyzer = FinBERTAnalyzer(config)
        
        # Test with financial news samples
        sample_texts = [
            "Apple reports record quarterly earnings, beating analyst expectations by 15%",
            "Stock market plunges as investors worry about rising inflation rates",
            "Tesla announces new manufacturing facility, shares rise in after-hours trading"
        ]
        
        print("   Analyzing sample financial texts...")
        
        # Note: This will use fallback method unless FinBERT model is actually loaded
        results = await analyzer.analyze_batch(sample_texts)
        
        for i, (text, result) in enumerate(zip(sample_texts, results), 1):
            print(f"   📝 Text {i}: {text[:50]}...")
            print(f"      📊 Sentiment: {result.sentiment}")
            print(f"      📈 Score: {result.score:.3f}")
            print(f"      🎯 Confidence: {result.confidence:.3f}")
            print(f"      🤖 Model: {result.model_used}")
        
        return True
        
    except Exception as e:
        print(f"   ❌ Sentiment analysis error: {e}")
        return False

async def test_end_to_end_analysis():
    """Test complete analysis pipeline for a stock"""
    print("\n🔄 Testing End-to-End Analysis Pipeline...")
    
    try:
        from src.utils import ConfigManager
        from src.data_collectors import YahooFinanceCollector
        from src.sentiment import FinBERTAnalyzer, SentimentAggregator
        from src.recommendation import RecommendationEngine
        
        # Initialize components
        config = ConfigManager()
        
        # Use only Yahoo Finance for reliable testing
        yahoo_collector = YahooFinanceCollector({'enabled': True, 'news_limit': 10})
        sentiment_analyzer = FinBERTAnalyzer(config.get_sentiment_config())
        sentiment_aggregator = SentimentAggregator(config.get_sentiment_config())
        recommendation_engine = RecommendationEngine(config.get_recommendation_config())
        
        symbol = 'AAPL'
        print(f"   Analyzing {symbol}...")
        
        # Step 1: Collect news
        print("   📰 Collecting news...")
        news_items = await yahoo_collector.collect_news(symbol, limit=5)
        print(f"      Found {len(news_items)} articles")
        
        if not news_items:
            print("   ⚠️  No news items found, cannot complete pipeline test")
            return False
        
        # Step 2: Analyze sentiment
        print("   🧠 Analyzing sentiment...")
        texts = [f"{item.title} {item.content}".strip() for item in news_items]
        sentiment_results = await sentiment_analyzer.analyze_batch(texts)
        print(f"      Analyzed {len(sentiment_results)} texts")
        
        # Step 3: Aggregate sentiment
        print("   📊 Aggregating sentiment...")
        aggregated = sentiment_aggregator.aggregate_sentiment(sentiment_results, symbol, "24h")
        print(f"      Overall sentiment: {aggregated.overall_sentiment}")
        print(f"      Weighted score: {aggregated.weighted_score:.3f}")
        print(f"      Confidence: {aggregated.confidence:.3f}")
        
        # Step 4: Generate recommendation
        print("   💡 Generating recommendation...")
        recommendation = recommendation_engine.generate_recommendation(aggregated)
        print(f"      Recommendation: {recommendation.recommendation.value}")
        print(f"      Confidence: {recommendation.confidence:.3f}")
        print(f"      Target action: {recommendation.target_action}")
        
        print("   ✅ End-to-end analysis completed successfully!")
        return True
        
    except Exception as e:
        print(f"   ❌ End-to-end analysis error: {e}")
        return False

async def main():
    """Run all API integration tests"""
    print("🚀 Stock Sentiment App - Real API Integration Tests")
    print("=" * 60)
    
    # Check environment variables
    reddit_available, finnhub_available = test_environment_variables()
    
    # Run tests
    tests_passed = 0
    total_tests = 0
    
    # Test each API
    test_functions = [
        test_yahoo_finance(),
        test_reddit_api(reddit_available),
        test_finnhub_api(finnhub_available),
        test_sentiment_analysis(),
        test_end_to_end_analysis()
    ]
    
    results = await asyncio.gather(*test_functions, return_exceptions=True)
    
    for i, result in enumerate(results):
        total_tests += 1
        if isinstance(result, Exception):
            print(f"   ❌ Test {i+1} failed with exception: {result}")
        elif result:
            tests_passed += 1
    
    print("\n" + "=" * 60)
    print(f"🧪 API Integration Tests: {tests_passed}/{total_tests} passed")
    
    if tests_passed >= 2:  # At least Yahoo Finance + sentiment should work
        print("✅ Minimum requirements met! Your app should work with real APIs.")
        print("\nRecommendations:")
        if not reddit_available:
            print("   🔴 Set up Reddit API for more data sources")
        if not finnhub_available:
            print("   🟡 Set up FinHub API for professional financial news")
        
        print("\n🚀 Ready to run: streamlit run app.py")
        
    else:
        print("❌ Not enough APIs working. Please check your configuration.")
        print("\nTroubleshooting:")
        print("   1. Make sure you have internet connection")
        print("   2. Install requirements: pip install -r requirements.txt")
        print("   3. Check API_SETUP_GUIDE.md for detailed setup instructions")
    
    return tests_passed >= 2

if __name__ == "__main__":
    asyncio.run(main())