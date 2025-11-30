"""
Custom Uvicorn logging configuration for JSON formatted access logs.
"""

import logging
import sys
from pythonjsonlogger import jsonlogger
from config.settings import SERVICE_NAME, LOG_LEVEL


class UvicornAccessFormatter(jsonlogger.JsonFormatter):
    """JSON formatter for Uvicorn access logs."""

    def add_fields(self, log_record, record, message_dict):
        super(UvicornAccessFormatter, self).add_fields(log_record, record, message_dict)

        # Remove unwanted fields (color codes, etc.)
        log_record.pop('color_message', None)
        log_record.pop('taskName', None)  # Remove taskName if not needed

        # Add standard fields
        log_record['service'] = SERVICE_NAME
        log_record['logger'] = record.name
        log_record['level'] = record.levelname
        log_record['levelname'] = record.levelname

        # Add timestamp
        if 'timestamp' not in log_record:
            from datetime import datetime
            log_record['timestamp'] = datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%S')

        # Parse uvicorn access log format if present
        # Format: "127.0.0.1:46238 - "POST /api/query HTTP/1.1" 200 OK"
        if hasattr(record, 'args') and len(record.args) >= 4:
            try:
                client_addr = str(record.args[0]) if len(record.args) > 0 else None
                method = str(record.args[1]) if len(record.args) > 1 else None
                path = str(record.args[2]) if len(record.args) > 2 else None
                status_code = int(record.args[4]) if len(record.args) > 4 else None

                log_record['client_addr'] = client_addr
                log_record['method'] = method
                log_record['path'] = path
                log_record['status_code'] = status_code
                log_record['http_version'] = str(record.args[3]) if len(record.args) > 3 else None
            except (IndexError, ValueError, TypeError):
                pass


def setup_uvicorn_logging():
    """Configure uvicorn loggers to use JSON formatting."""

    # JSON formatter - don't use rename_fields to avoid KeyError
    formatter = UvicornAccessFormatter(
        '%(levelname)s %(name)s %(message)s'
    )

    # Configure uvicorn.access logger
    access_logger = logging.getLogger("uvicorn.access")
    access_logger.handlers.clear()

    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(formatter)
    access_logger.addHandler(handler)
    access_logger.setLevel(LOG_LEVEL)
    access_logger.propagate = False

    # Configure uvicorn.error logger
    error_logger = logging.getLogger("uvicorn.error")
    error_logger.handlers.clear()

    error_handler = logging.StreamHandler(sys.stderr)
    error_handler.setFormatter(formatter)
    error_logger.addHandler(error_handler)
    error_logger.setLevel(LOG_LEVEL)
    error_logger.propagate = False

    # Configure main uvicorn logger
    uvicorn_logger = logging.getLogger("uvicorn")
    uvicorn_logger.handlers.clear()

    uvicorn_handler = logging.StreamHandler(sys.stdout)
    uvicorn_handler.setFormatter(formatter)
    uvicorn_logger.addHandler(uvicorn_handler)
    uvicorn_logger.setLevel(LOG_LEVEL)
    uvicorn_logger.propagate = False
