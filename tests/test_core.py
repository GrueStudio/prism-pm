"""Tests for core business logic with new hybrid hierarchy."""

import pytest
import time # Added import
from datetime import datetime

from prism.core import PrismCore
from prism.models import ItemStatus, PrismProject, Phase, Milestone, Objective, Deliverable, Action


@pytest.fixture
def core():
    """Create a PrismCore instance with empty project."""
    project = PrismProject(name="Test Project")
    return PrismCore(project)


# ============================================================================
# STRATEGIC ITEM MANAGEMENT TESTS
# ============================================================================


def test_add_strategic_phase(core):
    """Test adding a strategic phase."""
    phase = core.add_strategic_phase("Planning Phase")

    assert phase is not None
    assert phase.name == "Planning Phase"
    assert phase.slug == "planning-phase"
    assert len(core.project.strategic_phases) == 1
    assert core.project.updated_at is not None


def test_add_duplicate_strategic_phase_slug(core):
    """Test that duplicate strategic phase slug raises error."""
    core.add_strategic_phase("Planning Phase")

    with pytest.raises(ValueError, match="already exists"):
        core.add_strategic_phase("Planning Phase")


def test_get_strategic_phase(core):
    """Test getting a strategic phase by slug."""
    core.add_strategic_phase("Planning Phase")
    phase = core.get_strategic_phase("planning-phase")
    assert phase.name == "Planning Phase"


def test_get_strategic_phase_not_found(core):
    """Test getting a nonexistent strategic phase raises error."""
    with pytest.raises(ValueError, match="not found"):
        core.get_strategic_phase("nonexistent-phase")


def test_update_strategic_phase(core):
    """Test updating a strategic phase."""
    initial_phase = core.add_strategic_phase("Planning Phase")
    initial_updated_at_value = initial_phase.updated_at # Store initial timestamp

    updated_phase = core.update_strategic_phase(
        "planning-phase", name="Updated Planning", description="New Desc"
    )

    assert updated_phase.name == "Updated Planning"
    assert updated_phase.slug == "updated-planning"
    assert updated_phase.description == "New Desc"
    assert updated_phase.updated_at != initial_updated_at_value # Compare with stored value
    assert core.project.updated_at >= updated_phase.updated_at # Ensure project's timestamp is updated and at least as recent


def test_delete_strategic_phase(core):
    """Test deleting a strategic phase."""
    core.add_strategic_phase("Planning Phase")
    core.delete_strategic_phase("planning-phase")
    assert len(core.project.strategic_phases) == 0


def test_add_strategic_milestone(core):
    """Test adding a strategic milestone."""
    core.add_strategic_phase("Planning Phase")
    milestone = core.add_strategic_milestone("Design Complete", linked_strategic_phase_slug="planning-phase")

    assert milestone is not None
    assert milestone.name == "Design Complete"
    assert milestone.slug == "design-complete"
    assert milestone.linked_strategic_phase_slug == "planning-phase"
    assert len(core.project.strategic_milestones) == 1


def test_add_strategic_milestone_auto_link_to_current_phase(core):
    """Test adding a strategic milestone links to current phase if not specified."""
    core.add_strategic_phase("Phase A")
    core.project.current_strategic_phase_slug = "phase-a"
    milestone = core.add_strategic_milestone("M1")

    assert milestone.linked_strategic_phase_slug == "phase-a"


def test_add_strategic_milestone_invalid_phase_link(core):
    """Test adding a strategic milestone with invalid phase link raises error."""
    with pytest.raises(ValueError, match="not found"):
        core.add_strategic_milestone("Design Complete", linked_strategic_phase_slug="nonexistent-phase")


# ============================================================================
# EXECUTION HIERARCHY CREATE TESTS
# ============================================================================


def test_add_objective(core):
    """Test adding an objective."""
    objective = core.add_objective("Implement Feature X")

    assert objective is not None
    assert objective.name == "Implement Feature X"
    assert objective.slug == "implement-feature-x"
    assert len(core.project.objectives) == 1
    assert objective.linked_strategic_milestone_slug is None


def test_add_objective_linked_to_milestone(core):
    """Test adding an objective linked to a strategic milestone."""
    core.add_strategic_milestone("Feature X Complete")
    objective = core.add_objective("Implement Feature X", linked_strategic_milestone_slug="feature-x-complete")

    assert objective.linked_strategic_milestone_slug == "feature-x-complete"


