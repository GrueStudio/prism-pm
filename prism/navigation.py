"""Navigation system for hierarchical project traversal."""

from typing import Any, List, Optional, Union
from dataclasses import dataclass
from enum import Enum

import os
from datetime import datetime

from prism.models import (
    ItemStatus,
    Action,
    Deliverable,
    Objective,
    PrismProject,
    NavigationState,
    Phase,
    Milestone,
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
    item: Optional[Union[Phase, Milestone, Objective, Deliverable, Action]]
    item_type: Optional[str]
    parent_path: Optional[str]


class Navigator:
    """Handles path resolution and navigation within the project hierarchy."""

    def __init__(self, project: PrismProject):
        self.project = project

    def _find_by_slug_in_list(self, item_list: List[Any], slug: str) -> Optional[Any]:
        """Helper to find an item by slug in a given list."""
        for item in item_list:
            if item.slug == slug:
                return item
        return None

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
            if not self.project.navigation.current_path or self.project.navigation.current_path == "~":
                return ResolvedPath(
                    path="~", item=None, item_type="root", parent_path=None
                )
            parent = self._get_parent_path(self.project.navigation.current_path)
            return self.resolve_path(parent, current_path=self.project.navigation.current_path)

        if path.startswith(PathSymbol.NEXT.value) or path.startswith(
            PathSymbol.PREV.value
        ):
            return self._resolve_sibling_navigation(path, current_path)
        
        segments = [s for s in path.split("/") if s]

        if not segments:
            return ResolvedPath(path="~", item=None, item_type="root", parent_path=None)

        # Special handling for single-segment paths
        if len(segments) == 1:
            slug = segments[0]
            
            # 1. Try to resolve as a top-level Phase
            item = self._find_by_slug_in_list(self.project.strategic_phases, slug)
            if item:
                return ResolvedPath(path=slug, item=item, item_type="phase", parent_path="~")
            
            # 2. Try to resolve as a top-level Milestone
            item = self._find_by_slug_in_list(self.project.strategic_milestones, slug)
            if item:
                return ResolvedPath(path=slug, item=item, item_type="milestone", parent_path="~")
            
            # 3. Try to resolve as a top-level Objective
            item = self._find_by_slug_in_list(self.project.objectives, slug)
            if item:
                return ResolvedPath(path=slug, item=item, item_type="objective", parent_path="~")
            
            # 4. If current_path exists and is an execution item, try to resolve as a relative child
            if current_path and current_path != "~":
                resolved_current = self.resolve_path(current_path) # Resolve current path to get its type
                if resolved_current.item_type in ["objective", "deliverable"]:
                    # This means 'path' could be a child of 'current_path' in the execution hierarchy
                    full_relative_path = f"{current_path}/{path}"
                    full_segments = [s for s in full_relative_path.split("/") if s]
                    return self._resolve_execution_segments(full_segments)
            
            # If none of the above, it's not found
            raise ValueError(f"Item not found: {slug}")
        else:
            # Multi-segment path: always resolve as an execution path from the root.
            # This implicitly means multi-segment paths are always absolute within the execution hierarchy.
            return self._resolve_execution_segments(segments)

    def _resolve_execution_segments(self, segments: List[str]) -> ResolvedPath:
        """Resolve path segments for the execution hierarchy (objective/deliverable/action)."""
        if not segments:
            raise ValueError("Empty segments provided for execution path resolution.")

        first_slug = segments[0]
        objective = self._find_by_slug_in_list(self.project.objectives, first_slug)
        if not objective:
            raise ValueError(f"Objective not found: {first_slug}")

        current_item = objective
        current_item_type = "objective"
        current_path_str = first_slug
        parent_path_str = "~"

        if len(segments) == 1:
            return ResolvedPath(path=current_path_str, item=current_item, item_type=current_item_type, parent_path=parent_path_str)

        # Resolve subsequent segments (deliverable, action)
        for i, slug in enumerate(segments[1:]):
            previous_item = current_item
            previous_item_type = current_item_type
            
            parent_path_str = current_path_str 

            if previous_item_type == "objective" and isinstance(previous_item, Objective):
                current_item = self._find_by_slug_in_list(previous_item.deliverables, slug)
                current_item_type = "deliverable"
            elif previous_item_type == "deliverable" and isinstance(previous_item, Deliverable):
                current_item = self._find_by_slug_in_list(previous_item.actions, slug)
                current_item_type = "action"
            else:
                raise ValueError(f"Cannot navigate further from {previous_item_type}: {previous_item.name} with segment {slug}")

            if not current_item:
                raise ValueError(f"Item not found: {slug} under {previous_item.name} ({previous_item_type})")

            current_path_str = f"{current_path_str}/{slug}"

        return ResolvedPath(path=current_path_str, item=current_item, item_type=current_item_type, parent_path=parent_path_str)

    def _get_parent_path(self, path: str) -> str:
        """Get the parent path of the current path."""
        if not path or path == "~":
            return "~"

        segments = path.split("/")
        if len(segments) == 1:  # Top-level item (Phase, Milestone, Objective)
            return "~"

        return "/".join(segments[:-1])

    def _resolve_sibling_navigation(
        self, symbol: str, current_path: Optional[str]
    ) -> ResolvedPath:
        """Resolve next/previous sibling navigation in the new hierarchy."""
        if not current_path or current_path == "~":
            raise ValueError("Cannot navigate to siblings from root")

        incomplete_only = len(symbol) > 1  # >> or <<
        forward = symbol.startswith(">")

        resolved_current = self.resolve_path(current_path)
        current_item = resolved_current.item
        current_item_type = resolved_current.item_type
        parent_path = self._get_parent_path(current_path)
        current_slug = current_item.slug if current_item else ""

        siblings_list = self._get_siblings(parent_path, current_item_type, current_slug)
        if not siblings_list:
            raise ValueError("No siblings found")

        # Find current position
        current_idx = None
        for idx, item in enumerate(siblings_list):
            if item.slug == current_slug:
                current_idx = idx
                break

        if current_idx is None:
            raise ValueError(f"Current item not found in siblings: {current_slug}")

        # Find next/previous
        sibling = self._find_sibling(
            siblings_list, current_idx, forward, incomplete_only
        )

        if not sibling:
            raise ValueError(f"No {'next' if forward else 'previous'} sibling found")

        # Build new path
        if parent_path == "~":
            new_path = sibling.slug
        else:
            new_path = f"{parent_path}/{sibling.slug}"

        return self.resolve_path(new_path)

    def _get_siblings(self, parent_path: str, current_item_type: str, current_item_slug: str) -> List[Any]:
        """
        Get the list of siblings at the current level.
        `parent_path` is the path to the parent.
        `current_item_type` is the type of the item for which we want siblings.
        `current_item_slug` is the slug of the current item.
        """
        # Siblings of a top-level item are other top-level items of the same type.
        if parent_path == "~":
            if current_item_type == "phase":
                return sorted(self.project.strategic_phases, key=lambda x: x.name)
            elif current_item_type == "milestone":
                return sorted(self.project.strategic_milestones, key=lambda x: x.name)
            elif current_item_type == "objective":
                return sorted(self.project.objectives, key=lambda x: x.name)
            else:
                # Should not happen for a top-level item if resolved correctly
                return []
        
        # For nested execution items
        resolved_parent = self.resolve_path(parent_path)
        parent_item = resolved_parent.item

        if not parent_item:
            return []

        if resolved_parent.item_type == "objective" and isinstance(parent_item, Objective):
            return sorted(parent_item.deliverables, key=lambda x: x.name)
        elif resolved_parent.item_type == "deliverable" and isinstance(parent_item, Deliverable):
            return sorted(parent_item.actions, key=lambda x: x.name)

        return []

    def _find_sibling(
        self,
        siblings: List[Any],
        current_idx: int,
        forward: bool,
        incomplete_only: bool,
    ) -> Optional[Any]:
        """Find the next or previous sibling, optionally filtering by completion."""
        direction = 1 if forward else -1
        idx = current_idx + direction

        while 0 <= idx < len(siblings):
            sibling = siblings[idx]
            if not incomplete_only or (hasattr(sibling, 'status') and sibling.status != ItemStatus.COMPLETED):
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
        self.project.navigation = new_state
        self.project.updated_at = datetime.now()
        return new_state

    def back(self) -> NavigationState:
        """Navigate back to previous location in history."""
        if not self.project.navigation.history:
            raise ValueError("No navigation history")

        # Pop last item from history
        history = self.project.navigation.history[:]
        previous_path = history.pop()

        new_state = NavigationState(current_path=previous_path, history=history)
        self.project.navigation = new_state
        self.project.updated_at = datetime.now()
        return new_state

    def get_children(self, path: Optional[str] = None) -> List[Any]:
        """Get children of the item at path."""
        if path is None or path == "~":
            # Children at root are all top-level strategic and execution items, sorted
            all_top_level_items = []
            all_top_level_items.extend(self.project.strategic_phases)
            all_top_level_items.extend(self.project.strategic_milestones)
            all_top_level_items.extend(self.project.objectives)
            return sorted(all_top_level_items, key=lambda x: x.name)

        resolved = self.resolve_path(path)
        item = resolved.item

        if not item:
            return []

        # Return children based on type
        if resolved.item_type == "phase" and isinstance(item, Phase):
            # Children of a phase are milestones linked to it
            return sorted([m for m in self.project.strategic_milestones if m.linked_strategic_phase_slug == item.slug], key=lambda x: x.name)
        elif resolved.item_type == "milestone" and isinstance(item, Milestone):
            # Children of a milestone are objectives linked to it
            return sorted([o for o in self.project.objectives if o.linked_strategic_milestone_slug == item.slug], key=lambda x: x.name)
        elif resolved.item_type == "objective" and isinstance(item, Objective):
            return sorted(item.deliverables, key=lambda x: x.name)
        elif resolved.item_type == "deliverable" and isinstance(item, Deliverable):
            return sorted(item.actions, key=lambda x: x.name)

        return []
