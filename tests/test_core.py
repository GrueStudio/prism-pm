"""Tests for core business logic."""

import pytest

from prism.core import PrismCore
from prism.models import ItemStatus, PrismProject


@pytest.fixture
def core():
    """Create a PrismCore instance with empty project."""
    project = PrismProject(name="Test Project")
    return PrismCore(project)


def test_add_phase(core):
    """Test adding a phase."""
    phase = core.add_phase("Phase 1")

    assert phase is not None
    assert phase.name == "Phase 1"
    assert phase.slug == "phase-1"
    assert len(core.project.phases) == 1


def test_add_duplicate_phase_slug(core):
    """Test that duplicate phase slug raises error."""
    core.add_phase("Phase 1")

    with pytest.raises(ValueError, match="already exists"):
        core.add_phase("Phase 1")


def test_add_milestone(core):
    """Test adding a milestone to a phase."""
    core.add_phase("Phase 1")
    milestone = core.add_milestone("phase-1", "Milestone 1")

    assert milestone is not None
    assert milestone.name == "Milestone 1"
    assert len(core.project.phases[0].milestones) == 1


def test_add_milestone_invalid_phase(core):
    """Test adding milestone to nonexistent phase."""
    with pytest.raises(ValueError, match="not found"):
        core.add_milestone("nonexistent", "Milestone 1")


def test_add_block(core):
    """Test adding a block to a milestone."""
    core.add_phase("Phase 1")
    core.add_milestone("phase-1", "Milestone 1")
    block = core.add_block("phase-1/milestone-1", "Block 1")

    assert block is not None
    assert block.name == "Block 1"
    assert len(core.project.phases[0].milestones[0].blocks) == 1


def test_add_task(core):
    """Test adding a task to a block."""
    core.add_phase("Phase 1")
    core.add_milestone("phase-1", "Milestone 1")
    core.add_block("phase-1/milestone-1", "Block 1")
    task = core.add_task("phase-1/milestone-1/block-1", "Task 1")

    assert task is not None
    assert task.name == "Task 1"
    assert len(core.project.phases[0].milestones[0].blocks[0].tasks) == 1


def test_add_subtask(core):
    """Test adding a subtask to a task."""
    core.add_phase("Phase 1")
    core.add_milestone("phase-1", "Milestone 1")
    core.add_block("phase-1/milestone-1", "Block 1")
    core.add_task("phase-1/milestone-1/block-1", "Task 1")
    subtask = core.add_subtask("phase-1/milestone-1/block-1/task-1", "Subtask 1")

    assert subtask is not None
    assert subtask.name == "Subtask 1"
    assert len(core.project.phases[0].milestones[0].blocks[0].tasks[0].subtasks) == 1


def test_get_item_phase(core):
    """Test getting a phase by path."""
    core.add_phase("Phase 1")
    item = core.get_item("phase-1")

    assert item is not None
    assert item.name == "Phase 1"


def test_get_item_nonexistent(core):
    """Test getting nonexistent item raises error."""
    with pytest.raises(ValueError, match="not found"):
        core.get_item("nonexistent")


def test_update_item_name(core):
    """Test updating item name."""
    core.add_phase("Phase 1")
    item = core.update_item("phase-1", name="Updated Phase")

    assert item is not None
    assert item.name == "Updated Phase"


def test_update_item_description(core):
    """Test updating item description."""
    core.add_phase("Phase 1")
    item = core.update_item("phase-1", description="New description")

    assert item is not None
    assert item.description == "New description"


def test_delete_phase(core):
    """Test deleting a phase."""
    core.add_phase("Phase 1")
    core.delete_item("phase-1")

    assert len(core.project.phases) == 0


def test_delete_with_children(core):
    """Test deleting item with children without recursive flag fails."""
    core.add_phase("Phase 1")
    core.add_milestone("phase-1", "Milestone 1")

    with pytest.raises(ValueError, match="has children"):
        core.delete_item("phase-1")


def test_delete_recursive(core):
    """Test deleting item with children recursively."""
    core.add_phase("Phase 1")
    core.add_milestone("phase-1", "Milestone 1")

    core.delete_item_recursive("phase-1")
    assert len(core.project.phases) == 0


