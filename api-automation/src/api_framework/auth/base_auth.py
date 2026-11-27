from abc import ABC,abstractmethod

class BaseAuth(ABC):
    @abstractmethod
    def authenticate(self)->dict[str,str]:
        pass