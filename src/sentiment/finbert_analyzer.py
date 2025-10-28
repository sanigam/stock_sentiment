"""
FinBERT sentiment analyzer for financial text
Uses the ProsusAI/finbert model fine-tuned on financial news
"""
import torch
from transformers import AutoTokenizer, AutoModelForSequenceClassification, pipeline
from typing import List, Dict, Any, Optional
import logging
import asyncio
from datetime import datetime
from . import BaseSentimentAnalyzer, SentimentResult

logger = logging.getLogger(__name__)

class FinBERTAnalyzer(BaseSentimentAnalyzer):
    """FinBERT-based sentiment analyzer for financial text"""
    
    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.model = None
        self.tokenizer = None
        self.classifier = None
        self.device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
        self._model_loaded = False
        
    async def _load_model(self) -> bool:
        """Load FinBERT model and tokenizer"""
        if self._model_loaded:
            return True
            
        try:
            logger.info(f"Loading FinBERT model: {self.model_name}")
            
            # Load tokenizer and model
            self.tokenizer = AutoTokenizer.from_pretrained(self.model_name)
            self.model = AutoModelForSequenceClassification.from_pretrained(self.model_name)
            
            # Move model to appropriate device
            self.model.to(self.device)
            self.model.eval()
            
            # Create pipeline for easier inference
            self.classifier = pipeline(
                "sentiment-analysis",
                model=self.model,
                tokenizer=self.tokenizer,
                device=0 if self.device.type == 'cuda' else -1,
                return_all_scores=True
            )
            
            self._model_loaded = True
            logger.info(f"FinBERT model loaded successfully on {self.device}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to load FinBERT model: {e}")
            return False
    
    async def analyze_sentiment(self, text: str) -> SentimentResult:
        """Analyze sentiment of a single text using FinBERT"""
        if not await self._load_model():
            # Fallback to a simple rule-based approach
            return self._fallback_sentiment(text)
        
        try:
            # Preprocess text
            clean_text = self.preprocess_text(text)
            if not clean_text:
                return SentimentResult(
                    text=text,
                    sentiment='neutral',
                    score=0.0,
                    confidence=0.0,
                    model_used='FinBERT',
                    timestamp=datetime.now()
                )
            
            # Run inference
            results = self.classifier(clean_text)
            
            # Process results
            sentiment_scores = {result['label'].lower(): result['score'] for result in results[0]}
            
            # Determine primary sentiment
            primary_sentiment = max(sentiment_scores.keys(), key=lambda k: sentiment_scores[k])
            confidence = sentiment_scores[primary_sentiment]
            
            # Calculate normalized score (-1 to 1)
            if primary_sentiment == 'positive':
                score = sentiment_scores.get('positive', 0.5) - sentiment_scores.get('negative', 0.0)
            elif primary_sentiment == 'negative':
                score = sentiment_scores.get('negative', 0.5) - sentiment_scores.get('positive', 0.0)
                score = -score  # Make negative
            else:  # neutral
                score = sentiment_scores.get('neutral', 0.5) - max(
                    sentiment_scores.get('positive', 0.0),
                    sentiment_scores.get('negative', 0.0)
                )
                score = 0.0  # Neutral is always 0
            
            # Clamp score to [-1, 1]
            score = max(-1.0, min(1.0, score))
            
            return SentimentResult(
                text=text,
                sentiment=primary_sentiment,
                score=score,
                confidence=confidence,
                model_used='FinBERT',
                timestamp=datetime.now()
            )
            
        except Exception as e:
            logger.error(f"Error analyzing sentiment with FinBERT: {e}")
            return self._fallback_sentiment(text)
    
    async def analyze_batch(self, texts: List[str]) -> List[SentimentResult]:
        """Analyze sentiment of multiple texts in batches"""
        if not await self._load_model():
            return [self._fallback_sentiment(text) for text in texts]
        
        results = []
        
        # Process in batches
        for i in range(0, len(texts), self.batch_size):
            batch = texts[i:i + self.batch_size]
            batch_results = []
            
            try:
                # Preprocess batch
                clean_texts = [self.preprocess_text(text) for text in batch]
                
                # Run inference on batch
                batch_outputs = self.classifier(clean_texts)
                
                for j, (original_text, outputs) in enumerate(zip(batch, batch_outputs)):
                    try:
                        # Process individual result
                        sentiment_scores = {result['label'].lower(): result['score'] for result in outputs}
                        
                        primary_sentiment = max(sentiment_scores.keys(), key=lambda k: sentiment_scores[k])
                        confidence = sentiment_scores[primary_sentiment]
                        
                        # Calculate normalized score
                        if primary_sentiment == 'positive':
                            score = sentiment_scores.get('positive', 0.5) - sentiment_scores.get('negative', 0.0)
                        elif primary_sentiment == 'negative':
                            score = sentiment_scores.get('negative', 0.5) - sentiment_scores.get('positive', 0.0)
                            score = -score
                        else:
                            score = 0.0
                        
                        score = max(-1.0, min(1.0, score))
                        
                        batch_results.append(SentimentResult(
                            text=original_text,
                            sentiment=primary_sentiment,
                            score=score,
                            confidence=confidence,
                            model_used='FinBERT',
                            timestamp=datetime.now()
                        ))
                        
                    except Exception as e:
                        logger.warning(f"Error processing batch item {j}: {e}")
                        batch_results.append(self._fallback_sentiment(original_text))
                
            except Exception as e:
                logger.error(f"Error processing batch {i//self.batch_size}: {e}")
                batch_results = [self._fallback_sentiment(text) for text in batch]
            
            results.extend(batch_results)
            
            # Small delay to prevent overwhelming the system
            await asyncio.sleep(0.1)
        
        return results
    
    def _fallback_sentiment(self, text: str) -> SentimentResult:
        """Fallback sentiment analysis using simple keyword matching"""
        positive_keywords = [
            'buy', 'bullish', 'positive', 'good', 'great', 'excellent', 'strong',
            'growth', 'profit', 'gain', 'rise', 'increase', 'up', 'beat', 'outperform',
            'recommend', 'upgrade', 'overweight', 'target raised', 'momentum'
        ]
        
        negative_keywords = [
            'sell', 'bearish', 'negative', 'bad', 'poor', 'weak', 'decline',
            'loss', 'fall', 'decrease', 'down', 'miss', 'underperform',
            'downgrade', 'underweight', 'target lowered', 'concern', 'risk'
        ]
        
        text_lower = text.lower()
        positive_count = sum(1 for word in positive_keywords if word in text_lower)
        negative_count = sum(1 for word in negative_keywords if word in text_lower)
        
        if positive_count > negative_count:
            sentiment = 'positive'
            score = min(0.8, positive_count * 0.2)
            confidence = min(0.6, positive_count * 0.15)
        elif negative_count > positive_count:
            sentiment = 'negative'
            score = -min(0.8, negative_count * 0.2)
            confidence = min(0.6, negative_count * 0.15)
        else:
            sentiment = 'neutral'
            score = 0.0
            confidence = 0.3
        
        return SentimentResult(
            text=text,
            sentiment=sentiment,
            score=score,
            confidence=confidence,
            model_used='Fallback',
            timestamp=datetime.now()
        )
    
    def get_model_info(self) -> Dict[str, Any]:
        """Get information about the loaded model"""
        return {
            'model_name': self.model_name,
            'device': str(self.device),
            'model_loaded': self._model_loaded,
            'batch_size': self.batch_size,
            'max_length': self.max_length,
            'confidence_threshold': self.confidence_threshold
        }