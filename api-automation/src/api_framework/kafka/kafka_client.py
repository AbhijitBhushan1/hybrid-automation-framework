
from confluent_kafka import Producer,Consumer

from api_framework.kafka.kafka_config import KafkaConfig


class KafkaClientFactory:

    @staticmethod
    def create_producer(config: KafkaConfig) -> Producer:
        producer_config = {
            "bootstrap.servers": config.bootstrap_servers,
            "socket.connection.setup.timeout.ms": config.connection_timeout * 1000,
        }

        return Producer(producer_config)
    
    @staticmethod
    
    def create_consumer(config:KafkaConfig)->Consumer:
        consumer_config={
            "bootstrap.servers":config.bootstrap_servers,
            "group.id":config.consumer_group,
            "socket.connection.setup.timeout.ms": config.connection_timeout * 1000,
            "auto.offset.reset": "earliest",
            "enable.auto.commit": False,
            
        } 
        return Consumer(consumer_config)
    
    
