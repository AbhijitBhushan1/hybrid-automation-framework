
import os
import uuid

import httpx

from api_framework.kafka.kafka_config import KafkaConfig
from api_framework.kafka.kafka_consumer import KafkaConsumer
from api_framework.utils.config_loader import load_config

pytest.skip("Skipping entire module", allow_module_level=True)

def test_create_user_api_publishes_kafka_event():
    # Load Kafka connection settings from QA configuration.
    config_data = load_config("qa")
    kafka_data = config_data["kafka"].copy()

    # Isolate this test with a unique correlation ID and consumer group.
    correlation_id = str(uuid.uuid4())
    kafka_data["consumer_group"] = (
        f"kafka-api-event-test-{correlation_id}"
    )

    config = KafkaConfig.from_dict(kafka_data)

    # Must match the topic configured in the sample backend.
    topic = os.getenv(
        "KAFKA_USERS_TOPIC",
        "sample-users-events",
    )

    # Local sample backend.
    base_url = os.getenv(
        "SAMPLE_BACKEND_BASE_URL",
        "http://localhost:8001",
    )

    # Use a unique email because the database enforces uniqueness.
    user_payload = {
        "name": "Kafka Integration Test User",
        "email": f"kafka-test-{correlation_id}@example.com",
        "age": 30,
    }

    consumer = KafkaConsumer(config)

    try:
        # Trigger the backend. The backend itself publishes the event.
        response = httpx.post(
            f"{base_url}/users",
            json=user_payload,
            headers={"X-Correlation-ID": correlation_id},
            timeout=15,
        )

        assert response.status_code == 201, response.text

        created_user = response.json()

        # Wait for the event published by the backend.
        actual_event = consumer.wait_for_event(
            topic=topic,
            expected_correlation_id=correlation_id,
        )

        # Validate the event contract.
        assert actual_event["event_type"] == "UserCreated"
        assert actual_event["correlation_id"] == correlation_id
        assert actual_event["data"] == created_user

        # Validate key fields explicitly for clearer failures.
        assert actual_event["data"]["name"] == user_payload["name"]
        assert actual_event["data"]["email"] == user_payload["email"]
        assert actual_event["data"]["age"] == user_payload["age"]

    finally:
        consumer.close()
