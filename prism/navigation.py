"""Navigation system for hierarchical project traversal."""

from dataclasses import dataclass
from enum import Enum
from typing import List, Optional, Union

from prism.models import (
    Block,
    ItemStatus,
    Milestone,
    NavigationState,
    Phase,
    PrismProject,
    SubTask,
    Task,
)


class PathSymbol(Enum):
    """Special path symbols for navigation."""

    ROOT = "~"
    CURRENT = "."
    PARENT = ".."
    NEXT = ">"
    PREV = "<"
    NEXT_INCOMPLETE = ">>"
    PREV_INCOMPLETE = "<<"


@dataclass
class ResolvedPath:
    """Result of path resolution."""

    path: str
    item: Optional[Union[Phase, Milestone, Block, Task, SubTask]]
    item_type: Optional[str]
    parent_path: Optional[str]


class Navigator:
    """Handles path resolution and navigation within the project hierarchy."""

    def __init__(self, project: PrismProject):
        self.project = project

    def resolve_path(
        self, path: str, current_path: Optional[str] = None
    ) -> ResolvedPath:
        """
        Resolve a path to an item in the project hierarchy.

        Args:
            path: The path to resolve (can include special symbols)
            current_path: The current navigation path (from navigation state)

        Returns:
            ResolvedPath with the resolved item and metadata
        """
        # Handle special symbols first
        if path == PathSymbol.ROOT.value:
            return ResolvedPath(path="~", item=None, item_type="root", parent_path=None)

        if path == PathSymbol.CURRENT.value:
            if not current_path:
                return ResolvedPath(
                    path="~", item=None, item_type="root", parent_path=None
                )
            return self.resolve_path(current_path)

        if path == PathSymbol.PARENT.value:
            if not current_path:
                return ResolvedPath(
                    path="~", item=None, item_type="root", parent_path=None
                )
            parent = self._get_parent_path(current_path)
            return self.resolve_path(parent)

        if path.startswith(PathSymbol.NEXT.value) or path.startswith(
            PathSymbol.PREV.value
        ):
            return self._resolve_sibling_navigation(path, current_path)

        if current_path and current_path != "~" and "/" not in path:
            path = f"{current_path}/{path}"

        # Regular path resolution
        segments = [s for s in path.split("/") if s]

        if not segments:
            return ResolvedPath(path="~", item=None, item_type="root", parent_path=None)

        return self._resolve_segments(segments)

    def _resolve_segments(self, segments: List[str]) -> ResolvedPath:
        """Resolve path segments to find the target item."""
        if len(segments) == 0:
            return ResolvedPath(path="~", item=None, item_type="root", parent_path=None)

        # Find phase
        phase = self._find_by_slug(self.project.phases, segments[0])
        if not phase:
            raise ValueError(f"Phase not found: {segments[0]}")

        if len(segments) == 1:
            return ResolvedPath(
                path=segments[0], item=phase, item_type="phase", parent_path="~"
            )

        # Find milestone
        milestone = self._find_by_slug(phase.milestones, segments[1])
        if not milestone:
            raise ValueError(
                f"Milestone not found: {segments[1]} in phase {segments[0]}"
            )

        if len(segments) == 2:
            path = "/".join(segments)
            return ResolvedPath(
                path=path,
                item=milestone,
                item_type="milestone",
                parent_path=segments[0],
            )

        # Find block
        block = self._find_by_slug(milestone.blocks, segments[2])
        if not block:
            raise ValueError(f"Block not found: {segments[2]}")

        if len(segments) == 3:
            path = "/".join(segments)
            parent = "/".join(segments[:2])
            return ResolvedPath(
                path=path, item=block, item_type="block", parent_path=parent
            )

        # Find task
        task = self._find_by_slug(block.tasks, segments[3])
        if not task:
            raise ValueError(f"Task not found: {segments[3]}")

        if len(segments) == 4:
            path = "/".join(segments)
            parent = "/".join(segments[:3])
            return ResolvedPath(
                path=path, item=task, item_type="task", parent_path=parent
            )

        # Find subtask
        subtask = self._find_by_slug(task.subtasks, segments[4])
        if not subtask:
            raise ValueError(f"Subtask not found: {segments[4]}")

        path = "/".join(segments)
        parent = "/".join(segments[:4])
        return ResolvedPath(
            path=path, item=subtask, item_type="subtask", parent_path=parent
        )

    def _find_by_slug(
        self, items: List, slug: str
    ) -> Optional[Union[Phase, Milestone, Block, Task, SubTask]]:
        """Find an item by slug in a list."""
        for item in items:
            if item.slug == slug:
                return item
        return None

    def _get_parent_path(self, path: str) -> str:
        """Get the parent path of the current path."""
        if not path or path == "~":
            return "~"

        segments = path.split("/")
        if len(segments) == 1:
            return "~"

        return "/".join(segments[:-1])

    def _resolve_sibling_navigation(
        self, symbol: str, current_path: Optional[str]
    ) -> ResolvedPath:
        """Resolve next/previous sibling navigation."""
        if not current_path or current_path == "~":
            raise ValueError("Cannot navigate to siblings from root")

        incomplete_only = len(symbol) > 1  # >> or <<
        forward = symbol.startswith(">")

        # Get current item and its siblings
        segments = current_path.split("/")
        parent_path = self._get_parent_path(current_path)
        current_slug = segments[-1]

        siblings = self._get_siblings(parent_path, len(segments))
        if not siblings:
            raise ValueError("No siblings found")

        # Find current position
        current_idx = None
        for idx, item in enumerate(siblings):
            if item.slug == current_slug:
                current_idx = idx
                break

        if current_idx is None:
            raise ValueError(f"Current item not found in siblings: {current_slug}")

        # Find next/previous
        sibling = self._find_sibling(siblings, current_idx, forward, incomplete_only)

        if not sibling:
            raise ValueError(f"No {'next' if forward else 'previous'} sibling found")

        # Build new path
        new_segments = segments[:-1] + [sibling.slug]
        new_path = "/".join(new_segments)

        return self.resolve_path(new_path)

    def _get_siblings(self, parent_path: str, depth: int) -> List:
        """Get the list of siblings at the current depth."""
        if parent_path == "~":
            return self.project.phases

        parent = self.resolve_path(parent_path)

        if depth == 2:  # Milestones
            return parent.item.milestones
        elif depth == 3:  # Blocks
            return parent.item.blocks
        elif depth == 4:  # Tasks
            return parent.item.tasks
        elif depth == 5:  # Subtasks
            return parent.item.subtasks

        return []

    def _find_sibling(
        self, siblings: List, current_idx: int, forward: bool, incomplete_only: bool
    ) -> Optional[Union[Phase, Milestone, Block, Task, SubTask]]:
        """Find the next or previous sibling, optionally filtering by completion."""
        direction = 1 if forward else -1
        idx = current_idx + direction

        while 0 <= idx < len(siblings):
            sibling = siblings[idx]
            if not incomplete_only or sibling.status != ItemStatus.COMPLETED:
                return sibling
            idx += direction

        return None

    def navigate(self, path: str) -> NavigationState:
        """
        Navigate to a path and return updated navigation state.

        Args:
            path: The path to navigate to

        Returns:
            Updated NavigationState
        """
        current_path = self.project.navigation.current_path

        # Resolve the path
        resolved = self.resolve_path(path, current_path)

        # Update navigation state
        new_state = NavigationState(
            current_path=resolved.path,
            history=self.project.navigation.history + [current_path]
            if current_path
            else [],
        )

        return new_state

    def back(self) -> NavigationState:
        """Navigate back to previous location in history."""
        if not self.project.navigation.history:
            raise ValueError("No navigation history")

        # Pop last item from history
        history = self.project.navigation.history[:]
        previous_path = history.pop()

        return NavigationState(current_path=previous_path, history=history)

    def get_children(self, path: Optional[str] = None) -> List:
        """Get children of the item at path."""
        if path is None:
            path = self.project.navigation.current_path

        if not path or path == "~":
            return self.project.phases

        resolved = self.resolve_path(path)
        item = resolved.item

        if not item:
            return self.project.phases

        # Return children based on type
        if hasattr(item, "milestones"):
            return item.milestones
        elif hasattr(item, "blocks"):
            return item.blocks
        elif hasattr(item, "tasks"):
            return item.tasks
        elif hasattr(item, "subtasks"):
            return item.subtasks

        return []
