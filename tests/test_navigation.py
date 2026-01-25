"""Tests for navigation system."""

import pytest

from prism.models import (
    Action,
    Deliverable,
    Milestone,
    NavigationState,
    Objective,
    Phase,
    PrismProject,
)
from prism.navigation import Navigator, ResolvedPath
from prism.core import PrismCore


@pytest.fixture
def sample_project():
    """Create a sample project for testing with the new strategic and execution hierarchy."""
    action1 = Action(name="Action 1", slug="action-1")
    action2 = Action(name="Action 2", slug="action-2")

    deliverable1 = Deliverable(name="Deliverable 1", slug="deliverable-1", actions=[action1, action2])
    deliverable2 = Deliverable(name="Deliverable 2", slug="deliverable-2")

    objective1 = Objective(name="Objective 1", slug="objective-1", deliverables=[deliverable1, deliverable2],
                           linked_strategic_milestone_slug="milestone-1")
    objective2 = Objective(name="Objective 2", slug="objective-2", deliverables=[])

    milestone1 = Milestone(name="Milestone 1", slug="milestone-1", linked_strategic_phase_slug="phase-1")
    milestone2 = Milestone(name="Milestone 2", slug="milestone-2", linked_strategic_phase_slug="phase-1")

    phase1 = Phase(name="Phase 1", slug="phase-1")
    phase2 = Phase(name="Phase 2", slug="phase-2")

    return PrismProject(
        name="Test Project",
        strategic_phases=[phase1, phase2],
        strategic_milestones=[milestone1, milestone2],
        objectives=[objective1, objective2],
        current_strategic_phase_slug=phase1.slug,
        current_strategic_milestone_slug=milestone1.slug,
    )


@pytest.fixture
def navigator(sample_project):
    """Create a Navigator instance."""
    core = PrismCore(sample_project) # Navigator now relies on Core for project context
    return core.navigator


def test_navigate_to_root(navigator):
    """Test navigating to root."""
    nav_state = navigator.navigate("~")
    assert nav_state.current_path == "~"


def test_navigate_to_phase(navigator):
    """Test navigating to a strategic phase."""
    nav_state = navigator.navigate("phase-1")
    assert nav_state.current_path == "phase-1"


def test_navigate_to_milestone(navigator):
    """Test navigating to a strategic milestone."""
    # A milestone is linked to a phase, but the navigation path is just its slug
    nav_state = navigator.navigate("milestone-1")
    assert nav_state.current_path == "milestone-1"


def test_navigate_to_objective(navigator):
    """Test navigating to an objective."""
    nav_state = navigator.navigate("objective-1")
    assert nav_state.current_path == "objective-1"


def test_navigate_to_deliverable(navigator):
    """Test navigating to a deliverable."""
    nav_state = navigator.navigate("objective-1/deliverable-1")
    assert nav_state.current_path == "objective-1/deliverable-1"


def test_navigate_to_action(navigator):
    """Test navigating to an action."""
    nav_state = navigator.navigate("objective-1/deliverable-1/action-1")
    assert nav_state.current_path == "objective-1/deliverable-1/action-1"


def test_navigate_invalid_path(navigator):
    """Test navigating to invalid path raises error."""
    with pytest.raises(ValueError, match="not found"):
        navigator.navigate("nonexistent")


def test_navigate_current_dir(navigator):
    """Test current directory symbol (.)."""
    navigator.project.navigation = navigator.navigate("phase-1")
    nav_state = navigator.navigate(".")
    assert nav_state.current_path == "phase-1"


def test_navigate_parent_from_phase(navigator):
    """Test parent directory symbol (..) from a phase."""
    navigator.project.navigation = navigator.navigate("phase-1")
    nav_state = navigator.navigate("..")
    assert nav_state.current_path == "~" # Parent of a top-level phase is root


def test_navigate_parent_from_milestone(navigator):
    """Test parent directory symbol (..) from a milestone."""
    navigator.project.navigation = navigator.navigate("milestone-1")
    nav_state = navigator.navigate("..")
    assert nav_state.current_path == "~" # Milestones are top-level items in project.strategic_milestones


def test_navigate_parent_from_objective(navigator):
    """Test parent directory symbol (..) from an objective."""
    navigator.project.navigation = navigator.navigate("objective-1")
    nav_state = navigator.navigate("..")
    assert nav_state.current_path == "~" # Objectives are top-level items in project.objectives


def test_navigate_parent_from_deliverable(navigator):
    """Test parent directory symbol (..) from a deliverable."""
    navigator.project.navigation = navigator.navigate("objective-1/deliverable-1")
    nav_state = navigator.navigate("..")
    assert nav_state.current_path == "objective-1"


def test_navigate_parent_from_action(navigator):
    """Test parent directory symbol (..) from an action."""
    navigator.project.navigation = navigator.navigate("objective-1/deliverable-1/action-1")
    nav_state = navigator.navigate("..")
    assert nav_state.current_path == "objective-1/deliverable-1"


def test_navigate_to_root_from_deep(navigator):
    """Test navigating to root from deep path."""
    navigator.project.navigation = navigator.navigate(
        "objective-1/deliverable-1/action-1"
    )
    nav_state = navigator.navigate("~")
    assert nav_state.current_path == "~"


def test_next_sibling_phase(navigator):
    """Test next sibling navigation (>) for phases."""
    navigator.project.navigation = navigator.navigate("phase-1")
    nav_state = navigator.navigate(">")
    assert nav_state.current_path == "phase-2"


