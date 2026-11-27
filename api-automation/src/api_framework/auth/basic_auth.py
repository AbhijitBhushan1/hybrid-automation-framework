import base64
from typing import Any


from api_framework.auth.base_auth import BaseAuth

class BasicAuth(BaseAuth):

    def __init__(self,username:str,password:Any):
        if not username or not password:
            raise ValueError("username and password are required")
        self.username=username
        self.password=password


    def authenticate(self)->dict[str,str]:
        credential=f"{self.username}:{self.password}"
        encoded_credential=base64.b64encode(
            credential.encode("utf-8")).decode("utf-8")
        return {"Authorization": f"Basic {encoded_credential}"}
        