from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class ItemStatus(str, Enum):
    """Status enum for all hierarchical items."""

    PENDING = "pending"
    IN_PROGRESS = "in-progress"
    COMPLETED = "completed"
    BLOCKED = "blocked"


class Priority(str, Enum):
    """Priority enum for all hierarchical items."""

    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    URGENT = "urgent"


class SubTask(BaseModel):
    """Smallest unit of work within a Task."""

    slug: str
    name: str
    description: Optional[str] = None
    status: ItemStatus = ItemStatus.PENDING
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)
    completed_at: Optional[datetime] = None
    blocked_reason: Optional[str] = None


class Task(BaseModel):
    """Actionable work item within a Block."""

    slug: str
    name: str
    description: Optional[str] = None
    status: ItemStatus = ItemStatus.PENDING
    subtasks: List[SubTask] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)
    completed_at: Optional[datetime] = None
    blocked_reason: Optional[str] = None


class Block(BaseModel):
    """Collection of related Tasks within a Milestone."""

    slug: str
    name: str
    description: Optional[str] = None
    status: ItemStatus = ItemStatus.PENDING
    tasks: List[Task] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)
    completed_at: Optional[datetime] = None


class Milestone(BaseModel):
    """Significant checkpoint within a Phase."""

    slug: str
    name: str
    description: Optional[str] = None
    status: ItemStatus = ItemStatus.PENDING
    blocks: List[Block] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)
    completed_at: Optional[datetime] = None


class Phase(BaseModel):
    """Top-level project phase."""

    slug: str
    name: str
    description: Optional[str] = None
    status: ItemStatus = ItemStatus.PENDING
    milestones: List[Milestone] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)
    completed_at: Optional[datetime] = None


class Orphan(BaseModel):
    """Unparented task idea in the orphanage."""

    slug: str
    name: str
    description: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)


class NavigationState(BaseModel):
    """Current navigation state and history."""

    current_path: Optional[str] = None
    history: List[str] = Field(default_factory=list)
    max_history: int = 50


class PrismProject(BaseModel):
    """Root project container with all phases and orphans."""

    name: str
    description: Optional[str] = None
    phases: List[Phase] = Field(default_factory=list)
    orphans: List[Orphan] = Field(default_factory=list)
    navigation: NavigationState = Field(default_factory=NavigationState)
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)
    metadata: Dict[str, Any] = Field(default_factory=dict)
