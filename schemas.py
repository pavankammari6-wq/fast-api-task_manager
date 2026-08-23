from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict, Field


class TaskBase(BaseModel):
    title: str = Field(..., min_length=1, max_length=255, description="Title of the task")
    description: Optional[str] = Field(default=None, max_length=1000, description="Detailed description of the task")
    completed: bool = Field(default=False, description="Completion status of the task")


class TaskCreate(TaskBase):
    pass


class TaskUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=1, max_length=255, description="Title of the task")
    description: Optional[str] = Field(default=None, max_length=1000, description="Detailed description of the task")
    completed: Optional[bool] = Field(default=None, description="Completion status of the task")


class TaskResponse(TaskBase):
    id: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)

