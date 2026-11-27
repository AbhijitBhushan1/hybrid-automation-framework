
from dataclasses import dataclass
from typing import Any


@dataclass
class KafkaConfig:
    bootstrap_servers: str
    consumer_group: str
    connection_timeout: int
    event_timeout: int
    poll_timeout: int

    @classmethod
    def from_dict(cls, config: dict[str, Any]) -> "KafkaConfig":
        return cls(
            bootstrap_servers=config["bootstrap_servers"],
            consumer_group=config["consumer_group"],
            connection_timeout=config["connection_timeout"],
            event_timeout=config["event_timeout"],
            poll_timeout=config["poll_timeout"]
        )
        
    def __post_init__(self) -> None:
            if not self.bootstrap_servers.strip():
                raise ValueError("Kafka bootstrap_servers cannot be empty")
    
            if not self.consumer_group.strip():
                raise ValueError("Kafka consumer_group cannot be empty")
    
            if self.connection_timeout <= 0:
                raise ValueError("Kafka connection_timeout must be greater than 0")
    
            if self.event_timeout <= 0:
                raise ValueError("Kafka event_timeout must be greater than 0")
            
            if self.poll_timeout <= 0:
                raise ValueError("Kafka poll_timeout must be greater than 0")
        
    
    
