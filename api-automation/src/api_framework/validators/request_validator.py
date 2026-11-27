from  typing import Any,TypeVar

from pydantic import BaseModel

ModelType = TypeVar("ModelType",bound=BaseModel)

class RequestValidator:
    @staticmethod
    
    def validate(
        payload:Any,
        model:type[ModelType],
        strict:bool = False
    
    )->ModelType:
        return model.model_validate(
            payload,
            strict=strict
            )