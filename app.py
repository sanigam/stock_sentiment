"""
Main Streamlit application for Stock Sentiment Analysis
"""
import streamlit as st
import asyncio
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta
import time
import logging
from typing import Dict, List, Any, Optional

# Import our custom modules
import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

from src.utils import ConfigManager, CacheManager, setup_logging
from src.data_collectors import RedditCollector, YahooFinanceCollector, FinHubCollector
from src.sentiment import FinBERTAnalyzer
from src.utils.helpers import (
    format_currency, format_percentage, get_sentiment_color, 
    get_recommendation_color, calculate_time_ago, truncate_text
)

# Add logging
logger = logging.getLogger(__name__)

# Configure Streamlit page
st.set_page_config(
    page_title="Stock Sentiment Analysis",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Initialize session state
if 'initialized' not in st.session_state:
    st.session_state.initialized = False
    st.session_state.config = None
    st.session_state.cache_manager = None
    st.session_state.data_collectors = {}
    st.session_state.sentiment_analyzer = None
    st.session_state.last_update = None
    st.session_state.portfolio_symbols = []

@st.cache_resource
def initialize_app():
    """Initialize the application components"""
    try:
        # Load configuration
        config = ConfigManager()
        
        # Setup logging
        log_level = config.get_log_level()
        setup_logging(level=log_level)
        logger = logging.getLogger(__name__)
        
        # Initialize cache manager
        cache_config = config.get_cache_config()
        cache_manager = CacheManager(cache_config)
        
        # Initialize data collectors
        data_sources_config = config.get_data_sources_config()
        collectors = {}
        
        if data_sources_config.get('reddit', {}).get('enabled', True):
            collectors['reddit'] = RedditCollector(data_sources_config.get('reddit', {}))
        
        if data_sources_config.get('yahoo_finance', {}).get('enabled', True):
            collectors['yahoo'] = YahooFinanceCollector(data_sources_config.get('yahoo_finance', {}))
        
        if data_sources_config.get('finnhub', {}).get('enabled', True):
            collectors['finnhub'] = FinHubCollector(data_sources_config.get('finnhub', {}))
        
        # Initialize sentiment analyzer
        sentiment_config = config.get_sentiment_config()
        sentiment_analyzer = FinBERTAnalyzer(sentiment_config)
        
        logger.info("Application initialized successfully")
        
        return {
            'config': config,
            'cache_manager': cache_manager,
            'collectors': collectors,
            'sentiment_analyzer': sentiment_analyzer,
            'logger': logger
        }
        
    except Exception as e:
        st.error(f"Failed to initialize application: {e}")
        return None

def main():
    """Main application function"""
    
    # Initialize app if needed
    if not st.session_state.initialized:
        with st.spinner("Initializing application..."):
            app_components = initialize_app()
            
            if app_components:
                st.session_state.config = app_components['config']
                st.session_state.cache_manager = app_components['cache_manager']
                st.session_state.data_collectors = app_components['collectors']
                st.session_state.sentiment_analyzer = app_components['sentiment_analyzer']
                st.session_state.logger = app_components['logger']
                st.session_state.initialized = True
                st.rerun()
            else:
                st.error("Failed to initialize application. Please check your configuration.")
                return
    
    # App header
    st.title("📈 Stock Sentiment Analysis")
    st.markdown("AI-powered stock recommendations based on sentiment analysis from multiple sources")
    
    # Sidebar for configuration
    with st.sidebar:
        st.header("Portfolio Configuration")
        
        # Stock symbol input
        new_symbols_input = st.text_input(
            "Add Stock Symbols",
            placeholder="e.g., AAPL, GOOGL, MSFT (comma-separated)",
            help="Enter one or more stock symbols separated by commas"
        ).upper()
        
        if st.button("Add Symbols") and new_symbols_input:
            # Parse comma-separated symbols
            new_symbols = [s.strip() for s in new_symbols_input.split(',') if s.strip()]
            added_symbols = []
            duplicate_symbols = []
            
            for symbol in new_symbols:
                if symbol not in st.session_state.portfolio_symbols:
                    st.session_state.portfolio_symbols.append(symbol)
                    added_symbols.append(symbol)
                else:
                    duplicate_symbols.append(symbol)
            
            if added_symbols:
                st.success(f"Added {', '.join(added_symbols)} to portfolio")
            if duplicate_symbols:
                st.warning(f"Already in portfolio: {', '.join(duplicate_symbols)}")
            
            if added_symbols:
                st.rerun()
        
        # Display current portfolio
        if st.session_state.portfolio_symbols:
            st.subheader("Current Portfolio")
            for i, symbol in enumerate(st.session_state.portfolio_symbols):
                col1, col2 = st.columns([3, 1])
                with col1:
                    st.text(symbol)
                with col2:
                    if st.button("🗑️", key=f"remove_{i}"):
                        st.session_state.portfolio_symbols.remove(symbol)
                        st.rerun()
        
        # Refresh controls
        st.subheader("Data Refresh")
        if st.button("🔄 Refresh Data"):
            st.session_state.last_update = None
            st.rerun()
        
        # Time frame selection
        time_frame = st.selectbox(
            "Analysis Time Frame",
            ["24h", "3d", "7d", "1m"],
            index=0
        )
        
        # Data source toggles
        st.subheader("Data Sources")
        reddit_enabled = st.checkbox("Reddit", value=True)
        yahoo_enabled = st.checkbox("Yahoo Finance", value=True)
        finnhub_enabled = st.checkbox("FinHub", value=True)
    
    # Main content area
    if not st.session_state.portfolio_symbols:
        st.info("👆 Add some stock symbols to your portfolio to get started!")
        return
    
    # Load and display portfolio data
    with st.spinner("Analyzing portfolio sentiment..."):
        portfolio_data = load_portfolio_data(
            st.session_state.portfolio_symbols,
            time_frame,
            reddit_enabled,
            yahoo_enabled,
            finnhub_enabled
        )
    
    if not portfolio_data:
        st.error("No data available for the selected symbols. Please try again later.")
        return
    
    # Portfolio overview
    display_portfolio_overview(portfolio_data)
    
    # Individual stock analysis
    display_individual_stocks(portfolio_data)

@st.cache_data(ttl=300)  # Cache for 5 minutes
def load_portfolio_data(symbols: List[str], time_frame: str, reddit: bool, yahoo: bool, finnhub: bool) -> Dict[str, Any]:
    """Load sentiment and recommendation data for portfolio symbols"""
    try:
        # Get the initialized components from session state
        if not st.session_state.initialized:
            st.error("Application not initialized")
            return {}
        
        collectors = st.session_state.data_collectors
        sentiment_analyzer = st.session_state.sentiment_analyzer
        cache_manager = st.session_state.cache_manager
        
        portfolio_data = {}
        
        # Run async data collection
        async def collect_data():
            tasks = []
            for symbol in symbols:
                tasks.append(collect_symbol_data(
                    symbol, collectors, sentiment_analyzer, 
                    time_frame, reddit, yahoo, finnhub
                ))
            return await asyncio.gather(*tasks, return_exceptions=True)
        
        # Run the async collection
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        results = loop.run_until_complete(collect_data())
        loop.close()
        
        # Process results
        for symbol, result in zip(symbols, results):
            if isinstance(result, Exception):
                st.warning(f"Error collecting data for {symbol}: {result}")
                portfolio_data[symbol] = create_fallback_data(symbol)
            else:
                portfolio_data[symbol] = result
        
        return portfolio_data
        
    except Exception as e:
        st.error(f"Error loading portfolio data: {e}")
        return {}

async def collect_symbol_data(symbol: str, collectors: Dict, sentiment_analyzer, time_frame: str, 
                             reddit: bool, yahoo: bool, finnhub: bool) -> Dict[str, Any]:
    """Collect real data for a single symbol"""
    try:
        all_news = []
        news_by_source = {'yahoo': [], 'reddit': [], 'finnhub': []}
        
        # Collect from Yahoo Finance (always works, no API key needed)
        if yahoo and 'yahoo' in collectors:
            try:
                yahoo_news = await collectors['yahoo'].collect_news(symbol, limit=20)
                all_news.extend(yahoo_news)
                news_by_source['yahoo'] = yahoo_news
                logger.info(f"Collected {len(yahoo_news)} items from Yahoo Finance for {symbol}")
            except Exception as e:
                logger.warning(f"Yahoo Finance error for {symbol}: {e}")
        
        # Collect from Reddit (if API keys are configured)
        if reddit and 'reddit' in collectors:
            try:
                reddit_news = await collectors['reddit'].collect_news(symbol, limit=30)
                all_news.extend(reddit_news)
                news_by_source['reddit'] = reddit_news
                logger.info(f"Collected {len(reddit_news)} items from Reddit for {symbol}")
            except Exception as e:
                logger.warning(f"Reddit error for {symbol}: {e}")
        
        # Collect from FinHub (if API key is configured)
        if finnhub and 'finnhub' in collectors:
            try:
                finnhub_news = await collectors['finnhub'].collect_news(symbol, limit=25)
                all_news.extend(finnhub_news)
                news_by_source['finnhub'] = finnhub_news
                logger.info(f"Collected {len(finnhub_news)} items from FinHub for {symbol}")
            except Exception as e:
                logger.warning(f"FinHub error for {symbol}: {e}")
        
        if not all_news:
            logger.warning(f"No news found for {symbol}")
            return create_fallback_data(symbol)
        
        # Analyze sentiment using real FinBERT or fallback
        try:
            texts = [f"{item.title} {item.content}".strip() for item in all_news]
            sentiment_results = await sentiment_analyzer.analyze_batch(texts)
            
            # Calculate aggregated sentiment
            positive_count = sum(1 for r in sentiment_results if r.sentiment == 'positive')
            negative_count = sum(1 for r in sentiment_results if r.sentiment == 'negative')
            neutral_count = len(sentiment_results) - positive_count - negative_count
            
            # Calculate weighted score
            total_score = sum(r.score for r in sentiment_results)
            weighted_score = total_score / len(sentiment_results) if sentiment_results else 0.0
            
            # Calculate confidence
            avg_confidence = sum(r.confidence for r in sentiment_results) / len(sentiment_results) if sentiment_results else 0.0
            
            # Determine overall sentiment
            if weighted_score > 0.1:
                overall_sentiment = 'positive'
            elif weighted_score < -0.1:
                overall_sentiment = 'negative'
            else:
                overall_sentiment = 'neutral'
            
        except Exception as e:
            logger.error(f"Sentiment analysis error for {symbol}: {e}")
            # Use simple keyword-based fallback
            positive_keywords = ['buy', 'bullish', 'positive', 'good', 'strong', 'growth']
            negative_keywords = ['sell', 'bearish', 'negative', 'bad', 'weak', 'decline']
            
            all_text = ' '.join([item.title + ' ' + item.content for item in all_news]).lower()
            pos_count = sum(all_text.count(word) for word in positive_keywords)
            neg_count = sum(all_text.count(word) for word in negative_keywords)
            
            if pos_count > neg_count:
                overall_sentiment = 'positive'
                weighted_score = min(0.8, pos_count * 0.1)
            elif neg_count > pos_count:
                overall_sentiment = 'negative'
                weighted_score = -min(0.8, neg_count * 0.1)
            else:
                overall_sentiment = 'neutral'
                weighted_score = 0.0
            
            positive_count = pos_count
            negative_count = neg_count
            neutral_count = len(all_news) - pos_count - neg_count
            avg_confidence = 0.6
        
        # Get price data from Yahoo Finance
        price_data = {}
        try:
            if 'yahoo' in collectors:
                price_info = await collectors['yahoo'].get_price_data(symbol)
                price_data = price_info
        except Exception as e:
            logger.warning(f"Price data error for {symbol}: {e}")
            price_data = {'current_price': 100.0, 'price_change_pct': 0.0}
        
        # Generate recommendation
        recommendation = 'Hold'
        if weighted_score > 0.3:
            recommendation = 'Buy'
        elif weighted_score > 0.6:
            recommendation = 'Strong Buy'
        elif weighted_score < -0.3:
            recommendation = 'Sell'
        elif weighted_score < -0.6:
            recommendation = 'Strong Sell'
        
        # Compile results
        return {
            'sentiment': {
                'overall_sentiment': overall_sentiment,
                'weighted_score': weighted_score,
                'confidence': avg_confidence,
                'total_mentions': len(all_news),
                'sentiment_distribution': {
                    'positive': positive_count,
                    'negative': negative_count,
                    'neutral': neutral_count
                },
                'sources': get_active_sources(reddit, yahoo, finnhub)
            },
            'recommendation': {
                'recommendation': recommendation,
                'confidence': avg_confidence,
                'sentiment_score': weighted_score,
                'reasoning': [
                    f"Analyzed {len(all_news)} news articles and posts",
                    f"Overall sentiment: {overall_sentiment} (score: {weighted_score:.2f})",
                    f"Data sources: {', '.join(get_active_sources(reddit, yahoo, finnhub))}",
                    f"Recommendation confidence: {avg_confidence:.1%}"
                ]
            },
            'price_data': price_data,
            'news_feeds': news_by_source
        }
        
    except Exception as e:
        logger.error(f"Error collecting data for {symbol}: {e}")
        return create_fallback_data(symbol)

def create_fallback_data(symbol: str) -> Dict[str, Any]:
    """Create fallback data when real data collection fails"""
    return {
        'sentiment': {
            'overall_sentiment': 'neutral',
            'weighted_score': 0.0,
            'confidence': 0.0,
            'total_mentions': 0,
            'sentiment_distribution': {'positive': 0, 'negative': 0, 'neutral': 0},
            'sources': []
        },
        'recommendation': {
            'recommendation': 'Hold',
            'confidence': 0.0,
            'sentiment_score': 0.0,
            'reasoning': ['No data available for analysis']
        },
        'price_data': {'current_price': 100.0, 'price_change_pct': 0.0},
        'news_feeds': {'yahoo': [], 'reddit': [], 'finnhub': []}
    }

def get_active_sources(reddit: bool, yahoo: bool, finnhub: bool) -> List[str]:
    """Get list of active data sources"""
    sources = []
    if reddit:
        sources.append('Reddit')
    if yahoo:
        sources.append('Yahoo Finance')
    if finnhub:
        sources.append('FinHub')
    return sources

def display_portfolio_overview(portfolio_data: Dict[str, Any]):
    """Display portfolio overview section"""
    st.header("📊 Portfolio Overview")
    
    # Portfolio summary metrics
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        total_stocks = len(portfolio_data)
        st.metric("Total Stocks", total_stocks)
    
    with col2:
        buy_recommendations = sum(1 for data in portfolio_data.values() 
                                if data['recommendation']['recommendation'] in ['Buy', 'Strong Buy'])
        st.metric("Buy Signals", buy_recommendations)
    
    with col3:
        avg_sentiment = sum(data['sentiment']['weighted_score'] for data in portfolio_data.values()) / len(portfolio_data)
        st.metric("Avg Sentiment", f"{avg_sentiment:.2f}")
    
    with col4:
        avg_confidence = sum(data['sentiment']['confidence'] for data in portfolio_data.values()) / len(portfolio_data)
        st.metric("Avg Confidence", f"{avg_confidence:.2f}")
    
    # Portfolio sentiment chart
    st.subheader("Sentiment Distribution")
    
    symbols = list(portfolio_data.keys())
    sentiment_scores = [data['sentiment']['weighted_score'] for data in portfolio_data.values()]
    colors = [get_sentiment_color(score) for score in sentiment_scores]
    
    fig = px.bar(
        x=symbols,
        y=sentiment_scores,
        color=sentiment_scores,
        color_continuous_scale=['red', 'gray', 'green'],
        title="Portfolio Sentiment Scores",
        labels={'x': 'Stock Symbol', 'y': 'Sentiment Score'}
    )
    fig.update_layout(height=400)
    st.plotly_chart(fig, use_container_width=True, key="portfolio_sentiment_chart")

def display_individual_stocks(portfolio_data: Dict[str, Any]):
    """Display individual stock analysis"""
    st.header("🔍 Individual Stock Analysis")
    
    # Create tabs for each stock
    symbols = list(portfolio_data.keys())
    tabs = st.tabs(symbols)
    
    for tab, symbol in zip(tabs, symbols):
        with tab:
            display_stock_details(symbol, portfolio_data[symbol])

def display_stock_details(symbol: str, stock_data: Dict[str, Any]):
    """Display detailed analysis for a single stock"""
    sentiment = stock_data['sentiment']
    recommendation = stock_data['recommendation']
    price_data = stock_data['price_data']
    
    # Stock header
    col1, col2, col3 = st.columns([2, 1, 1])
    
    with col1:
        st.subheader(f"{symbol}")
        st.caption(f"Last updated: {calculate_time_ago(datetime.now() - timedelta(minutes=5))}")
    
    with col2:
        price = price_data['current_price']
        change_pct = price_data['price_change_pct']
        color = "normal" if change_pct >= 0 else "inverse"
        st.metric(
            "Current Price",
            format_currency(price),
            f"{change_pct:+.2f}%",
            delta_color=color
        )
    
    with col3:
        rec_color = get_recommendation_color(recommendation['recommendation'])
        st.markdown(f"""
        <div style="text-align: center; padding: 10px; border-radius: 5px; background-color: {rec_color}20; border: 1px solid {rec_color};">
            <strong>{recommendation['recommendation']}</strong><br>
            <small>Confidence: {recommendation['confidence']:.1%}</small>
        </div>
        """, unsafe_allow_html=True)
    
    # Sentiment analysis details
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("Sentiment Analysis")
        
        # Sentiment score gauge
        fig = go.Figure(go.Indicator(
            mode = "gauge+number+delta",
            value = sentiment['weighted_score'],
            domain = {'x': [0, 1], 'y': [0, 1]},
            title = {'text': "Sentiment Score"},
            delta = {'reference': 0},
            gauge = {
                'axis': {'range': [-1, 1]},
                'bar': {'color': get_sentiment_color(sentiment['weighted_score'])},
                'steps': [
                    {'range': [-1, -0.3], 'color': "lightcoral"},
                    {'range': [-0.3, 0.3], 'color': "lightgray"},
                    {'range': [0.3, 1], 'color': "lightgreen"}
                ],
                'threshold': {
                    'line': {'color': "red", 'width': 4},
                    'thickness': 0.75,
                    'value': 0
                }
            }
        ))
        fig.update_layout(height=300)
        st.plotly_chart(fig, use_container_width=True, key=f"sentiment_gauge_{symbol}")
        
        # Sentiment distribution
        dist = sentiment['sentiment_distribution']
        fig = px.pie(
            values=list(dist.values()),
            names=list(dist.keys()),
            title="Sentiment Distribution",
            color_discrete_map={
                'positive': 'green',
                'negative': 'red',
                'neutral': 'gray'
            }
        )
        fig.update_layout(height=300)
        st.plotly_chart(fig, use_container_width=True, key=f"sentiment_distribution_{symbol}")
    
    with col2:
        st.subheader("Recommendation Details")
        
        # Key metrics
        st.metric("Total Mentions", sentiment['total_mentions'])
        st.metric("Data Sources", len(sentiment['sources']))
        st.metric("Sentiment Confidence", f"{sentiment['confidence']:.1%}")
        
        # Reasoning
        st.subheader("Analysis Reasoning")
        for i, reason in enumerate(recommendation['reasoning'], 1):
            st.write(f"{i}. {reason}")
        
        # Data sources
        st.subheader("Data Sources")
        for source in sentiment['sources']:
            st.badge(source)
    
    # Add news feeds verification section
    st.header("📰 News Feed Verification")
    st.caption("View the actual news articles and posts used for sentiment analysis")
    
    news_feeds = stock_data.get('news_feeds', {})
    
    # Create expandable sections for each news source
    if news_feeds.get('yahoo'):
        with st.expander(f"📊 Yahoo Finance News ({len(news_feeds['yahoo'])} articles)", expanded=False):
            for i, news_item in enumerate(news_feeds['yahoo'], 1):
                with st.container():
                    st.markdown(f"**{i}. {news_item.title}**")
                    st.caption(f"🕒 {news_item.timestamp.strftime('%Y-%m-%d %H:%M')} | 🔗 Source: {news_item.source}")
                    if hasattr(news_item, 'content') and news_item.content:
                        st.markdown(f"_{truncate_text(news_item.content, 200)}_")
                    if hasattr(news_item, 'url') and news_item.url:
                        st.markdown(f"[Read full article]({news_item.url})")
                    st.divider()
    
    if news_feeds.get('reddit'):
        with st.expander(f"🔴 Reddit Discussions ({len(news_feeds['reddit'])} posts)", expanded=False):
            for i, news_item in enumerate(news_feeds['reddit'], 1):
                with st.container():
                    st.markdown(f"**{i}. {news_item.title}**")
                    st.caption(f"🕒 {news_item.timestamp.strftime('%Y-%m-%d %H:%M')} | 👤 u/{news_item.author or 'unknown'} | 🔗 r/{news_item.source}")
                    if hasattr(news_item, 'score') and news_item.score is not None:
                        st.caption(f"⬆️ {news_item.score} upvotes | 💬 {news_item.comments_count or 0} comments")
                    if hasattr(news_item, 'content') and news_item.content:
                        st.markdown(f"_{truncate_text(news_item.content, 300)}_")
                    if hasattr(news_item, 'url') and news_item.url:
                        st.markdown(f"[View on Reddit]({news_item.url})")
                    st.divider()
    
    if news_feeds.get('finnhub'):
        with st.expander(f"🟡 FinHub News ({len(news_feeds['finnhub'])} articles)", expanded=False):
            for i, news_item in enumerate(news_feeds['finnhub'], 1):
                with st.container():
                    st.markdown(f"**{i}. {news_item.title}**")
                    st.caption(f"🕒 {news_item.timestamp.strftime('%Y-%m-%d %H:%M')} | 🔗 Source: {news_item.source}")
                    if hasattr(news_item, 'content') and news_item.content:
                        st.markdown(f"_{truncate_text(news_item.content, 250)}_")
                    if hasattr(news_item, 'url') and news_item.url:
                        st.markdown(f"[Read full article]({news_item.url})")
                    st.divider()
    
    # Summary of news feeds
    total_articles = sum(len(feeds) for feeds in news_feeds.values())
    if total_articles == 0:
        st.info("No news articles were collected for this analysis. The sentiment score is based on fallback data.")
    else:
        st.success(f"✅ Analysis based on {total_articles} articles from {len([k for k, v in news_feeds.items() if v])} data sources")

if __name__ == "__main__":
    main()