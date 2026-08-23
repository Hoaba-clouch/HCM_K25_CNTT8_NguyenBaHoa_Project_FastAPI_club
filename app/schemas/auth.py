from pydantic import BaseModel, Field


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int = Field(gt=0)


class RefreshTokenRequest(BaseModel):
    refresh_token: str = Field(min_length=1)
