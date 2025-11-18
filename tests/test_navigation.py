"""Tests for navigation system."""

import pytest

from prism.models import (
    Block,
    Milestone,
    NavigationState,
    Phase,
    PrismProject,
    SubTask,
    Task,
)
from prism.navigation import Navigator, ResolvedPath


@pytest.fixture
def sample_project():
    """Create a sample project for testing."""
    subtask1 = SubTask(name="Subtask 1", slug="subtask-1")
    subtask2 = SubTask(name="Subtask 2", slug="subtask-2")

    task1 = Task(name="Task 1", slug="task-1", subtasks=[subtask1, subtask2])
    task2 = Task(name="Task 2", slug="task-2")

    block1 = Block(name="Block 1", slug="block-1", tasks=[task1, task2])
    block2 = Block(name="Block 2", slug="block-2")

    milestone1 = Milestone(
        name="Milestone 1", slug="milestone-1", blocks=[block1, block2]
    )
    milestone2 = Milestone(name="Milestone 2", slug="milestone-2")

    phase1 = Phase(name="Phase 1", slug="phase-1", milestones=[milestone1, milestone2])
    phase2 = Phase(name="Phase 2", slug="phase-2")

    return PrismProject(name="Test Project", phases=[phase1, phase2])


@pytest.fixture
def navigator(sample_project):
    """Create a Navigator instance."""
    return Navigator(sample_project)


def test_navigate_to_root(navigator):
    """Test navigating to root."""
    nav_state = navigator.navigate("~")
    assert nav_state.current_path == "~"


def test_navigate_to_phase(navigator):
    """Test navigating to a phase."""
    nav_state = navigator.navigate("phase-1")
    assert nav_state.current_path == "phase-1"


def test_navigate_to_milestone(navigator):
    """Test navigating to a milestone."""
    nav_state = navigator.navigate("phase-1/milestone-1")
    assert nav_state.current_path == "phase-1/milestone-1"


def test_navigate_to_block(navigator):
    """Test navigating to a block."""
    nav_state = navigator.navigate("phase-1/milestone-1/block-1")
    assert nav_state.current_path == "phase-1/milestone-1/block-1"


def test_navigate_to_task(navigator):
    """Test navigating to a task."""
    nav_state = navigator.navigate("phase-1/milestone-1/block-1/task-1")
    assert nav_state.current_path == "phase-1/milestone-1/block-1/task-1"


def test_navigate_to_subtask(navigator):
    """Test navigating to a subtask."""
    nav_state = navigator.navigate("phase-1/milestone-1/block-1/task-1/subtask-1")
    assert nav_state.current_path == "phase-1/milestone-1/block-1/task-1/subtask-1"


def test_navigate_invalid_path(navigator):
    """Test navigating to invalid path raises error."""
    with pytest.raises(ValueError, match="not found"):
        navigator.navigate("nonexistent")


def test_navigate_current_dir(navigator):
    """Test current directory symbol (.)."""
    navigator.project.navigation = navigator.navigate("phase-1")
    nav_state = navigator.navigate(".")
    assert nav_state.current_path == "phase-1"


def test_navigate_parent_dir(navigator):
    """Test parent directory symbol (..)."""
    navigator.project.navigation = navigator.navigate("phase-1/milestone-1/block-1")
    nav_state = navigator.navigate("..")
    assert nav_state.current_path == "phase-1/milestone-1"


def test_navigate_to_root_from_deep(navigator):
    """Test navigating to root from deep path."""
    navigator.project.navigation = navigator.navigate(
        "phase-1/milestone-1/block-1/task-1"
    )
    nav_state = navigator.navigate("~")
    assert nav_state.current_path == "~"


def test_next_sibling(navigator):
    """Test next sibling navigation (>)."""
    navigator.project.navigation = navigator.navigate("phase-1")
    nav_state = navigator.navigate(">")
    assert nav_state.current_path == "phase-2"


def test_prev_sibling(navigator):
    """Test previous sibling navigation (<)."""
    navigator.project.navigation = navigator.navigate("phase-2")
    nav_state = navigator.navigate("<")
    assert nav_state.current_path == "phase-1"


def test_no_next_sibling(navigator):
    """Test next sibling when at last item."""
    navigator.project.navigation = navigator.navigate("phase-2")
    with pytest.raises(ValueError, match="No next sibling"):
        navigator.navigate(">")


def test_no_prev_sibling(navigator):
    """Test previous sibling when at first item."""
    navigator.project.navigation = navigator.navigate("phase-1")
    with pytest.raises(ValueError, match="No previous sibling"):
        navigator.navigate("<")


def test_navigation_history(navigator):
    """Test that navigation history is tracked."""
    nav_state1 = navigator.navigate("phase-1")
    navigator.project.navigation = nav_state1

    nav_state2 = navigator.navigate("phase-1/milestone-1")
    navigator.project.navigation = nav_state2

    nav_state3 = navigator.navigate("phase-1/milestone-1/block-1")

    assert len(nav_state3.history) >= 2


def test_back_navigation(navigator):
    """Test back navigation."""
    nav_state1 = navigator.navigate("phase-1")
    navigator.project.navigation = nav_state1

    nav_state2 = navigator.navigate("phase-1/milestone-1")
    navigator.project.navigation = nav_state2

    nav_state_back = navigator.back()
    assert nav_state_back.current_path == "phase-1"


def test_back_at_start(navigator):
    """Test back when no history."""
    with pytest.raises(ValueError, match="No navigation history"):
        navigator.back()


def test_resolve_path_absolute(navigator):
    """Test resolving absolute path."""
    resolved = navigator.resolve_path("phase-1/milestone-1")
    assert resolved.path == "phase-1/milestone-1"
    assert resolved.item_type == "milestone"


def test_resolve_path_relative(navigator):
    """Test resolving relative path with current context."""
    navigator.project.navigation = NavigationState(current_path="phase-1")
    resolved = navigator.resolve_path("milestone-1", "phase-1")
    # Relative paths need to be resolved in implementation
    assert resolved.item is not None


def test_resolve_path_parent(navigator):
    """Test resolving parent path."""
    navigator.project.navigation = NavigationState(current_path="phase-1/milestone-1")
    resolved = navigator.resolve_path("..", "phase-1/milestone-1")
    assert resolved.path == "phase-1"


def test_get_children_root(navigator):
    """Test getting children at root."""
    children = navigator.get_children("~")
    assert len(children) == 2  # Two phases


def test_get_children_phase(navigator):
    """Test getting children of a phase."""
    children = navigator.get_children("phase-1")
    assert len(children) == 2  # Two milestones
