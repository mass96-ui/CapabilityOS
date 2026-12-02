from __future__ import annotations

from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, field_validator

MissionLine = Annotated[str, Field(min_length=1, max_length=500)]


def _validate_deadline_timezone(value: datetime | None) -> datetime | None:
    if value is not None and value.utcoffset() is None:
        raise ValueError("Deadline must include a timezone.")
    return value


def _normalize_mission_lines(value: object) -> object:
    if value is None:
        return None
    if not isinstance(value, list):
        return value
    return [item.strip() if isinstance(item, str) else item for item in value]


class ProjectCreate(BaseModel):
    name: str = Field(
        min_length=2,
        max_length=200,
    )

    description: str | None = None

    deadline: datetime | None = None

    deliverables: list[MissionLine] = Field(
        default_factory=list,
        max_length=20,
    )

    evaluation_criteria: list[MissionLine] = Field(
        default_factory=list,
        max_length=20,
    )

    project_type: str = Field(
        default="real_world",
        max_length=50,
    )

    status: str = Field(
        default="draft",
        max_length=30,
    )

    owner_id: str

    organization_id: str | None = None

    @field_validator("deadline")
    @classmethod
    def deadline_must_be_timezone_aware(
        cls,
        value: datetime | None,
    ) -> datetime | None:
        return _validate_deadline_timezone(value)

    @field_validator("deliverables", "evaluation_criteria", mode="before")
    @classmethod
    def normalize_mission_lines(cls, value: object) -> object:
        return _normalize_mission_lines(value)


class ProjectUpdate(BaseModel):
    name: str | None = Field(
        default=None,
        min_length=2,
        max_length=200,
    )

    description: str | None = None

    deadline: datetime | None = None

    deliverables: list[MissionLine] | None = Field(
        default=None,
        max_length=20,
    )

    evaluation_criteria: list[MissionLine] | None = Field(
        default=None,
        max_length=20,
    )

    status: str | None = Field(
        default=None,
        max_length=30,
    )

    project_type: str | None = Field(
        default=None,
        max_length=50,
    )

    @field_validator("deadline")
    @classmethod
    def deadline_must_be_timezone_aware(
        cls,
        value: datetime | None,
    ) -> datetime | None:
        return _validate_deadline_timezone(value)

    @field_validator("deliverables", "evaluation_criteria", mode="before")
    @classmethod
    def normalize_mission_lines(cls, value: object) -> object:
        return _normalize_mission_lines(value)


class ProjectResponse(BaseModel):
    model_config = ConfigDict(
        from_attributes=True,
    )

    id: str
    name: str
    description: str | None

    deadline: datetime | None
    deliverables: list[str]
    evaluation_criteria: list[str]

    status: str
    project_type: str

    owner_id: str
    organization_id: str | None

    created_at: datetime
    updated_at: datetime