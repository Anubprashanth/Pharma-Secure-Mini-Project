from pydantic import BaseModel
from typing import Optional

class ConnectionTestRequest(BaseModel):
    connection_type: str
    host: str
    port: int
    user: str
    password: str
    ssl_details: Optional[str] = None
    service_name: Optional[str] = None
    file_path: Optional[str] = None
    connection_string: Optional[str] = None

class SaveConnectionRequest(BaseModel):
    name: str
    details: ConnectionTestRequest
    save_password: bool

class ListTablesRequest(BaseModel):
    host: str
    port: int
    user: str
    password: str
    database: str
