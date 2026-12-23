from datetime import date
from decimal import Decimal
from typing import Literal
from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


class EmployeeInput(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    name: str = Field(min_length=1, max_length=120)
    email: EmailStr = Field(max_length=254)
    salary: Decimal = Field(ge=0, le=Decimal("9999999999.99"), decimal_places=2)
    effective_lines: int = Field(ge=0, le=2147483647)
    leaves: int = Field(ge=0, le=2147483647)
    department: str = Field(default="", max_length=100)
    job_title: str = Field(default="", max_length=120)
    joining_date: date | None = None
    status: Literal["active", "on_leave", "inactive"] = "active"


class LoginInput(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=256)


class SalaryApprovalInput(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    employee_id: int = Field(gt=0)
    period: str = Field(pattern=r"^[0-9]{4}-(0[1-9]|1[0-2])$")
    fingerprint: str = Field(pattern=r"^[a-f0-9]{64}$")
    approval_note: str = Field(default="", max_length=500)


class EmailResolutionInput(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    result: Literal["sent", "not_sent"]
    note: str = Field(min_length=10, max_length=500)


class PasswordChangeInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    current_password: str = Field(min_length=1, max_length=256)
    new_password: str = Field(min_length=12, max_length=256)


FieldName = Literal["id", "name", "email", "salary", "effective_lines", "leaves",
                    "department", "job_title", "joining_date", "status"]


class EmployeeFilter(BaseModel):
    model_config = ConfigDict(extra="forbid")
    field: FieldName
    operator: Literal["eq", "contains", "gt", "gte", "lt", "lte"]
    value: str = Field(max_length=254)


class SearchPlan(BaseModel):
    """An allowlisted read-only operation, never SQL or executable model output."""
    model_config = ConfigDict(extra="forbid")
    action: Literal["search", "aggregate", "clarify"] = "search"
    filters: list[EmployeeFilter] = Field(default_factory=list, max_length=12)
    aggregate: Literal["count", "sum", "average", "min", "max"] = "count"
    metric: Literal["salary", "leaves", "effective_lines"] = "salary"
    sort_by: FieldName = "name"
    sort_order: Literal["asc", "desc"] = "asc"
    limit: int = Field(default=20, ge=1, le=100)
    clarification: str = Field(default="", max_length=400)


class ChatInput(BaseModel):
    message: str = Field(min_length=1, max_length=1500)
    previous_plan: SearchPlan | None = None
    previous_questions: list[str] = Field(default_factory=list, max_length=6)

    @field_validator("message")
    @classmethod
    def not_blank(cls, value):
        if not value.strip():
            raise ValueError("Enter a question.")
        return value.strip()

    @field_validator("previous_questions")
    @classmethod
    def bounded_questions(cls, values):
        if any(len(value) > 1500 for value in values):
            raise ValueError("A previous question is too long.")
        return values
