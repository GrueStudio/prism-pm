"""Core business logic for project management operations."""

import uuid
from datetime import datetime
from typing import List, Optional, Union

from prism.models import (
    ItemStatus,
    Action,
    Deliverable,
    Objective,
    PrismProject,
    Phase, # Now a strategic object
    Milestone, # Now a strategic object
)
from prism.navigation import Navigator, ResolvedPath
from prism.utils import slugify


class PrismCore:
    """Core operations for managing the project hierarchy."""

    def __init__(self, project: PrismProject):
        self.project = project
        self.navigator = Navigator(project) # Navigator will need to be updated later

    # ============================================================================
    # STRATEGIC ITEM MANAGEMENT (Phase & Milestone)
    # ============================================================================


    def get_strategic_milestone(self, slug: str, include_archived: bool = False) -> Milestone:
        """Get a strategic milestone by its slug."""
        # Search active milestones first
        for milestone in self.project.strategic_milestones:
            if milestone.slug == slug:
                return milestone
        
        # Search archived milestones if allowed
        if include_archived:
            for milestone in self.project.archived_strategic_milestones:
                if milestone.slug == slug:
                    return milestone
        
        raise ValueError(f"Strategic Milestone with slug '{slug}' not found.")

    def update_strategic_milestone(
        self, slug: str, name: Optional[str] = None, description: Optional[str] = None, status: Optional[ItemStatus] = None
    ) -> Milestone:
        """Update a strategic milestone's properties."""
        milestone = self.get_strategic_milestone(slug)
        if name:
            new_slug = slugify(name)
            if new_slug != slug and any(
                m.slug == new_slug for m in self.project.strategic_milestones
            ):
                raise ValueError(f"Strategic Milestone with slug '{new_slug}' already exists.")
            milestone.name = name
            milestone.slug = new_slug
        if description is not None:
            milestone.description = description
        if status:
            if milestone.status == ItemStatus.COMPLETED and status != ItemStatus.COMPLETED:
                milestone.completed_at = None
            milestone.status = status
        milestone.updated_at = datetime.now()
        self.project.updated_at = datetime.now()
        return milestone

    def complete_strategic_phase(self, slug: str, include_archived: bool = False) -> Phase:
        """Mark a strategic phase as completed."""
        phase = self.get_strategic_phase(slug, include_archived=True)

        if phase.status == ItemStatus.COMPLETED:
            raise ValueError(f"Strategic Phase '{phase.name}' is already completed.")

        # Complete the current strategic milestone if it exists and is linked to this phase
        if self.project.current_strategic_milestone_slug:
            current_milestone = self.get_strategic_milestone(self.project.current_strategic_milestone_slug)
            if current_milestone.linked_strategic_phase_slug == phase.slug and current_milestone.status != ItemStatus.COMPLETED:
                try:
                    self.complete_strategic_milestone(current_milestone.slug)
                    self._set_current_strategic_milestone(None) # Clear the current milestone after completion
                except ValueError as e:
                    # This might happen if the milestone itself has incomplete objectives.
                    # For now, re-raise as it indicates a problem that needs user attention.
                    raise ValueError(f"Could not complete current strategic milestone '{current_milestone.name}' before completing phase '{phase.name}': {e}")
        
        # Check if all linked milestones are completed (including any that were just implicitly completed)
        incomplete_milestones = [
            m.name for m in self.project.strategic_milestones
            if m.linked_strategic_phase_slug == phase.slug and m.status != ItemStatus.COMPLETED
        ]
        # if incomplete_milestones: # Only raise error if there are actual incomplete milestones
        #     raise ValueError(
        #         f"Cannot complete strategic phase '{phase.name}' because it has "
        #         f"incomplete linked milestones: {', '.join(incomplete_milestones)}"
        #     )

        phase.status = ItemStatus.COMPLETED
        phase.completed_at = datetime.now()
        phase.updated_at = datetime.now()
        self.project.updated_at = datetime.now()

        # Capture slugs of completed milestones under this phase
        phase.completed_milestones_slugs = [
            m.slug for m in self.project.strategic_milestones
            if m.linked_strategic_phase_slug == phase.slug and m.status == ItemStatus.COMPLETED
        ]

        # Remove from active list and add to archived list
        self.project.strategic_phases.remove(phase)
        self.project.archived_strategic_phases.append(phase)

        return phase

    def complete_strategic_milestone(self, slug: str, include_archived: bool = False) -> Milestone:
        """Mark a strategic milestone as completed."""
        milestone = self.get_strategic_milestone(slug, include_archived=True)

        if milestone.status == ItemStatus.COMPLETED:
            raise ValueError(f"Strategic Milestone '{milestone.name}' is already completed.")
        

        # Check if all linked objectives are completed
        incomplete_objectives = [
            obj.name for obj in self.project.objectives
            if obj.linked_strategic_milestone_slug == milestone.slug and obj.status != ItemStatus.COMPLETED
        ]
        # if incomplete_objectives: # Only raise error if there are actual incomplete objectives
        #     raise ValueError(
        #         f"Cannot complete strategic milestone '{milestone.name}' because it has "
        #         f"incomplete linked objectives: {', '.join(incomplete_objectives)}"
        #     )

        milestone.status = ItemStatus.COMPLETED
        milestone.completed_at = datetime.now()
        milestone.updated_at = datetime.now()
        self.project.updated_at = datetime.now()

        # Capture slugs of completed objectives under this milestone
        milestone.completed_objectives_slugs = [
            obj.slug for obj in self.project.objectives
            if obj.linked_strategic_milestone_slug == milestone.slug and obj.status == ItemStatus.COMPLETED
        ]

        # Remove from active list and add to archived list
        self.project.strategic_milestones.remove(milestone)
        self.project.archived_strategic_milestones.append(milestone)

        return milestone

    def delete_strategic_milestone(self, slug: str) -> None:
        """Delete a strategic milestone."""
        milestone = self.get_strategic_milestone(slug)
        # TODO: Add logic to check if any objectives are linked to this milestone before deleting
        self.project.strategic_milestones.remove(milestone)
        self.project.updated_at = datetime.now()

    def _set_current_strategic_phase(self, phase_slug: Optional[str]) -> None:
        """Sets the provided strategic phase as current. Does not handle archiving/completion."""
        self.project.current_strategic_phase_slug = phase_slug
        self.project.current_strategic_milestone_slug = None # Clear current milestone when new phase is set
        self.project.updated_at = datetime.now()

    def _set_current_strategic_milestone(self, milestone_slug: Optional[str]) -> None:
        """Sets the provided strategic milestone as current. Does not handle archiving/completion."""
        self.project.current_strategic_milestone_slug = milestone_slug
        self.project.updated_at = datetime.now()

    def add_strategic_phase_with_completion(self, name: str, description: Optional[str] = None) -> Phase:
        """
        Add a new strategic phase to the project.
        If a phase is currently active, it is marked as completed and archived.
        The new phase is then set as the current strategic phase.
        """
        slug = slugify(name)
        if any(p.slug == slug for p in self.project.strategic_phases) or \
           any(p.slug == slug for p in self.project.archived_strategic_phases):
            raise ValueError(f"Strategic Phase with slug '{slug}' already exists")

        # Complete and archive the current phase if one exists
        if self.project.current_strategic_phase_slug:
            try:
                # Complete the current phase (this will also complete its milestones if needed)
                self.complete_strategic_phase(self.project.current_strategic_phase_slug)
            except ValueError as e:
                # Log or handle cases where current phase cannot be completed (e.g., incomplete milestones)
                # For now, we'll re-raise as it indicates a problem that needs user attention
                raise e
        
        phase = Phase(
            slug=slug,
            name=name,
            description=description,
            status=ItemStatus.PENDING,
        )
        self.project.strategic_phases.append(phase)
        self._set_current_strategic_phase(slug) # Set this new phase as current
        self.project.updated_at = datetime.now()
        return phase

    def add_strategic_milestone_with_completion(self, name: str, description: Optional[str] = None) -> Milestone:
        """
        Add a new strategic milestone to the project.
        If a milestone is currently active, it is marked as completed and archived.
        The new milestone is then set as the current strategic milestone.
        It is linked to the current strategic phase, if one exists.
        """
        slug = slugify(name)
        if any(m.slug == slug for m in self.project.strategic_milestones) or \
           any(m.slug == slug for m in self.project.archived_strategic_milestones):
            raise ValueError(f"Strategic Milestone with slug '{slug}' already exists")

        # Complete and archive the current milestone if one exists
        if self.project.current_strategic_milestone_slug:
            try:
                self.complete_strategic_milestone(self.project.current_strategic_milestone_slug)
            except ValueError as e:
                # Log or handle cases where current milestone cannot be completed (e.g., incomplete objectives)
                # For now, we'll re-raise as it indicates a problem that needs user attention
                raise e

        linked_strategic_phase_slug = self.project.current_strategic_phase_slug

        milestone = Milestone(
            slug=slug,
            name=name,
            description=description,
            status=ItemStatus.PENDING,
            linked_strategic_phase_slug=linked_strategic_phase_slug,
        )
        self.project.strategic_milestones.append(milestone)
        self._set_current_strategic_milestone(slug) # Set this new milestone as current
        self.project.updated_at = datetime.now()
        return milestone

    def get_strategic_phase(self, slug: str, include_archived: bool = False) -> Phase:
        """Get a strategic phase by its slug."""
        # Search active phases first
        for phase in self.project.strategic_phases:
            if phase.slug == slug:
                return phase
        
        # Search archived phases if allowed
        if include_archived:
            for phase in self.project.archived_strategic_phases:
                if phase.slug == slug:
                    return phase
        
        raise ValueError(f"Strategic Phase with slug '{slug}' not found.")

    def update_strategic_phase(
        self, slug: str, name: Optional[str] = None, description: Optional[str] = None, status: Optional[ItemStatus] = None
    ) -> Phase:
        """Update a strategic phase's properties."""
        phase = self.get_strategic_phase(slug)
        if name:
            new_slug = slugify(name)
            if new_slug != slug and any(
                p.slug == new_slug for p in self.project.strategic_phases
            ):
                raise ValueError(f"Strategic Phase with slug '{new_slug}' already exists.")
            phase.name = name
            phase.slug = new_slug
        if description is not None:
            phase.description = description
        if status:
            if phase.status == ItemStatus.COMPLETED and status != ItemStatus.COMPLETED:
                phase.completed_at = None
            phase.status = status
        phase.updated_at = datetime.now()
        self.project.updated_at = datetime.now()
        return phase

    # ============================================================================
    # EXECUTION HIERARCHY CREATE OPERATIONS (Objective, Deliverable, Action)
    # ============================================================================

    def add_objective(
        self,
        name: str,
        description: Optional[str] = None,
        linked_strategic_milestone_slug: Optional[str] = None,
    ) -> Objective:
        """Add a new objective to the project, optionally linked to a strategic milestone."""
        slug = slugify(name)

        # Check for duplicate slug within top-level objectives
        if any(o.slug == slug for o in self.project.objectives):
            raise ValueError(f"Objective with slug '{slug}' already exists at project level")

        if linked_strategic_milestone_slug:
            self.get_strategic_milestone(linked_strategic_milestone_slug)
        elif self.project.current_strategic_milestone_slug:
            linked_strategic_milestone_slug = self.project.current_strategic_milestone_slug

        objective = Objective(
            slug=slug,
            name=name,
            description=description,
            status=ItemStatus.PENDING,
            linked_strategic_milestone_slug=linked_strategic_milestone_slug,
        )
        self.project.objectives.append(objective)
        self.project.updated_at = datetime.now()
        return objective

    def add_deliverable(
        self,
        objective_path: str,
        name: str,
        description: Optional[str] = None,
    ) -> Deliverable:
        """Add a new deliverable to an objective."""
        resolved = self.navigator.resolve_path(objective_path)

        if resolved.item_type != "objective":
            raise ValueError(
                f"Path must point to an objective, got {resolved.item_type}"
            )

        objective = resolved.item
        slug = slugify(name)

        if any(d.slug == slug for d in objective.deliverables):
            raise ValueError(f"Deliverable with slug '{slug}' already exists in objective")

        deliverable = Deliverable(
            slug=slug,
            name=name,
            description=description,
            status=ItemStatus.PENDING,
        )
        objective.deliverables.append(deliverable)
        objective.updated_at = datetime.now()
        self.project.updated_at = datetime.now()
        return deliverable

    def add_action(
        self,
        deliverable_path: str,
        name: str,
        description: Optional[str] = None,
    ) -> Action:
        """Add a new action to a deliverable."""
        resolved = self.navigator.resolve_path(deliverable_path)

        if resolved.item_type != "deliverable":
            raise ValueError(
                f"Path must point to a deliverable, got {resolved.item_type}"
            )

        deliverable = resolved.item
        slug = slugify(name)

        if any(a.slug == slug for a in deliverable.actions):
            raise ValueError(f"Action with slug '{slug}' already exists in deliverable")

        action = Action(
            slug=slug,
            name=name,
            description=description,
            status=ItemStatus.PENDING,
        )
        deliverable.actions.append(action)
        deliverable.updated_at = datetime.now()
        self.project.updated_at = datetime.now()
        return action

    # ============================================================================
    # READ OPERATIONS
    # ============================================================================

    def get_item(self, path: str) -> Union[Objective, Deliverable, Action, PrismProject]:
        """Get an item by path."""
        if path == "~":
            return self.project

        resolved = self.navigator.resolve_path(path)

        if not resolved.item:
            raise ValueError(f"No item found at path: {path}")

        return resolved.item

    def list_children(self, path: Optional[str] = None) -> List:
        """List children of an item at path."""
        # This will be handled by the navigator, which needs to be refactored later.
        # For now, it will use the (soon to be updated) Navigator.
        return self.navigator.get_children(path)

    # ============================================================================
    # UPDATE OPERATIONS
    # ============================================================================

    def update_item(
        self,
        path: str,
        name: Optional[str] = None,
        description: Optional[str] = None,
    ) -> Union[Objective, Deliverable, Action]:
        """Update an item's properties."""
        item = self.get_item(path)

        if name is not None:
            new_slug = slugify(name)
            # TODO: Implement slug conflict check for siblings within the new hierarchy
            item.name = name
            item.slug = new_slug

        if description is not None:
            item.description = description

        item.updated_at = datetime.now()
        self.project.updated_at = datetime.now()
        return item

    def move_item(self, from_path: str, to_path: str) -> None:
        """Move an item to a new parent location."""
        # Get source item
        source_resolved = self.navigator.resolve_path(from_path)
        source_item = source_resolved.item
        source_type = source_resolved.item_type

        # Get target parent
        target_resolved = self.navigator.resolve_path(to_path)
        target_item = target_resolved.item
        target_type = target_resolved.item_type

        # Validate move is allowed
        valid_moves = {
            "deliverable": "objective",
            "action": "deliverable",
        }

        if source_type not in valid_moves:
            raise ValueError(f"Cannot move item of type {source_type}")

        if target_type != valid_moves[source_type]:
            raise ValueError(
                f"Cannot move {source_type} to {target_type}. "
                f"Expected {valid_moves[source_type]}"
            )

        # Remove from old parent
        self._remove_from_parent(from_path, source_item, source_type)

        # Add to new parent
        self._add_to_parent(target_item, source_item, source_type)

        source_item.updated_at = datetime.now()
        target_item.updated_at = datetime.now()
        self.project.updated_at = datetime.now()

    def _remove_from_parent(
        self,
        path: str,
        item: Union[Objective, Deliverable, Action],
        item_type: str,
    ) -> None:
        """Remove an item from its parent's list."""
        parent_path = self.navigator._get_parent_path(path)

        if item_type == "objective":
            self.project.objectives.remove(item)
        else:
            parent_resolved = self.navigator.resolve_path(parent_path)
            parent = parent_resolved.item

            if item_type == "deliverable":
                parent.deliverables.remove(item)
            elif item_type == "action":
                parent.actions.remove(item)

    def _add_to_parent(
        self,
        parent: Union[Objective, Deliverable],
        item: Union[Deliverable, Action],
        item_type: str,
    ) -> None:
        """Add an item to a parent's list."""
        if item_type == "deliverable":
            parent.deliverables.append(item)
        elif item_type == "action":
            parent.actions.append(item)

    # ============================================================================
    # DELETE OPERATIONS
    # ============================================================================

    def delete_item(self, path: str) -> None:
        """Delete an item from the project."""
        resolved = self.navigator.resolve_path(path)
        item = resolved.item
        item_type = resolved.item_type

        if not item:
            raise ValueError(f"No item found at path: {path}")

        # Check if item has children
        has_children = False
        if hasattr(item, "deliverables") and item.deliverables:
            has_children = True
        elif hasattr(item, "actions") and item.actions:
            has_children = True

        if has_children:
            raise ValueError(
                f"Cannot delete {item_type} '{item.name}' because it has children. "
                "Delete children first or use --recursive flag."
            )

        # Remove from parent
        self._remove_from_parent(path, item, item_type)
        self.project.updated_at = datetime.now()

    def delete_item_recursive(self, path: str) -> None:
        """Delete an item and all its children recursively."""
        resolved = self.navigator.resolve_path(path)
        item = resolved.item
        item_type = resolved.item_type

        if not item:
            raise ValueError(f"No item found at path: {path}")

        # Remove from parent
        self._remove_from_parent(path, item, item_type)
        self.project.updated_at = datetime.now()

    # ============================================================================
    # SEARCH OPERATIONS
    # ============================================================================

    def search(
        self,
        query: str,
        item_type: Optional[str] = None,
        status: Optional[ItemStatus] = None,
    ) -> List[tuple[str, Union[Objective, Deliverable, Action]]]:
        """
        Search for items matching criteria within the execution hierarchy.

        Returns:
            List of (path, item) tuples
        """
        results = []

        # Search objectives
        for objective in self.project.objectives:
            if self._matches_search(objective, query, "objective", item_type, status):
                results.append((objective.slug, objective))

            # Search deliverables
            for deliverable in objective.deliverables:
                d_path = f"{objective.slug}/{deliverable.slug}"
                if self._matches_search(
                    deliverable, query, "deliverable", item_type, status
                ):
                    results.append((d_path, deliverable))

                # Search actions
                for action in deliverable.actions:
                    a_path = f"{d_path}/{action.slug}"
                    if self._matches_search(action, query, "action", item_type, status):
                        results.append((a_path, action))

        return results

    def _matches_search(
        self,
        item: Union[Objective, Deliverable, Action],
        query: str,
        actual_type: str,
        filter_type: Optional[str],
        filter_status: Optional[ItemStatus],
    ) -> bool:
        """Check if an item matches search criteria."""
        # Type filter
        if filter_type and actual_type != filter_type:
            return False

        # Status filter
        if filter_status and item.status != filter_status:
            return False

        # Query match (case-insensitive, searches name and description)
        query_lower = query.lower()
        name_match = query_lower in item.name.lower()
        desc_match = item.description and query_lower in item.description.lower()

        return name_match or desc_match

    # ============================================================================
    # STATUS MANAGEMENT OPERATIONS
    # ============================================================================

    def start_item(
        self, path: str
    ) -> Union[Objective, Deliverable, Action]:
        """Mark an item as in-progress."""
        item = self.get_item(path)

        if item.status == ItemStatus.COMPLETED:
            raise ValueError(f"Cannot start completed item: {item.name}")

        item.status = ItemStatus.IN_PROGRESS
        item.updated_at = datetime.now()
        self.project.updated_at = datetime.now()
        return item

    def complete_item(
        self, path: str
    ) -> Union[Objective, Deliverable, Action]:
        """Mark an item as completed."""
        item = self.get_item(path)

        # Check if all children are completed (if it has children)
        incomplete_children = self._get_incomplete_children(item)
        if incomplete_children:
            child_names = [c.name for c in incomplete_children[:3]]
            msg = f"Cannot complete '{item.name}' - it has {len(incomplete_children)} incomplete children"
            if len(incomplete_children) <= 3:
                msg += f": {', '.join(child_names)}"
            else:
                msg += f" (showing first 3): {', '.join(child_names)}"
            raise ValueError(msg)

        item.status = ItemStatus.COMPLETED
        item.updated_at = datetime.now()
        self.project.updated_at = datetime.now()
        return item

    def block_item(
        self, path: str, reason: Optional[str] = None
    ) -> Union[Objective, Deliverable, Action]:
        """Mark an item as blocked with an optional reason."""
        item = self.get_item(path)

        if item.status == ItemStatus.COMPLETED:
            raise ValueError(f"Cannot block completed item: {item.name}")

        item.status = ItemStatus.BLOCKED

        # Only Deliverable and Action have blocked_reason field
        if hasattr(item, "blocked_reason"):
            item.blocked_reason = reason

        item.updated_at = datetime.now()
        self.project.updated_at = datetime.now()
        return item

    def unblock_item(
        self, path: str
    ) -> Union[Objective, Deliverable, Action]:
        """Unblock an item (set back to pending)."""
        item = self.get_item(path)

        if item.status != ItemStatus.BLOCKED:
            raise ValueError(f"Item is not blocked: {item.name}")

        item.status = ItemStatus.PENDING

        # Clear blocked reason if it exists
        if hasattr(item, "blocked_reason"):
            item.blocked_reason = None

        item.updated_at = datetime.now()
        self.project.updated_at = datetime.now()
        return item

    def _get_incomplete_children(
        self, item: Union[Objective, Deliverable, Action]
    ) -> List[Union[Objective, Deliverable, Action]]:
        """Get all incomplete children of an item."""
        incomplete = []

        if hasattr(item, "deliverables"):
            incomplete.extend(
                [d for d in item.deliverables if d.status != ItemStatus.COMPLETED]
            )
        elif hasattr(item, "actions"):
            incomplete.extend(
                [a for a in item.actions if a.status != ItemStatus.COMPLETED]
            )

        return incomplete

    def get_status_summary(self, path: Optional[str] = None, current_objective: bool = False, current_deliverable: bool = False) -> dict:
        """
        Get status summary with completion statistics for the execution hierarchy.

        Returns:
            Dictionary with status counts and percentages, plus current strategic phase and milestone info.
        """
        summary = {}

        # Add current strategic phase and milestone information
        current_phase_slug = self.project.current_strategic_phase_slug
        current_milestone_slug = self.project.current_strategic_milestone_slug

        current_phase_info = {"name": None, "description": None, "status": None}
        if current_phase_slug:
            try:
                phase = self.get_strategic_phase(current_phase_slug)
                current_phase_info = {
                    "name": phase.name,
                    "description": phase.description,
                    "status": phase.status.value,
                    "completed_at": phase.completed_at.isoformat() if phase.completed_at else None,
                }
            except ValueError:
                pass # Phase not found, already archived or deleted

        current_milestone_info = {"name": None, "description": None, "status": None}
        if current_milestone_slug:
            try:
                milestone = self.get_strategic_milestone(current_milestone_slug)
                current_milestone_info = {
                    "name": milestone.name,
                    "description": milestone.description,
                    "status": milestone.status.value,
                    "completed_at": milestone.completed_at.isoformat() if milestone.completed_at else None,
                }
            except ValueError:
                pass # Milestone not found, already archived or deleted
        
        summary["current_phase"] = current_phase_info
        summary["current_milestone"] = current_milestone_info

        # Add archived strategic phases and milestones
        archived_phases = []
        for phase in self.project.archived_strategic_phases:
            archived_phases.append({
                "name": phase.name,
                "description": phase.description,
                "status": phase.status.value,
                "completed_at": phase.completed_at.isoformat() if phase.completed_at else None,
                "completed_milestones_slugs": phase.completed_milestones_slugs,
                "slug": phase.slug,
            })
        summary["archived_phases"] = archived_phases

        archived_milestones = []
        for milestone in self.project.archived_strategic_milestones:
            archived_milestones.append({
                "name": milestone.name,
                "description": milestone.description,
                "status": milestone.status.value,
                "completed_at": milestone.completed_at.isoformat() if milestone.completed_at else None,
                "completed_objectives_slugs": milestone.completed_objectives_slugs,
                "slug": milestone.slug,
            })
        summary["archived_milestones"] = archived_milestones

        children_for_summary = []

        if current_objective:
            current_path = self.project.navigation.current_path
            resolved_path = self.navigator.resolve_path(current_path)
            if resolved_path.item_type == 'objective':
                children_for_summary = [resolved_path.item]
            elif resolved_path.item_type == 'deliverable':
                parent_objective_path = resolved_path.parent_path
                children_for_summary = [self.get_item(parent_objective_path)] if parent_objective_path != "~" else []
            elif resolved_path.item_type == 'action':
                grandparent_objective_path = self.navigator._get_parent_path(resolved_path.parent_path)
                children_for_summary = [self.get_item(grandparent_objective_path)] if grandparent_objective_path != "~" else []
            else:
                children_for_summary = [] 
        elif current_deliverable:
            current_path = self.project.navigation.current_path
            resolved_path = self.navigator.resolve_path(current_path)
            if resolved_path.item_type == 'deliverable':
                deliverable = resolved_path.item
                temp_objective = Objective(slug="temp", name="temp", status=ItemStatus.PENDING) # Use a temp objective to hold the deliverable
                temp_objective.deliverables.append(deliverable)
                children_for_summary = temp_objective.deliverables # The deliverable is now treated as a 'child' for summary calculation
            elif resolved_path.item_type == 'action':
                parent_deliverable_path = resolved_path.parent_path
                children_for_summary = [self.get_item(parent_deliverable_path)]
            else:
                children_for_summary = []
        elif path:
            item = self.get_item(path)

            if hasattr(item, "deliverables"):
                children_for_summary = item.deliverables
            elif hasattr(item, "actions"):
                children_for_summary = item.actions
            else:
                # If path points to an action, its summary should be just itself
                children_for_summary = [item]
        else:
            # Summary for entire project, looking at top-level objectives
            children_for_summary = self.project.objectives

        # Count statuses
        status_counts = {
            ItemStatus.PENDING: 0,
            ItemStatus.IN_PROGRESS: 0,
            ItemStatus.COMPLETED: 0,
            ItemStatus.BLOCKED: 0,
        }

        # Need to iterate through all children and their descendants to get correct summary
        all_items_in_view = []
        for item in children_for_summary:
            all_items_in_view.extend(self._get_descendants(item))
            all_items_in_view.append(item) # Include the item itself

        for item in all_items_in_view:
            status_counts[item.status] += 1

        total = len(all_items_in_view)

        if total == 0:
            summary.update({
                "total": 0,
                "pending": 0,
                "in_progress": 0,
                "completed": 0,
                "blocked": 0,
                "completion_percentage": 0.0,
            })
            return summary

        summary.update({
            "total": total,
            "pending": status_counts[ItemStatus.PENDING],
            "in_progress": status_counts[ItemStatus.IN_PROGRESS],
            "completed": status_counts[ItemStatus.COMPLETED],
            "blocked": status_counts[ItemStatus.BLOCKED],
            "completion_percentage": (status_counts[ItemStatus.COMPLETED] / total)
            * 100,
        })
        return summary

    def _get_descendants(self, item: Union[Objective, Deliverable, Action]) -> List[Union[Objective, Deliverable, Action]]:
        """Recursively get all descendants of an item."""
        descendants = []
        if hasattr(item, "deliverables"):
            for deliverable in item.deliverables:
                descendants.append(deliverable)
                descendants.extend(self._get_descendants(deliverable))
        if hasattr(item, "actions"):
            for action in item.actions:
                descendants.append(action)
                descendants.extend(self._get_descendants(action))
        return descendants

    def get_path_with_indicators(self) -> str:
        """Get the current navigation path with status indicators."""
        path = self.project.navigation.current_path
        if not path or path == "~":
            return "~"

        segments = path.split("/")
        indicator_path = []
        current_path_so_far = []

        for segment in segments:
            current_path_so_far.append(segment)
            item_path = "/".join(current_path_so_far)
            try:
                item = self.get_item(item_path)
                status_char = item.status.value[0].lower()
                indicator_path.append(f"({status_char}) {segment}")
            except ValueError:
                indicator_path.append(f"(?) {segment}")  # Should not happen

        return " / ".join(indicator_path)

    def get_execution_hierarchy_tree(self, objective_slugs: Optional[List[str]] = None, current_objective: bool = False, current_deliverable: bool = False) -> List[dict]:
        """
        Generates a hierarchical tree structure of objectives, deliverables, and actions.
        If objective_slugs is provided, generates the tree only for those objectives.

        Returns:
            A list of dictionaries, each representing an objective with its nested
            deliverables and actions.
        """
        tree = []
        target_objectives = self.project.objectives

        if current_objective:
            current_path = self.project.navigation.current_path
            resolved_path = self.navigator.resolve_path(current_path)
            if resolved_path.item_type == 'objective':
                target_objectives = [resolved_path.item]
            elif resolved_path.item_type == 'deliverable':
                parent_objective_path = resolved_path.parent_path
                target_objectives = [self.get_item(parent_objective_path)]
            elif resolved_path.item_type == 'action':
                grandparent_objective_path = self.navigator._get_parent_path(resolved_path.parent_path)
                target_objectives = [self.get_item(grandparent_objective_path)]
            else:
                return [] # No relevant item found at current path for objective view
        elif current_deliverable:
            current_path = self.project.navigation.current_path
            resolved_path = self.navigator.resolve_path(current_path)
            if resolved_path.item_type == 'deliverable':
                parent_objective_path = resolved_path.parent_path
                parent_objective = self.get_item(parent_objective_path)
                
                obj_node = {
                    "name": parent_objective.name,
                    "slug": parent_objective.slug,
                    "status": parent_objective.status.value,
                    "type": "objective",
                    "children": []
                }

                deliverable = resolved_path.item
                del_node = {
                    "name": deliverable.name,
                    "slug": deliverable.slug,
                    "status": deliverable.status.value,
                    "type": "deliverable",
                    "children": []
                }
                for action in deliverable.actions:
                    act_node = {
                        "name": action.name,
                        "slug": action.slug,
                        "status": action.status.value,
                        "type": "action"
                    }
                    del_node["children"].append(act_node)
                obj_node["children"].append(del_node)
                return [obj_node]
            elif resolved_path.item_type == 'action':
                parent_deliverable_path = resolved_path.parent_path
                parent_deliverable = self.get_item(parent_deliverable_path)
                parent_objective_path = self.navigator._get_parent_path(parent_deliverable_path)
                parent_objective = self.get_item(parent_objective_path)

                obj_node = {
                    "name": parent_objective.name,
                    "slug": parent_objective.slug,
                    "status": parent_objective.status.value,
                    "type": "objective",
                    "children": []
                }

                del_node = {
                    "name": parent_deliverable.name,
                    "slug": parent_deliverable.slug,
                    "status": parent_deliverable.status.value,
                    "type": "deliverable",
                    "children": []
                }
                for action in parent_deliverable.actions:
                    act_node = {
                        "name": action.name,
                        "slug": action.slug,
                        "status": action.status.value,
                        "type": "action"
                    }
                    del_node["children"].append(act_node)
                obj_node["children"].append(del_node)
                return [obj_node]

            else:
                return [] # No relevant item found at current path for deliverable view
        elif objective_slugs:
            target_objectives = [obj for obj in self.project.objectives if obj.slug in objective_slugs]
        
        for objective in target_objectives:
            obj_node = {
                "name": objective.name,
                "slug": objective.slug,
                "status": objective.status.value,
                "type": "objective",
                "children": []
            }
            for deliverable in objective.deliverables:
                del_node = {
                    "name": deliverable.name,
                    "slug": deliverable.slug,
                    "status": deliverable.status.value,
                    "type": "deliverable",
                    "children": []
                }
                for action in deliverable.actions:
                    act_node = {
                        "name": action.name,
                        "slug": action.slug,
                        "status": action.status.value,
                        "type": "action"
                    }
                    del_node["children"].append(act_node)
                obj_node["children"].append(del_node)
            tree.append(obj_node)
        return tree

    def get_all_incomplete(
        self, item_type: Optional[str] = None
    ) -> List[tuple[str, Union[Objective, Deliverable, Action]]]:
        """
        Get all incomplete items in the execution hierarchy of the project.

        Args:
            item_type: Optional filter by type

        Returns:
            List of (path, item) tuples
        """
        results = []

        for objective in self.project.objectives:
            if objective.status != ItemStatus.COMPLETED:
                if not item_type or item_type == "objective":
                    results.append((objective.slug, objective))

            for deliverable in objective.deliverables:
                d_path = f"{objective.slug}/{deliverable.slug}"
                if deliverable.status != ItemStatus.COMPLETED:
                    if not item_type or item_type == "deliverable":
                        results.append((d_path, deliverable))

                for action in deliverable.actions:
                    a_path = f"{d_path}/{action.slug}"
                    if action.status != ItemStatus.COMPLETED:
                        if not item_type or item_type == "action":
                            results.append((a_path, action))

        return results

    def get_blocked_items(
        self,
    ) -> List[tuple[str, Union[Objective, Deliverable, Action]]]:
        """Get all blocked items in the execution hierarchy of the project."""
        results = []

        for objective in self.project.objectives:
            if objective.status == ItemStatus.BLOCKED:
                results.append((objective.slug, objective))

            for deliverable in objective.deliverables:
                d_path = f"{objective.slug}/{deliverable.slug}"
                if deliverable.status == ItemStatus.BLOCKED:
                    results.append((d_path, deliverable))

                for action in deliverable.actions:
                    a_path = f"{d_path}/{action.slug}"
                    if action.status == ItemStatus.BLOCKED:
                        results.append((a_path, action))

        return results