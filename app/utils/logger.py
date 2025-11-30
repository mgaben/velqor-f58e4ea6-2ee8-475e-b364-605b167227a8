import logging
import sys
from pythonjsonlogger import jsonlogger
from config.settings import LOG_LEVEL, LOG_FORMAT_JSON, SERVICE_NAME


class CustomJsonFormatter(jsonlogger.JsonFormatter):
    """Custom JSON formatter with additional fields."""

    def add_fields(self, log_record, record, message_dict):
        super(CustomJsonFormatter, self).add_fields(log_record, record, message_dict)

        # Add standard fields
        log_record['service'] = SERVICE_NAME
        log_record['level'] = record.levelname
        log_record['logger'] = record.name

        # Rename timestamp field for clarity
        if 'asctime' in log_record:
            log_record['timestamp'] = log_record.pop('asctime')


def setup_logger(name: str) -> logging.Logger:
    """
    Set up and configure a JSON structured logger.

    Logs are formatted as JSON for compatibility with logging tools like:
    - ELK Stack (Elasticsearch, Logstash, Kibana)
    - Splunk
    - Datadog
    - AWS CloudWatch
    - Grafana Loki
    """
    logger = logging.getLogger(name)
    logger.setLevel(getattr(logging, LOG_LEVEL))

    if not logger.handlers:
        handler = logging.StreamHandler(sys.stdout)
        handler.setLevel(getattr(logging, LOG_LEVEL))

        if LOG_FORMAT_JSON:
            # JSON structured logging (recommended for production)
            formatter = CustomJsonFormatter(
                '%(asctime)s %(levelname)s %(name)s %(message)s',
                datefmt='%Y-%m-%dT%H:%M:%S'
            )
        else:
            # Standard text logging (for local development)
            formatter = logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
            )

        handler.setFormatter(formatter)
        logger.addHandler(handler)

    return logger
