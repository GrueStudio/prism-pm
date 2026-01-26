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


class Action(BaseModel):
    """Smallest unit of work within a Deliverable."""

    slug: str
    name: str
    description: Optional[str] = None
    status: ItemStatus = ItemStatus.PENDING
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)
    completed_at: Optional[datetime] = None
    blocked_reason: Optional[str] = None


class Deliverable(BaseModel):
    """Actionable work item within an Objective."""

    slug: str
    name: str
    description: Optional[str] = None
    status: ItemStatus = ItemStatus.PENDING
    actions: List[Action] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)
    completed_at: Optional[datetime] = None
    blocked_reason: Optional[str] = None


class Objective(BaseModel):
    """Collection of related Tasks within a Milestone."""

    slug: str
    name: str
    description: Optional[str] = None
    status: ItemStatus = ItemStatus.PENDING
    deliverables: List["Deliverable"] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)
    completed_at: Optional[datetime] = None
    linked_strategic_milestone_slug: Optional[str] = None


class Milestone(BaseModel):
    """Significant checkpoint within a Phase."""

    slug: str
    name: str
    description: Optional[str] = None
    status: ItemStatus = ItemStatus.PENDING
    # This now refers to strategic milestones, so it doesn't contain execution items.
    linked_strategic_phase_slug: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)
    completed_at: Optional[datetime] = None
    completed_objectives_slugs: List[str] = Field(default_factory=list)



class Phase(BaseModel):
    """Top-level project phase."""

    slug: str
    name: str
    description: Optional[str] = None
    status: ItemStatus = ItemStatus.PENDING
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)
    completed_at: Optional[datetime] = None
    completed_objectives_slugs: List[str] = Field(default_factory=list)
    completed_milestones_slugs: List[str] = Field(default_factory=list)


class Orphan(Deliverable): # Orphan now inherits from Deliverable
    """Unparented deliverable idea in the orphanage."""
    # Orphans are essentially deliverables without an assigned objective
    # and are always pending until fostered.
    # It inherits all fields from Deliverable, including 'actions', 'status', 'blocked_reason'.

class NavigationState(BaseModel):
    """Current navigation state and history."""

    current_path: Optional[str] = None
    history: List[str] = Field(default_factory=list)
    max_history: int = 50


class PrismProject(BaseModel):
    """Root project container with all phases and orphans."""

    name: str
    description: Optional[str] = None
    strategic_phases: List[Phase] = Field(default_factory=list)
    archived_strategic_phases: List[Phase] = Field(default_factory=list)
    strategic_milestones: List[Milestone] = Field(default_factory=list)
    archived_strategic_milestones: List[Milestone] = Field(default_factory=list)
    objectives: List[Objective] = Field(default_factory=list)
    project_status: ItemStatus = ItemStatus.PENDING
    current_strategic_phase_slug: Optional[str] = None
    current_strategic_milestone_slug: Optional[str] = None
    orphans: List[Deliverable] = Field(default_factory=list) # Re-enabled and typed as List[Deliverable]
    navigation: NavigationState = Field(default_factory=NavigationState)
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)
    metadata: Dict[str, Any] = Field(default_factory=dict)

Deliverable.model_rebuild() # Rebuild needed for forward reference 'Action'
Objective.model_rebuild() # Rebuild needed for forward reference 'Deliverable'