def test_prev_sibling_phase(navigator):
    """Test previous sibling navigation (<) for phases."""
    navigator.project.navigation = navigator.navigate("phase-2")
    nav_state = navigator.navigate("<")
    assert nav_state.current_path == "phase-1"


def test_next_sibling_milestone(navigator):
    """Test next sibling navigation (>) for milestones."""
    navigator.project.navigation = navigator.navigate("milestone-1")
    nav_state = navigator.navigate(">")
    assert nav_state.current_path == "milestone-2"


def test_prev_sibling_milestone(navigator):
    """Test previous sibling navigation (<) for milestones."""
    navigator.project.navigation = navigator.navigate("milestone-2")
    nav_state = navigator.navigate("<")
    assert nav_state.current_path == "milestone-1"


def test_next_sibling_objective(navigator):
    """Test next sibling navigation (>) for objectives."""
    navigator.project.navigation = navigator.navigate("objective-1")
    nav_state = navigator.navigate(">")
    assert nav_state.current_path == "objective-2"


def test_prev_sibling_objective(navigator):
    """Test previous sibling navigation (<) for objectives."""
    navigator.project.navigation = navigator.navigate("objective-2")
    nav_state = navigator.navigate("<")
    assert nav_state.current_path == "objective-1"


def test_next_sibling_deliverable(navigator):
    """Test next sibling navigation (>) for deliverables."""
    navigator.project.navigation = navigator.navigate("objective-1/deliverable-1")
    nav_state = navigator.navigate(">")
    assert nav_state.current_path == "objective-1/deliverable-2"


def test_prev_sibling_deliverable(navigator):
    """Test previous sibling navigation (<) for deliverables."""
    navigator.project.navigation = navigator.navigate("objective-1/deliverable-2")
    nav_state = navigator.navigate("<")
    assert nav_state.current_path == "objective-1/deliverable-1"


def test_next_sibling_action(navigator):
    """Test next sibling navigation (>) for actions."""
    navigator.project.navigation = navigator.navigate("objective-1/deliverable-1/action-1")
    nav_state = navigator.navigate(">")
    assert nav_state.current_path == "objective-1/deliverable-1/action-2"


def test_prev_sibling_action(navigator):
    """Test previous sibling navigation (<) for actions."""
    navigator.project.navigation = navigator.navigate("objective-1/deliverable-1/action-2")
    nav_state = navigator.navigate("<")
    assert nav_state.current_path == "objective-1/deliverable-1/action-1"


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

    nav_state2 = navigator.navigate("objective-1") # Navigate to objective-1 as a top-level item
    navigator.project.navigation = nav_state2

    nav_state3 = navigator.navigate("objective-1/deliverable-1")

    assert len(nav_state3.history) >= 2


def test_back_navigation(navigator):
    """Test back navigation."""
    nav_state1 = navigator.navigate("phase-1")
    navigator.project.navigation = nav_state1

    nav_state2 = navigator.navigate("objective-1/deliverable-1")
    navigator.project.navigation = nav_state2

    nav_state_back = navigator.back()
    assert nav_state_back.current_path == "phase-1"


def test_back_at_start(navigator):
    """Test back when no history."""
    with pytest.raises(ValueError, match="No navigation history"):
        navigator.back()


def test_resolve_path_absolute(navigator):
    """Test resolving absolute path."""
    resolved = navigator.resolve_path("objective-1/deliverable-1")
    assert resolved.path == "objective-1/deliverable-1"
    assert resolved.item_type == "deliverable"


    def test_resolve_path_relative(navigator):
        """Test resolving relative path with current context."""
        navigator.project.navigation = NavigationState(current_path="objective-1")
        resolved = navigator.resolve_path("deliverable-1", current_path=navigator.project.navigation.current_path)
        assert resolved.item is not None
        assert resolved.path == "objective-1/deliverable-1" # Ensure full path is returned

def test_resolve_path_parent(navigator):
    """Test resolving parent path."""
    navigator.project.navigation = NavigationState(current_path="objective-1/deliverable-1")
    resolved = navigator.resolve_path("..")
    assert resolved.path == "objective-1"


def test_get_children_root(navigator):
    """Test getting children at root (phases, milestones, objectives)."""
    children = navigator.get_children("~")
    # Should include phases, milestones, and objectives at root
    # For now, let's just check the count of top-level items.
    assert len(children) == 6 # 2 Phases + 2 Milestones + 2 Objectives


def test_get_children_phase(navigator):
    """Test getting children of a strategic phase (should be linked milestones)."""
    children = navigator.get_children("phase-1")
    # Given the new structure, a phase does not directly "contain" milestones.
    # The navigator's get_children should return milestones linked to this phase.
    assert len(children) == 2 # milestone-1 and milestone-2 are linked to phase-1


def test_get_children_milestone(navigator):
    """Test getting children of a strategic milestone (should be linked objectives)."""
    children = navigator.get_children("milestone-1")
    # Similar to phases, milestones don't directly "contain" objectives.
    # The navigator's get_children should return objectives linked to this milestone.
    assert len(children) == 1 # objective-1 is linked to milestone-1


def test_get_children_objective(navigator):
    """Test getting children of an objective (should be deliverables)."""
    children = navigator.get_children("objective-1")
    assert len(children) == 2 # deliverable-1, deliverable-2


def test_get_children_deliverable(navigator):
    """Test getting children of a deliverable (should be actions)."""
    children = navigator.get_children("objective-1/deliverable-1")
    assert len(children) == 2 # action-1, action-2
