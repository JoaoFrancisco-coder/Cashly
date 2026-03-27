from pydantic import BaseModel
from typing import Optional

class UserCreate(BaseModel):
    name: str
    email: str
    password: str

class UserLogin(BaseModel):
    email: str
    password: str

class ExpenseCreate(BaseModel):
    description: str
    amount: float
    date: str
    category_id: str

class CategoryCreate(BaseModel):
    name: str