def test_start_item(core):
    """Test starting an item."""
    core.add_phase("Phase 1")
    item = core.start_item("phase-1")

    assert item is not None
    assert item.status == ItemStatus.IN_PROGRESS


def test_complete_item(core):
    """Test completing an item."""
    core.add_phase("Phase 1")
    item = core.complete_item("phase-1")

    assert item is not None
    assert item.status == ItemStatus.COMPLETED


def test_complete_with_incomplete_children(core):
    """Test that completing item with incomplete children fails."""
    core.add_phase("Phase 1")
    core.add_milestone("phase-1", "Milestone 1")

    with pytest.raises(ValueError, match="incomplete children"):
        core.complete_item("phase-1")


def test_block_item(core):
    """Test blocking an item."""
    core.add_phase("Phase 1")
    core.add_milestone("phase-1", "Milestone 1")
    core.add_block("phase-1/milestone-1", "Block 1")
    core.add_task("phase-1/milestone-1/block-1", "Task 1")

    item = core.block_item("phase-1/milestone-1/block-1/task-1", "Waiting for API")

    assert item is not None
    assert item.status == ItemStatus.BLOCKED
    assert item.blocked_reason == "Waiting for API"


def test_unblock_item(core):
    """Test unblocking an item."""
    core.add_phase("Phase 1")
    core.add_milestone("phase-1", "Milestone 1")
    core.add_block("phase-1/milestone-1", "Block 1")
    core.add_task("phase-1/milestone-1/block-1", "Task 1")

    core.block_item("phase-1/milestone-1/block-1/task-1", "Blocked")
    item = core.unblock_item("phase-1/milestone-1/block-1/task-1")

    assert item is not None
    assert item.status == ItemStatus.PENDING
    assert item.blocked_reason is None


def test_create_orphan(core):
    """Test creating an orphan."""
    orphan = core.add_orphan("Orphan Task")

    assert orphan is not None
    assert orphan.name == "Orphan Task"
    assert len(core.project.orphans) == 1


def test_list_orphans(core):
    """Test listing orphans."""
    core.add_orphan("Orphan 1")
    core.add_orphan("Orphan 2")

    orphans = core.list_orphans()
    assert len(orphans) == 2


def test_foster_orphan(core):
    """Test fostering an orphan into the tree."""
    core.add_phase("Phase 1")
    core.add_milestone("phase-1", "Milestone 1")
    core.add_block("phase-1/milestone-1", "Block 1")
    core.add_orphan("Orphan Task")

    task = core.foster_orphan("orphan-task", "phase-1/milestone-1/block-1")

    assert task is not None
    assert len(core.project.orphans) == 0
    assert len(core.project.phases[0].milestones[0].blocks[0].tasks) == 1


def test_orphan_task(core):
    """Test orphaning an existing task."""
    core.add_phase("Phase 1")
    core.add_milestone("phase-1", "Milestone 1")
    core.add_block("phase-1/milestone-1", "Block 1")
    core.add_task("phase-1/milestone-1/block-1", "Task 1")

    task = core.orphan_task("phase-1/milestone-1/block-1/task-1")

    assert task is not None
    assert len(core.project.orphans) == 1
    assert len(core.project.phases[0].milestones[0].blocks[0].tasks) == 0


def test_get_status_summary(core):
    """Test getting status summary."""
    core.add_phase("Phase 1")
    core.add_phase("Phase 2")
    core.start_item("phase-1")
    core.complete_item("phase-2")

    summary = core.get_status_summary()

    assert summary["total"] == 2
    assert summary["pending"] == 0
    assert summary["in_progress"] == 1
    assert summary["completed"] == 1
    assert summary["blocked"] == 0


def test_search_items_by_name(core):
    """Test searching items by name."""
    core.add_phase("Phase One")
    core.add_phase("Phase Two")
    core.add_milestone("phase-one", "Milestone")

    results = core.search("Phase")
    assert len(results) == 2


def test_search_items_by_status(core):
    """Test searching items by status."""
    core.add_phase("Phase 1")
    core.add_phase("Phase 2")
    core.start_item("phase-1")

    results = core.search("", status=ItemStatus.IN_PROGRESS)
    assert len(results) == 1
    assert results[0][1].name == "Phase 1"
