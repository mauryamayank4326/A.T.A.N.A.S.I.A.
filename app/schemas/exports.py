from pydantic import BaseModel


class ExportFormatInfo(BaseModel):
    name: str
    content_type: str
    description: str
