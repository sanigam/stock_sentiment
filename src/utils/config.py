"""
Configuration management and utilities
"""
import os
import yaml
from typing import Dict, Any, Optional
from pathlib import Path
import logging
from dotenv import load_dotenv

logger = logging.getLogger(__name__)

class ConfigManager:
    """Manage application configuration from YAML files and environment variables"""
    
    def __init__(self, config_path: Optional[str] = None):
        self.config_path = config_path or self._find_config_file()
        self.config = {}
        self._load_environment()
        self._load_config()
    
    def _find_config_file(self) -> str:
        """Find the configuration file"""
        possible_paths = [
            "config/config.yaml",
            "config/config.yml",
            "../config/config.yaml",
            "../../config/config.yaml"
        ]
        
        for path in possible_paths:
            if os.path.exists(path):
                return path
        
        # Return default path even if it doesn't exist
        return "config/config.yaml"
    
    def _load_environment(self):
        """Load environment variables from .env file"""
        load_dotenv()
    
    def _load_config(self):
        """Load configuration from YAML file"""
        try:
            if os.path.exists(self.config_path):
                with open(self.config_path, 'r') as file:
                    self.config = yaml.safe_load(file) or {}
                logger.info(f"Loaded configuration from {self.config_path}")
            else:
                logger.warning(f"Configuration file not found: {self.config_path}")
                self.config = self._get_default_config()
        except Exception as e:
            logger.error(f"Error loading configuration: {e}")
            self.config = self._get_default_config()
    
    def get(self, key: str, default: Any = None) -> Any:
        """Get configuration value using dot notation (e.g., 'app.name')"""
        keys = key.split('.')
        value = self.config
        
        for k in keys:
            if isinstance(value, dict) and k in value:
                value = value[k]
            else:
                return default
        
        return value
    
    def get_data_sources_config(self) -> Dict[str, Any]:
        """Get data sources configuration"""
        return self.get('data_sources', {})
    
    def get_sentiment_config(self) -> Dict[str, Any]:
        """Get sentiment analysis configuration"""
        return self.get('sentiment', {})
    
    def get_recommendation_config(self) -> Dict[str, Any]:
        """Get recommendation engine configuration"""
        return self.get('recommendations', {})
    
    def get_cache_config(self) -> Dict[str, Any]:
        """Get caching configuration"""
        return self.get('cache', {})
    
    def get_ui_config(self) -> Dict[str, Any]:
        """Get UI configuration"""
        return self.get('ui', {})
    
    def is_debug_mode(self) -> bool:
        """Check if debug mode is enabled"""
        return self.get('app.debug', False) or os.getenv('DEBUG', 'false').lower() == 'true'
    
    def get_log_level(self) -> str:
        """Get logging level"""
        return os.getenv('LOG_LEVEL', self.get('logging.level', 'INFO'))
    
    def _get_default_config(self) -> Dict[str, Any]:
        """Get default configuration when no config file is found"""
        return {
            'app': {
                'name': 'Stock Sentiment Analysis',
                'version': '1.0.0',
                'debug': False
            },
            'data_sources': {
                'reddit': {
                    'enabled': True,
                    'subreddits': ['stocks', 'investing'],
                    'post_limit': 100,
                    'time_filter': 'day'
                },
                'yahoo_finance': {
                    'enabled': True,
                    'news_limit': 20
                },
                'finnhub': {
                    'enabled': True,
                    'news_limit': 50,
                    'rate_limit': 60
                }
            },
            'sentiment': {
                'model': 'ProsusAI/finbert',
                'batch_size': 16,
                'max_length': 512,
                'confidence_threshold': 0.7
            },
            'recommendations': {
                'thresholds': {
                    'strong_buy': 0.6,
                    'buy': 0.3,
                    'hold_upper': 0.3,
                    'hold_lower': -0.3,
                    'sell': -0.3,
                    'strong_sell': -0.6
                }
            },
            'cache': {
                'enabled': True,
                'ttl': 3600,
                'type': 'memory'
            },
            'ui': {
                'theme': 'light',
                'refresh_interval': 300,
                'max_stocks': 10
            }
        }