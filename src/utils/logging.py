"""
Logging utilities for the application
"""
import logging
import sys
from datetime import datetime
from pathlib import Path
from typing import Optional

def setup_logging(
    level: str = "INFO",
    log_file: Optional[str] = None,
    format_string: Optional[str] = None
) -> logging.Logger:
    """Setup application logging with console and optional file output"""
    
    # Create logs directory if needed
    if log_file:
        log_path = Path(log_file)
        log_path.parent.mkdir(parents=True, exist_ok=True)
    
    # Default format
    if not format_string:
        format_string = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    
    # Configure root logger
    logging.basicConfig(
        level=getattr(logging, level.upper()),
        format=format_string,
        handlers=[]
    )
    
    # Get root logger
    logger = logging.getLogger()
    
    # Console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(getattr(logging, level.upper()))
    console_formatter = logging.Formatter(format_string)
    console_handler.setFormatter(console_formatter)
    logger.addHandler(console_handler)
    
    # File handler if specified
    if log_file:
        file_handler = logging.FileHandler(log_file)
        file_handler.setLevel(getattr(logging, level.upper()))
        file_formatter = logging.Formatter(format_string)
        file_handler.setFormatter(file_formatter)
        logger.addHandler(file_handler)
    
    return logger

class StreamlitLogHandler(logging.Handler):
    """Custom log handler for Streamlit applications"""
    
    def __init__(self):
        super().__init__()
        self.logs = []
        self.max_logs = 100
    
    def emit(self, record):
        """Emit a log record"""
        try:
            msg = self.format(record)
            self.logs.append({
                'timestamp': datetime.fromtimestamp(record.created),
                'level': record.levelname,
                'message': msg,
                'logger': record.name
            })
            
            # Keep only the last max_logs entries
            if len(self.logs) > self.max_logs:
                self.logs = self.logs[-self.max_logs:]
                
        except Exception:
            self.handleError(record)
    
    def get_logs(self, level: Optional[str] = None, count: Optional[int] = None):
        """Get recent log entries"""
        logs = self.logs
        
        if level:
            logs = [log for log in logs if log['level'] == level.upper()]
        
        if count:
            logs = logs[-count:]
        
        return logs
    
    def clear_logs(self):
        """Clear all stored logs"""
        self.logs.clear()