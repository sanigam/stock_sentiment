"""
Sentiment analysis engine using FinBERT and other financial NLP models
"""
from typing import List, Dict, Any, Tuple, Optional
import logging
from dataclasses import dataclass
from datetime import datetime
import asyncio

logger = logging.getLogger(__name__)

@dataclass
class SentimentResult:
    """Standardized sentiment analysis result"""
    text: str
    sentiment: str  # 'positive', 'negative', 'neutral'
    score: float  # -1.0 to 1.0
    confidence: float  # 0.0 to 1.0
    model_used: str
    timestamp: datetime

class BaseSentimentAnalyzer:
    """Base class for sentiment analyzers"""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.model_name = config.get('model', 'ProsusAI/finbert')
        self.batch_size = config.get('batch_size', 16)
        self.max_length = config.get('max_length', 512)
        self.confidence_threshold = config.get('confidence_threshold', 0.7)
        
    async def analyze_sentiment(self, text: str) -> SentimentResult:
        """Analyze sentiment of a single text"""
        raise NotImplementedError
    
    async def analyze_batch(self, texts: List[str]) -> List[SentimentResult]:
        """Analyze sentiment of multiple texts"""
        raise NotImplementedError
    
    def preprocess_text(self, text: str) -> str:
        """Preprocess text for sentiment analysis"""
        if not text:
            return ""
        
        # Remove excessive whitespace
        text = " ".join(text.split())
        
        # Truncate if too long
        if len(text) > self.max_length * 4:  # Rough character limit
            text = text[:self.max_length * 4]
        
        return text
    
    def normalize_score(self, raw_score: float, sentiment_label: str) -> float:
        """Normalize sentiment score to -1.0 to 1.0 range"""
        if sentiment_label.lower() == 'negative':
            return -abs(raw_score)
        elif sentiment_label.lower() == 'positive':
            return abs(raw_score)
        else:  # neutral
            return 0.0

# Import the specific analyzer classes
try:
    from .finbert_analyzer import FinBERTAnalyzer
except ImportError:
    FinBERTAnalyzer = None

try:
    from .aggregator import SentimentAggregator
except ImportError:
    SentimentAggregator = None

# Export classes that were successfully imported
__all__ = ['BaseSentimentAnalyzer', 'SentimentResult']
if FinBERTAnalyzer:
    __all__.append('FinBERTAnalyzer')
if SentimentAggregator:
    __all__.append('SentimentAggregator')