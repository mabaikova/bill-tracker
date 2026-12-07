from pydantic import BaseModel


class TransactionResponse(BaseModel):
    id: int
    date: str
    description: str
    amount: float
    category: str


class SpendingSummaryResponse(BaseModel):
    category: str
    total_amount: float


class CategoryCreate(BaseModel):
    name: str


class CategoryUpdate(BaseModel):
    name: str


class KeywordCreate(BaseModel):
    name: str


class ImportResponse(BaseModel):
    message: str
    inserted_count: int
    duplicate_count: int


class MessageResponse(BaseModel):
    message: str
