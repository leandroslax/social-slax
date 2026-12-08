from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, HttpUrl


class Login(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=256)


class UserCreate(BaseModel):
    email: EmailStr
    name: str = Field(min_length=2, max_length=100)
    password: str = Field(min_length=12, max_length=256)
    role: Literal['admin', 'editor', 'viewer'] = 'editor'


class Bootstrap(UserCreate):
    token: str = Field(min_length=32, max_length=256)


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    email: str
    name: str
    role: str
    active: bool


class BriefInput(BaseModel):
    title: str = Field(min_length=5, max_length=180)
    summary: str = Field(default='', max_length=10000)
    category: str = Field(min_length=2, max_length=60)
    sources: list[HttpUrl] = Field(default_factory=list, max_length=20)
    risk: Literal['low', 'sensitive'] = 'low'


class BriefEdit(BriefInput):
    version: int = Field(ge=1)


class Review(BaseModel):
    action: Literal['submit', 'approve', 'reject', 'reopen']
    version: int = Field(ge=1)
    verification_notes: str = Field(default='', max_length=5000)
    verified: bool = False


class Preferences(BaseModel):
    brand_name: str = Field(min_length=2, max_length=60)
    editorial_tone: str = Field(min_length=3, max_length=500)
    categories: list[str] = Field(min_length=1, max_length=20)


class ChangePassword(BaseModel):
    current_password: str = Field(min_length=1, max_length=256)
    new_password: str = Field(min_length=12, max_length=256)
