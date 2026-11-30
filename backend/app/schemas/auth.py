from pydantic import BaseModel, EmailStr, Field


class RegisterRequest(BaseModel):
    password: str = Field(min_length=8)
    email: EmailStr | None = None
    mobile: str | None = Field(default=None, min_length=8, max_length=32)
    full_name: str | None = None


class VerifyOtpRequest(BaseModel):
    challenge_id: str
    code: str = Field(min_length=4, max_length=8)


class LoginRequest(BaseModel):
    identifier: str
    password: str


class PasswordResetRequest(BaseModel):
    identifier: str


class PasswordResetConfirm(BaseModel):
    challenge_id: str
    code: str
    new_password: str = Field(min_length=8)


class RoleOut(BaseModel):
    code: str

    model_config = {"from_attributes": True}


class UserOut(BaseModel):
    id: str
    email: str | None
    mobile: str | None
    full_name: str | None
    status: str
    roles: list[RoleOut]

    model_config = {"from_attributes": True}


class RegisterResponse(BaseModel):
    user: UserOut
    challenge_id: str
    mock_otp: str | None = Field(
        default=None,
        description="Present only when OTP_PROVIDER=dev (labeled mock).",
    )


class OtpChallengeResponse(BaseModel):
    challenge_id: str | None
    mock_otp: str | None = None
    message: str
