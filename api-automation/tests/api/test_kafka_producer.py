
import json
from unittest.mock import MagicMock, patch

from api_framework.kafka.kafka_config import KafkaConfig
from api_framework.kafka.kafka_producer import KafkaProducer


def test_kafka_producer_serializes_payload_to_json_bytes():
    config = KafkaConfig(
        bootstrap_servers="localhost:9092",
        consumer_group="test-group",
        connection_timeout=10,
        event_timeout=30,
        poll_timeout=30
    )

    mock_producer = MagicMock()
    mock_producer.flush.return_value = 0

    with patch(
        "api_framework.kafka.kafka_producer.KafkaClientFactory.create_producer",
        return_value=mock_producer,
    ):
        producer = KafkaProducer(config)

        payload = {"user_id": 101, "name": "Abhijit"}

        producer.publish(
            topic="users",
            payload=payload,
        )

    mock_producer.produce.assert_called_once()    

    call_args = mock_producer.produce.call_args

    assert call_args.kwargs["topic"] == "users"
    
    assert call_args.kwargs["value"] == json.dumps(payload).encode("utf-8")
    assert call_args.kwargs["key"] is None
    assert callable(call_args.kwargs["callback"])

    mock_producer.poll.assert_called_once_with(0)
    mock_producer.flush.assert_called_once_with(30)
    




def test_kafka_producer_delivery_failure():

    config = KafkaConfig(
        bootstrap_servers="localhost:9092",
        consumer_group="test-group",
        connection_timeout=10,
        event_timeout=30,
        poll_timeout=30
    )



    mock_producer = MagicMock()
    mock_producer.flush.return_value = 0



    def simulate_delivery_error(*args, **kwargs):


        callback = kwargs["callback"]

        error = RuntimeError("Kafka delivery failed")


        callback(error, None)



    with patch(
        "api_framework.kafka.kafka_producer.KafkaClientFactory.create_producer",
        return_value=mock_producer,
    ):
        producer = KafkaProducer(config)
        mock_producer.produce.side_effect = simulate_delivery_error
        try:

            producer.publish(
                topic="users",
                payload={"user_id": 101},
            )
        except RuntimeError as error:

            # Check the important error text, not exact formatting
            assert "Kafka delivery failed" in str(error)

        else:

            raise AssertionError(
                "Expected RuntimeError was not raised"
            )
