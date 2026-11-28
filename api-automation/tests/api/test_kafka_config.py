
import pytest

from api_framework.kafka.kafka_config import KafkaConfig
from api_framework.utils.config_loader import load_config

from api_framework.kafka.kafka_client import KafkaClientFactory



def test_kafka_config_loads_from_qa_yaml():
    kafka_settings = load_config("qa")["kafka"]

    config = KafkaConfig.from_dict(kafka_settings)
    
    assert config.bootstrap_servers == "localhost:9092"
    assert config.consumer_group == "automation-test-group"
    assert config.connection_timeout == 10
    assert config.event_timeout == 30


def test_kafka_config_rejects_empty_bootstrap_servers():
    with pytest.raises(ValueError, match="bootstrap_servers cannot be empty"):
        KafkaConfig("", "test-group", 10, 30,5)


def test_kafka_config_rejects_empty_consumer_group():
    with pytest.raises(ValueError, match="consumer_group cannot be empty"):
        KafkaConfig("localhost:9092", "", 10, 30,5)


@pytest.mark.parametrize("timeout", [0, -1])
def test_kafka_config_rejects_invalid_connection_timeout(timeout):
    with pytest.raises(
        ValueError,
        match="connection_timeout must be greater than 0",
    ):
        KafkaConfig("localhost:9092", "test-group", timeout, 30,5)


@pytest.mark.parametrize("timeout", [0, -1])
def test_kafka_config_rejects_invalid_event_timeout(timeout):
    with pytest.raises(
        ValueError,
        match="event_timeout must be greater than 0",
    ):
        KafkaConfig("localhost:9092", "test-group", 10, timeout,5)
        

def test_kafka_producer_can_be_created_from_config():
    kafka_settings = load_config("qa")["kafka"]
    config = KafkaConfig.from_dict(kafka_settings)

    producer = KafkaClientFactory.create_producer(config)

    assert producer is not None
    


def test_kafka_consumer_can_be_created_from_config():
    kafka_settings = load_config("qa")["kafka"]
    config = KafkaConfig.from_dict(kafka_settings)

    consumer = KafkaClientFactory.create_consumer(config)

    assert consumer is not None
    consumer.close()



