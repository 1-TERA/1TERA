import logging
import sys
import json
from datetime import datetime

class JsonFormatter(logging.Formatter):
    """
    Formatter that outputs JSON strings after parsing the LogRecord.
    """
    def format(self, record):
        log_record = {
            "timestamp": datetime.fromtimestamp(record.created).isoformat(),
            "level": record.levelname,
            "message": record.getMessage(),
            "module": record.module,
            "funcName": record.funcName,
            "lineNo": record.lineno
        }
        
        if record.exc_info:
            log_record["exception"] = self.formatException(record.exc_info)
            
        return json.dumps(log_record)

def setup_logger(name=__name__, level=logging.INFO):
    """
    Setup a logger with JSON formatting for Docker compatibility.
    """
    logger = logging.getLogger(name)
    
    # Check if logger already has handlers to avoid duplicate logs
    if not logger.handlers:
        logger.setLevel(level)
        
        handler = logging.StreamHandler(sys.stdout)
        handler.setLevel(level)
        
        # Use JSON formatter for structured logging suitable for Docker/ELK
        formatter = JsonFormatter()
        handler.setFormatter(formatter)
        
        logger.addHandler(handler)
        
    return logger

# Create a default logger instance for general use
log = setup_logger("onetera_core")
