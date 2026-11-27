
import json
import time
from typing import Any

from api_framework.kafka.kafka_client import KafkaClientFactory
from api_framework.kafka.kafka_config import KafkaConfig


class KafkaConsumer:
    def __init__(self, config: KafkaConfig) -> None:
        self.config = config
        self._consumer = KafkaClientFactory.create_consumer(config)

    def wait_for_event(
        self,
        topic: str,
        expected_correlation_id: str,
    ) -> dict[str, Any]:
        if not topic.strip():
            raise ValueError("Kafka topic cannot be empty")

        if not expected_correlation_id.strip():
            raise ValueError("Expected correlation ID cannot be empty")

        self._consumer.subscribe([topic])

        deadline = time.monotonic() + self.config.event_timeout

        while time.monotonic() < deadline:
            remaining_time = deadline - time.monotonic()

            message = self._consumer.poll(
                timeout=min(
                    self.config.poll_timeout,
                    remaining_time,
                )
            )

            if message is None:
                continue

            if message.error():
                raise RuntimeError(
                    f"Kafka consumer error: {message.error()}"
                )

            raw_value = message.value().decode("utf-8")
            event = json.loads(raw_value)

            # Advance past this record so it is not repeatedly read.
            self._consumer.commit(
                message=message,
                asynchronous=False,
            )

            actual_correlation_id = event.get("correlation_id")

            if actual_correlation_id != expected_correlation_id:
                continue

            return event

        raise TimeoutError(
            f"No Kafka event with correlation ID "
            f"'{expected_correlation_id}' received from topic "
            f"'{topic}' within {self.config.event_timeout} seconds"
        )

    def close(self) -> None:
        self._consumer.close()
