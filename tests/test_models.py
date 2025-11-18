"""Tests for Pydantic models."""

from datetime import datetime

import pytest

from prism.models import (
    Block,
    ItemStatus,
    Milestone,
    NavigationState,
    Orphan,
    Phase,
    PrismProject,
    SubTask,
    Task,
)


def test_item_status_enum():
    """Test ItemStatus enum values."""
    assert ItemStatus.PENDING == "pending"
    assert ItemStatus.IN_PROGRESS == "in-progress"
    assert ItemStatus.COMPLETED == "completed"
    assert ItemStatus.BLOCKED == "blocked"


def test_subtask_creation():
    """Test SubTask model creation."""
    subtask = SubTask(name="Test Subtask", slug="test-subtask")
    assert subtask.name == "Test Subtask"
    assert subtask.slug == "test-subtask"
    assert subtask.status == ItemStatus.PENDING
    assert subtask.description is None
    assert subtask.blocked_reason is None
    assert isinstance(subtask.created_at, datetime)
    assert isinstance(subtask.updated_at, datetime)


def test_subtask_with_description():
    """Test SubTask with optional description."""
    subtask = SubTask(
        name="Test Subtask", slug="test-subtask", description="A test description"
    )
    assert subtask.description == "A test description"


def test_task_creation():
    """Test Task model creation."""
    task = Task(name="Test Task", slug="test-task")
    assert task.name == "Test Task"
    assert task.slug == "test-task"
    assert task.status == ItemStatus.PENDING
    assert task.subtasks == []


def test_task_with_subtasks():
    """Test Task with nested subtasks."""
    subtask1 = SubTask(name="Subtask 1", slug="subtask-1")
    subtask2 = SubTask(name="Subtask 2", slug="subtask-2")
    task = Task(name="Test Task", slug="test-task", subtasks=[subtask1, subtask2])
    assert len(task.subtasks) == 2
    assert task.subtasks[0].name == "Subtask 1"
    assert task.subtasks[1].name == "Subtask 2"


def test_block_creation():
    """Test Block model creation."""
    block = Block(name="Test Block", slug="test-block")
    assert block.name == "Test Block"
    assert block.slug == "test-block"
    assert block.status == ItemStatus.PENDING
    assert block.tasks == []


def test_block_with_tasks():
    """Test Block with nested tasks."""
    task1 = Task(name="Task 1", slug="task-1")
    task2 = Task(name="Task 2", slug="task-2")
    block = Block(name="Test Block", slug="test-block", tasks=[task1, task2])
    assert len(block.tasks) == 2


def test_milestone_creation():
    """Test Milestone model creation."""
    milestone = Milestone(name="Test Milestone", slug="test-milestone")
    assert milestone.name == "Test Milestone"
    assert milestone.slug == "test-milestone"
    assert milestone.status == ItemStatus.PENDING
    assert milestone.blocks == []


def test_milestone_with_blocks():
    """Test Milestone with nested blocks."""
    block1 = Block(name="Block 1", slug="block-1")
    block2 = Block(name="Block 2", slug="block-2")
    milestone = Milestone(
        name="Test Milestone", slug="test-milestone", blocks=[block1, block2]
    )
    assert len(milestone.blocks) == 2


def test_phase_creation():
    """Test Phase model creation."""
    phase = Phase(name="Test Phase", slug="test-phase")
    assert phase.name == "Test Phase"
    assert phase.slug == "test-phase"
    assert phase.status == ItemStatus.PENDING
    assert phase.milestones == []


def test_phase_with_milestones():
    """Test Phase with nested milestones."""
    milestone1 = Milestone(name="Milestone 1", slug="milestone-1")
    milestone2 = Milestone(name="Milestone 2", slug="milestone-2")
    phase = Phase(
        name="Test Phase", slug="test-phase", milestones=[milestone1, milestone2]
    )
    assert len(phase.milestones) == 2


def test_orphan_creation():
    """Test Orphan model creation."""
    orphan = Orphan(name="Test Orphan", slug="test-orphan")
    assert orphan.name == "Test Orphan"
    assert orphan.slug == "test-orphan"
    assert orphan.description is None
    assert isinstance(orphan.created_at, datetime)


def test_orphan_with_description():
    """Test Orphan with description."""
    orphan = Orphan(
        name="Test Orphan", slug="test-orphan", description="An orphaned task"
    )
    assert orphan.description == "An orphaned task"


def test_navigation_state_creation():
    """Test NavigationState model creation."""
    nav = NavigationState(current_path="phase1/milestone1")
    assert nav.current_path == "phase1/milestone1"
    assert nav.history == []


def test_navigation_state_with_history():
    """Test NavigationState with history."""
    nav = NavigationState(
        current_path="phase1/milestone1/block1",
        history=["~", "phase1", "phase1/milestone1"],
    )
    assert len(nav.history) == 3
    assert nav.history[-1] == "phase1/milestone1"


def test_prism_project_creation():
    """Test PrismProject model creation."""
    project = PrismProject(name="Test Project")
    assert project.name == "Test Project"
    assert project.phases == []
    assert project.orphans == []
    assert isinstance(project.navigation, NavigationState)
    assert project.navigation.current_path is None
    assert isinstance(project.created_at, datetime)
    assert isinstance(project.updated_at, datetime)


def test_prism_project_with_phases():
    """Test PrismProject with phases."""
    phase1 = Phase(name="Phase 1", slug="phase-1")
    phase2 = Phase(name="Phase 2", slug="phase-2")
    project = PrismProject(name="Test Project", phases=[phase1, phase2])
    assert len(project.phases) == 2
    assert project.phases[0].name == "Phase 1"


def test_prism_project_with_orphans():
    """Test PrismProject with orphans."""
    orphan1 = Orphan(name="Orphan 1", slug="orphan-1")
    orphan2 = Orphan(name="Orphan 2", slug="orphan-2")
    project = PrismProject(name="Test Project", orphans=[orphan1, orphan2])
    assert len(project.orphans) == 2


def test_full_hierarchy():
    """Test complete project hierarchy."""
    subtask = SubTask(name="Subtask", slug="subtask")
    task = Task(name="Task", slug="task", subtasks=[subtask])
    block = Block(name="Block", slug="block", tasks=[task])
    milestone = Milestone(name="Milestone", slug="milestone", blocks=[block])
    phase = Phase(name="Phase", slug="phase", milestones=[milestone])
    project = PrismProject(name="Test Project", phases=[phase])

    assert len(project.phases) == 1
    assert len(project.phases[0].milestones) == 1
    assert len(project.phases[0].milestones[0].blocks) == 1
    assert len(project.phases[0].milestones[0].blocks[0].tasks) == 1
    assert len(project.phases[0].milestones[0].blocks[0].tasks[0].subtasks) == 1


def test_status_transitions():
    """Test that status can be updated."""
    task = Task(name="Test", slug="test")
    assert task.status == ItemStatus.PENDING

    task.status = ItemStatus.IN_PROGRESS
    assert task.status == ItemStatus.IN_PROGRESS

    task.status = ItemStatus.COMPLETED
    assert task.status == ItemStatus.COMPLETED


def test_blocked_status():
    """Test blocked status with reason."""
    task = Task(name="Test", slug="test")
    task.status = ItemStatus.BLOCKED
    task.blocked_reason = "Waiting for API"

    assert task.status == ItemStatus.BLOCKED
    assert task.blocked_reason == "Waiting for API"
