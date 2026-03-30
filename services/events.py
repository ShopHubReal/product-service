"""
RabbitMQ event publisher for product events.
"""
import pika
import json
from datetime import datetime
from typing import Optional, Dict, Any
from uuid import UUID
from config import config
import logging

logger = logging.getLogger(__name__)


class EventPublisher:
    """Publisher for product events to RabbitMQ."""

    def __init__(self):
        self.connection = None
        self.channel = None
        self._connect()

    def _connect(self):
        """Establish connection to RabbitMQ."""
        try:
            parameters = pika.URLParameters(config.RABBITMQ_URL)
            self.connection = pika.BlockingConnection(parameters)
            self.channel = self.connection.channel()

            # Declare exchange (idempotent)
            self.channel.exchange_declare(
                exchange=config.RABBITMQ_EXCHANGE,
                exchange_type='topic',
                durable=True
            )
            logger.info(f"Connected to RabbitMQ exchange: {config.RABBITMQ_EXCHANGE}")
        except Exception as e:
            logger.error(f"Failed to connect to RabbitMQ: {e}")
            self.connection = None
            self.channel = None

    def _ensure_connection(self):
        """Ensure connection is alive, reconnect if needed."""
        if not self.connection or self.connection.is_closed:
            logger.warning("RabbitMQ connection closed, reconnecting...")
            self._connect()

    def publish_event(self, routing_key: str, event_data: Dict[str, Any]):
        """
        Publish an event to RabbitMQ.

        Args:
            routing_key: Event routing key (e.g., 'product.created')
            event_data: Event payload as dictionary
        """
        try:
            self._ensure_connection()

            if not self.channel:
                logger.error("Cannot publish event: RabbitMQ channel not available")
                return

            # Convert UUIDs to strings for JSON serialization
            serialized_data = self._serialize_event(event_data)

            message = json.dumps(serialized_data)

            self.channel.basic_publish(
                exchange=config.RABBITMQ_EXCHANGE,
                routing_key=routing_key,
                body=message,
                properties=pika.BasicProperties(
                    delivery_mode=2,  # Persistent message
                    content_type='application/json'
                )
            )
            logger.info(f"Published event: {routing_key} - {event_data.get('product_id')}")
        except Exception as e:
            logger.error(f"Failed to publish event {routing_key}: {e}")

    def _serialize_event(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Serialize event data, converting UUIDs to strings."""
        serialized = {}
        for key, value in data.items():
            if isinstance(value, UUID):
                serialized[key] = str(value)
            elif isinstance(value, datetime):
                serialized[key] = value.isoformat()
            else:
                serialized[key] = value
        return serialized

    def publish_product_created(self, product_id: UUID, designer_id: UUID):
        """Publish product.created event."""
        event_data = {
            "event_type": "product.created",
            "product_id": product_id,
            "designer_id": designer_id,
            "timestamp": datetime.utcnow()
        }
        self.publish_event("product.created", event_data)

    def publish_product_updated(self, product_id: UUID, designer_id: UUID, changes: Optional[Dict[str, Any]] = None):
        """Publish product.updated event."""
        event_data = {
            "event_type": "product.updated",
            "product_id": product_id,
            "designer_id": designer_id,
            "timestamp": datetime.utcnow(),
            "changes": changes or {}
        }
        self.publish_event("product.updated", event_data)

    def publish_product_deleted(self, product_id: UUID, designer_id: UUID):
        """Publish product.deleted event."""
        event_data = {
            "event_type": "product.deleted",
            "product_id": product_id,
            "designer_id": designer_id,
            "timestamp": datetime.utcnow()
        }
        self.publish_event("product.deleted", event_data)

    def close(self):
        """Close RabbitMQ connection."""
        if self.connection and not self.connection.is_closed:
            self.connection.close()
            logger.info("Closed RabbitMQ connection")


# Global event publisher instance
event_publisher = EventPublisher()
