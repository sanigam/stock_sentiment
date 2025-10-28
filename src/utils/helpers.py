"""
General utility functions for the application
"""
import re
import string
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime, timedelta
import pandas as pd
import numpy as np

def clean_text(text: str) -> str:
    """Clean and normalize text for analysis"""
    if not text:
        return ""
    
    # Remove extra whitespace
    text = " ".join(text.split())
    
    # Remove special characters except basic punctuation
    text = re.sub(r'[^\w\s\.\,\!\?\-\$\%]', '', text)
    
    # Remove excessive punctuation
    text = re.sub(r'[\.]{2,}', '.', text)
    text = re.sub(r'[\!]{2,}', '!', text)
    text = re.sub(r'[\?]{2,}', '?', text)
    
    return text.strip()

def extract_stock_symbols(text: str) -> List[str]:
    """Extract stock symbols from text using various patterns"""
    symbols = []
    
    # Pattern 1: $SYMBOL
    dollar_symbols = re.findall(r'\$([A-Z]{1,5})\b', text.upper())
    symbols.extend(dollar_symbols)
    
    # Pattern 2: SYMBOL: or "SYMBOL"
    colon_symbols = re.findall(r'\b([A-Z]{1,5}):', text.upper())
    symbols.extend(colon_symbols)
    
    # Pattern 3: "SYMBOL stock" or "SYMBOL shares"
    stock_mentions = re.findall(r'\b([A-Z]{1,5})\s+(?:stock|shares|ticker)', text.upper())
    symbols.extend(stock_mentions)
    
    # Remove duplicates and filter out common words
    common_words = {'THE', 'AND', 'FOR', 'ARE', 'BUT', 'NOT', 'YOU', 'ALL', 'CAN', 'HER', 'WAS', 'ONE', 'OUR', 'HAD', 'BY', 'HOT', 'BUT', 'ITS', 'WHO', 'DID', 'YES', 'GET', 'MAY', 'HIM', 'OLD', 'SEE', 'NOW', 'WAY', 'NEW', 'USE', 'MAN', 'DAY', 'TOO', 'SAY', 'SHE', 'HOW', 'ITS', 'OUT', 'TWO', 'GOT', 'RUN', 'EAT', 'FAR', 'SEA', 'EYE', 'BED', 'LET', 'BAD', 'EAR', 'AGO', 'BIG', 'BOX', 'DOG', 'EGG', 'SUN', 'END', 'FUN', 'RED', 'TOP', 'ARM', 'BAG', 'CAR', 'LOT'}
    
    valid_symbols = []
    for symbol in symbols:
        if symbol not in common_words and len(symbol) <= 5:
            valid_symbols.append(symbol)
    
    return list(set(valid_symbols))

def validate_stock_symbol(symbol: str) -> bool:
    """Validate if a string looks like a valid stock symbol"""
    if not symbol:
        return False
    
    # Basic validation
    if len(symbol) < 1 or len(symbol) > 5:
        return False
    
    # Must be all uppercase letters
    if not symbol.isupper() or not symbol.isalpha():
        return False
    
    # Check against common words that aren't stock symbols
    common_words = {'THE', 'AND', 'FOR', 'ARE', 'BUT', 'NOT', 'YOU', 'ALL', 'CAN'}
    if symbol in common_words:
        return False
    
    return True

def format_currency(amount: float, currency: str = "USD") -> str:
    """Format currency amounts for display"""
    if pd.isna(amount) or amount is None:
        return "N/A"
    
    if currency == "USD":
        return f"${amount:,.2f}"
    else:
        return f"{amount:,.2f} {currency}"

def format_percentage(value: float, decimal_places: int = 2) -> str:
    """Format percentage values for display"""
    if pd.isna(value) or value is None:
        return "N/A"
    
    return f"{value:.{decimal_places}f}%"

def format_large_number(number: float) -> str:
    """Format large numbers with appropriate suffixes (K, M, B, T)"""
    if pd.isna(number) or number is None:
        return "N/A"
    
    abs_number = abs(number)
    
    if abs_number >= 1e12:
        return f"{number/1e12:.1f}T"
    elif abs_number >= 1e9:
        return f"{number/1e9:.1f}B"
    elif abs_number >= 1e6:
        return f"{number/1e6:.1f}M"
    elif abs_number >= 1e3:
        return f"{number/1e3:.1f}K"
    else:
        return f"{number:.0f}"