def test_add_objective_auto_link_to_current_milestone(core):
    """Test adding an objective links to current milestone if not specified."""
    core.add_strategic_milestone("Feature M1")
    core.project.current_strategic_milestone_slug = "feature-m1"
    objective = core.add_objective("Obj A")

    assert objective.linked_strategic_milestone_slug == "feature-m1"


def test_add_deliverable(core):
    """Test adding a deliverable to an objective."""
    objective = core.add_objective("Implement Feature X")
    deliverable = core.add_deliverable("implement-feature-x", "Database Schema")

    assert deliverable is not None
    assert deliverable.name == "Database Schema"
    assert deliverable.slug == "database-schema"
    assert len(objective.deliverables) == 1


def test_add_action(core):
    """Test adding an action to a deliverable."""
    objective = core.add_objective("Implement Feature X")
    deliverable = core.add_deliverable("implement-feature-x", "Database Schema")
    action = core.add_action("implement-feature-x/database-schema", "Design table structure")

    assert action is not None
    assert action.name == "Design table structure"
    assert action.slug == "design-table-structure"
    assert len(deliverable.actions) == 1


# ============================================================================
# READ OPERATIONS TESTS
# ============================================================================


def test_get_item_objective(core):
    """Test getting an objective by path."""
    core.add_objective("Implement Feature X")
    item = core.get_item("implement-feature-x")
    assert item.name == "Implement Feature X"
    assert isinstance(item, Objective)


def test_get_item_deliverable(core):
    """Test getting a deliverable by path."""
    core.add_objective("Implement Feature X")
    core.add_deliverable("implement-feature-x", "Database Schema")
    item = core.get_item("implement-feature-x/database-schema")
    assert item.name == "Database Schema"
    assert isinstance(item, Deliverable)


def test_get_item_action(core):
    """Test getting an action by path."""
    core.add_objective("Implement Feature X")
    core.add_deliverable("implement-feature-x", "Database Schema")
    core.add_action("implement-feature-x/database-schema", "Design table structure")
    item = core.get_item("implement-feature-x/database-schema/design-table-structure")
    assert item.name == "Design table structure"
    assert isinstance(item, Action)


def test_get_item_nonexistent(core):
    """Test getting nonexistent item raises error."""
    with pytest.raises(ValueError, match="not found"):
        core.get_item("nonexistent-objective")


# ============================================================================
# UPDATE OPERATIONS TESTS
# ============================================================================


def test_update_item_objective(core):
    """Test updating an objective."""
    core.add_objective("Old Name")
    updated_obj = core.update_item("old-name", name="New Name", description="New Desc")
    assert updated_obj.name == "New Name"
    assert updated_obj.slug == "new-name"
    assert updated_obj.description == "New Desc"


def test_update_item_deliverable(core):
    """Test updating a deliverable."""
    core.add_objective("Obj")
    core.add_deliverable("obj", "Old Deliverable")
    updated_del = core.update_item("obj/old-deliverable", name="New Del", description="New Desc")
    assert updated_del.name == "New Del"
    assert updated_del.slug == "new-del"


# ============================================================================
# DELETE OPERATIONS TESTS
# ============================================================================


def test_delete_objective(core):
    """Test deleting an objective."""
    core.add_objective("Obj 1")
    core.delete_item("obj-1")
    assert len(core.project.objectives) == 0


def test_delete_objective_with_children_fails(core):
    """Test deleting objective with children without recursive flag fails."""
    core.add_objective("Obj 1")
    core.add_deliverable("obj-1", "Del 1")
    with pytest.raises(ValueError, match="has children"):
        core.delete_item("obj-1")


def test_delete_objective_recursive(core):
    """Test deleting objective with children recursively."""
    core.add_objective("Obj 1")
    core.add_deliverable("obj-1", "Del 1")
    core.delete_item_recursive("obj-1")
    assert len(core.project.objectives) == 0


# ============================================================================
# STATUS MANAGEMENT TESTS
# ============================================================================


def test_start_item_objective(core):
    """Test starting an objective."""
    obj = core.add_objective("Obj 1")
    started_obj = core.start_item("obj-1")
    assert started_obj.status == ItemStatus.IN_PROGRESS


def test_complete_item_deliverable(core):
    """Test completing a deliverable."""
    core.add_objective("Obj 1")
    deliv = core.add_deliverable("obj-1", "Del 1")
    completed_deliv = core.complete_item("obj-1/del-1")
    assert completed_deliv.status == ItemStatus.COMPLETED


def test_complete_item_with_incomplete_children_fails(core):
    """Test completing deliverable with incomplete children fails."""
    core.add_objective("Obj 1")
    core.add_deliverable("obj-1", "Del 1")
    core.add_action("obj-1/del-1", "Act 1")
    with pytest.raises(ValueError, match="incomplete children"):
        core.complete_item("obj-1/del-1")


