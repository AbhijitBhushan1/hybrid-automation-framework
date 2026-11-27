import json 
from typing import Any 

from api_framework.kafka.kafka_config import KafkaConfig
from api_framework.kafka.kafka_client import KafkaClientFactory

class KafkaProducer:
    
    def __init__(self,config:KafkaConfig)->None:
        self.config=config
        self._producer=KafkaClientFactory.create_producer(config)
        
    def publish(self,
                topic:str,
                payload:dict[str,Any],
                key: str | None = None,
                )-> None:
        
        if not topic.strip():
            raise ValueError("Kafka topic can not be empty")
        
        deliver_result:dict[str,Any] ={}
        
        def delivery_callback(error,message)->None:
            if error:
                deliver_result["error"]=error
            
            else:
                deliver_result["message"]=message
        
        self._producer.produce(
            topic=topic,
            key=key.encode("utf-8") if key else None,
            value=json.dumps(payload).encode("utf-8"),
            callback=delivery_callback
        )
        self._producer.poll(0)
        remaining=self._producer.flush(self.config.event_timeout)
        
        if remaining > 0:
            
            raise TimeoutError(
                f"kafka message deloivery timedout for the topic:{topic}"
            )
        
        if deliver_result.get("error"):
            raise RuntimeError(
                f"kafka message delivery failed :"
                f"{deliver_result['error']}"
            )
            
        
        
    
        