def calculate_time_ago(timestamp: datetime) -> str:
    """Calculate human-readable time difference"""
    now = datetime.now()
    diff = now - timestamp
    
    if diff.days > 0:
        return f"{diff.days} day{'s' if diff.days > 1 else ''} ago"
    elif diff.seconds > 3600:
        hours = diff.seconds // 3600
        return f"{hours} hour{'s' if hours > 1 else ''} ago"
    elif diff.seconds > 60:
        minutes = diff.seconds // 60
        return f"{minutes} minute{'s' if minutes > 1 else ''} ago"
    else:
        return "Just now"

def get_sentiment_color(score: float) -> str:
    """Get color for sentiment score visualization"""
    if score > 0.3:
        return "green"
    elif score < -0.3:
        return "red"
    else:
        return "gray"

def get_recommendation_color(recommendation: str) -> str:
    """Get color for recommendation visualization"""
    color_map = {
        "Strong Buy": "#00C851",  # Green
        "Buy": "#39CCCC",         # Light Blue
        "Hold": "#FFBB33",        # Amber
        "Sell": "#FF8A80",        # Light Red
        "Strong Sell": "#FF4444"  # Red
    }
    return color_map.get(recommendation, "#6c757d")  # Default gray

def calculate_moving_average(values: List[float], window: int) -> List[float]:
    """Calculate moving average for a list of values"""
    if len(values) < window:
        return values
    
    moving_avg = []
    for i in range(len(values)):
        if i < window - 1:
            moving_avg.append(values[i])
        else:
            avg = sum(values[i-window+1:i+1]) / window
            moving_avg.append(avg)
    
    return moving_avg

def calculate_confidence_interval(values: List[float], confidence: float = 0.95) -> Tuple[float, float]:
    """Calculate confidence interval for a list of values"""
    if not values:
        return (0.0, 0.0)
    
    mean = np.mean(values)
    std = np.std(values)
    n = len(values)
    
    # Calculate margin of error
    from scipy import stats
    margin_of_error = stats.t.ppf((1 + confidence) / 2, n - 1) * (std / np.sqrt(n))
    
    return (mean - margin_of_error, mean + margin_of_error)

def safe_divide(numerator: float, denominator: float, default: float = 0.0) -> float:
    """Safely divide two numbers, returning default if denominator is zero"""
    try:
        if denominator == 0:
            return default
        return numerator / denominator
    except (TypeError, ZeroDivisionError):
        return default

def truncate_text(text: str, max_length: int = 100, suffix: str = "...") -> str:
    """Truncate text to a maximum length"""
    if not text or len(text) <= max_length:
        return text
    
    return text[:max_length - len(suffix)] + suffix

def parse_timeframe(timeframe: str) -> timedelta:
    """Parse timeframe string into timedelta object"""
    timeframe = timeframe.lower().strip()
    
    if timeframe.endswith('h'):
        hours = int(timeframe[:-1])
        return timedelta(hours=hours)
    elif timeframe.endswith('d'):
        days = int(timeframe[:-1])
        return timedelta(days=days)
    elif timeframe.endswith('w'):
        weeks = int(timeframe[:-1])
        return timedelta(weeks=weeks)
    elif timeframe.endswith('m'):
        # Assuming months = 30 days
        months = int(timeframe[:-1])
        return timedelta(days=months * 30)
    else:
        # Default to hours
        try:
            hours = int(timeframe)
            return timedelta(hours=hours)
        except ValueError:
            return timedelta(hours=24)

def create_dataframe_from_news_items(news_items: List[Any]) -> pd.DataFrame:
    """Convert list of NewsItem objects to pandas DataFrame"""
    data = []
    
    for item in news_items:
        data.append({
            'title': item.title,
            'content': item.content,
            'source': item.source,
            'url': item.url,
            'timestamp': item.timestamp,
            'symbol': item.symbol,
            'author': item.author,
            'score': item.score,
            'comments_count': item.comments_count
        })
    
    return pd.DataFrame(data)

def filter_dataframe_by_timeframe(df: pd.DataFrame, timeframe: str, timestamp_column: str = 'timestamp') -> pd.DataFrame:
    """Filter DataFrame by timeframe"""
    if df.empty:
        return df
    
    time_delta = parse_timeframe(timeframe)
    cutoff_time = datetime.now() - time_delta
    
    return df[df[timestamp_column] >= cutoff_time]