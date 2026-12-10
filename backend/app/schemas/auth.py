"""Auth request and response bodies (docs/06_API_CONTRACT.md, Auth)."""

from pydantic import BaseModel, ConfigDict, Field, SecretStr, model_validator

from app.schemas.common import Role


class DemoLoginRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: str | None = None
    role: Role | None = None

    @model_validator(mode="after")
    def _needs_one(self) -> "DemoLoginRequest":
        if self.email is None and self.role is None:
            raise ValueError("send an email or a role")
        return self


class LoginRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: str = Field(min_length=3, max_length=320)
    password: SecretStr = Field(min_length=1, max_length=200)


class SignInOptions(BaseModel):
    demo_login: bool
    password_login: bool


class User(BaseModel):
    id: str
    email: str
    full_name: str
    role: Role
    avatar_url: str | None = None


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: User