def test_block_item_deliverable(core):
    """Test blocking a deliverable."""
    core.add_objective("Obj 1")
    deliv = core.add_deliverable("obj-1", "Del 1")
    blocked_deliv = core.block_item("obj-1/del-1", "Waiting on API")
    assert blocked_deliv.status == ItemStatus.BLOCKED
    assert blocked_deliv.blocked_reason == "Waiting on API"


def test_unblock_item_action(core):
    """Test unblocking an action."""
    core.add_objective("Obj 1")
    core.add_deliverable("obj-1", "Del 1")
    action = core.add_action("obj-1/del-1", "Act 1")
    core.block_item("obj-1/del-1/act-1", "Needs design review")
    unblocked_action = core.unblock_item("obj-1/del-1/act-1")
    assert unblocked_action.status == ItemStatus.PENDING
    assert unblocked_action.blocked_reason is None


# ============================================================================
# PROJECT LEVEL FIELD TESTS
# ============================================================================


def test_project_initial_status(core):
    """Test initial project status."""
    assert core.project.project_status == ItemStatus.PENDING
    assert core.project.current_strategic_phase_slug is None
    assert core.project.current_strategic_milestone_slug is None


def test_set_current_strategic_phase_and_milestone(core):
    """Test setting current strategic phase and milestone."""
    core.add_strategic_phase("Alpha")
    core.add_strategic_milestone("M1", linked_strategic_phase_slug="alpha")

    core.project.current_strategic_phase_slug = "alpha"
    core.project.current_strategic_milestone_slug = "m1"

    assert core.project.current_strategic_phase_slug == "alpha"
    assert core.project.updated_at is not None


def test_newly_added_strategic_items_are_pending_and_previous_are_completed(core):
    """
    Test that newly added strategic phases/milestones are PENDING,
    and the previously current ones are marked COMPLETED.
    """
    # Add first phase - it should be PENDING
    phase_alpha = core.add_strategic_phase("Alpha Phase")
    assert phase_alpha.status == ItemStatus.PENDING
    assert core.project.current_strategic_phase_slug == phase_alpha.slug

    # Add second phase - it should be PENDING, and Alpha should become COMPLETED
    phase_beta = core.add_strategic_phase("Beta Phase")
    assert phase_beta.status == ItemStatus.PENDING
    assert core.project.current_strategic_phase_slug == phase_beta.slug

    # Retrieve Alpha phase and check its status
    retrieved_alpha = core.get_strategic_phase(phase_alpha.slug)
    assert retrieved_alpha.status == ItemStatus.COMPLETED

    # Add first milestone - it should be PENDING
    milestone_m1 = core.add_strategic_milestone("Milestone M1", linked_strategic_phase_slug=phase_beta.slug)
    assert milestone_m1.status == ItemStatus.PENDING
    assert core.project.current_strategic_milestone_slug == milestone_m1.slug

    # Add second milestone - it should be PENDING, and M1 should become COMPLETED
    milestone_m2 = core.add_strategic_milestone("Milestone M2", linked_strategic_phase_slug=phase_beta.slug)
    assert milestone_m2.status == ItemStatus.PENDING
    assert core.project.current_strategic_milestone_slug == milestone_m2.slug

    # Retrieve M1 and check its status
    retrieved_m1 = core.get_strategic_milestone(milestone_m1.slug)
    assert retrieved_m1.status == ItemStatus.COMPLETED


# ============================================================================
# SEARCH TESTS
# ============================================================================


def test_search_items_by_name(core):
    """Test searching items by name."""
    core.add_objective("Feature A")
    core.add_objective("Feature B")
    core.add_deliverable("feature-a", "Sub-task A")

    results = core.search("feature")
    assert len(results) == 2
    assert results[0][1].name == "Feature A"
    assert results[1][1].name == "Feature B"


def test_search_items_by_status(core):
    """Test searching items by status."""
    core.add_objective("Obj 1")
    core.add_objective("Obj 2")
    core.start_item("obj-1")

    results = core.search("", status=ItemStatus.IN_PROGRESS)
    assert len(results) == 1
    assert results[0][1].name == "Obj 1"


def test_search_strategic_items(core):
    """Test searching for strategic items (not directly via search() method)."""
    core.add_strategic_phase("Discovery")
    core.add_strategic_milestone("Design Lock")

    assert core.get_strategic_phase("discovery").name == "Discovery"
    assert core.get_strategic_milestone("design-lock").name == "Design Lock"

