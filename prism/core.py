"""Core business logic for project management operations."""

import uuid
from datetime import datetime
from typing import List, Optional, Union

from prism.models import (
    Block,
    ItemStatus,
    Milestone,
    Orphan,
    Phase,
    PrismProject,
    SubTask,
    Task,
)
from prism.navigation import Navigator, ResolvedPath
from prism.utils import slugify


class PrismCore:
    """Core operations for managing the project hierarchy."""

    def __init__(self, project: PrismProject):
        self.project = project
        self.navigator = Navigator(project)

    # ============================================================================
    # CREATE OPERATIONS
    # ============================================================================

    def add_phase(
        self,
        name: str,
        description: Optional[str] = None,
    ) -> Phase:
        """Add a new phase to the project."""
        slug = slugify(name)

        # Check for duplicate slug
        if any(p.slug == slug for p in self.project.phases):
            raise ValueError(f"Phase with slug '{slug}' already exists")

        phase = Phase(
            slug=slug,
            name=name,
            description=description,
            status=ItemStatus.PENDING,
            milestones=[],
        )

        self.project.phases.append(phase)
        self.project.updated_at = datetime.now()
        return phase

    def add_milestone(
        self,
        phase_path: str,
        name: str,
        description: Optional[str] = None,
    ) -> Milestone:
        """Add a new milestone to a phase."""
        resolved = self.navigator.resolve_path(phase_path)

        if resolved.item_type != "phase":
            raise ValueError(f"Path must point to a phase, got {resolved.item_type}")

        phase = resolved.item
        slug = slugify(name)

        # Check for duplicate slug within phase
        if any(m.slug == slug for m in phase.milestones):
            raise ValueError(f"Milestone with slug '{slug}' already exists in phase")

        milestone = Milestone(
            slug=slug,
            name=name,
            description=description,
            status=ItemStatus.PENDING,
            blocks=[],
        )

        phase.milestones.append(milestone)
        phase.updated_at = datetime.now()
        self.project.updated_at = datetime.now()
        return milestone

    def add_block(
        self,
        milestone_path: str,
        name: str,
        description: Optional[str] = None,
    ) -> Block:
        """Add a new block to a milestone."""
        resolved = self.navigator.resolve_path(milestone_path)

        if resolved.item_type != "milestone":
            raise ValueError(
                f"Path must point to a milestone, got {resolved.item_type}"
            )

        milestone = resolved.item
        slug = slugify(name)

        # Check for duplicate slug within milestone
        if any(b.slug == slug for b in milestone.blocks):
            raise ValueError(f"Block with slug '{slug}' already exists in milestone")

        block = Block(
            slug=slug,
            name=name,
            description=description,
            status=ItemStatus.PENDING,
            tasks=[],
        )

        milestone.blocks.append(block)
        milestone.updated_at = datetime.now()
        self.project.updated_at = datetime.now()
        return block

    def add_task(
        self,
        block_path: str,
        name: str,
        description: Optional[str] = None,
    ) -> Task:
        """Add a new task to a block."""
        resolved = self.navigator.resolve_path(block_path)

        if resolved.item_type != "block":
            raise ValueError(f"Path must point to a block, got {resolved.item_type}")

        block = resolved.item
        slug = slugify(name)

        # Check for duplicate slug within block
        if any(t.slug == slug for t in block.tasks):
            raise ValueError(f"Task with slug '{slug}' already exists in block")

        task = Task(
            slug=slug,
            name=name,
            description=description,
            status=ItemStatus.PENDING,
            subtasks=[],
            blocked_reason=None,
        )

        block.tasks.append(task)
        block.updated_at = datetime.now()
        self.project.updated_at = datetime.now()
        return task

    def add_subtask(
        self,
        task_path: str,
        name: str,
        description: Optional[str] = None,
    ) -> SubTask:
        """Add a new subtask to a task."""
        resolved = self.navigator.resolve_path(task_path)

        if resolved.item_type != "task":
            raise ValueError(f"Path must point to a task, got {resolved.item_type}")

        task = resolved.item
        slug = slugify(name)

        # Check for duplicate slug within task
        if any(s.slug == slug for s in task.subtasks):
            raise ValueError(f"Subtask with slug '{slug}' already exists in task")

        subtask = SubTask(
            slug=slug,
            name=name,
            description=description,
            status=ItemStatus.PENDING,
        )

        task.subtasks.append(subtask)
        task.updated_at = datetime.now()
        self.project.updated_at = datetime.now()
        return subtask

    # ============================================================================
    # READ OPERATIONS
    # ============================================================================

    def get_item(self, path: str) -> Union[Phase, Milestone, Block, Task, SubTask]:
        """Get an item by path."""
        resolved = self.navigator.resolve_path(path)

        if not resolved.item:
            raise ValueError(f"No item found at path: {path}")

        return resolved.item

    def list_children(self, path: Optional[str] = None) -> List:
        """List children of an item at path."""
        return self.navigator.get_children(path)

    # ============================================================================
    # UPDATE OPERATIONS
    # ============================================================================

    def update_item(
        self,
        path: str,
        name: Optional[str] = None,
        description: Optional[str] = None,
    ) -> Union[Phase, Milestone, Block, Task, SubTask]:
        """Update an item's properties."""
        item = self.get_item(path)

        if name is not None:
            new_slug = slugify(name)
            # TODO: Check for slug conflicts with siblings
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
            "milestone": "phase",
            "block": "milestone",
            "task": "block",
            "subtask": "task",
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
        item: Union[Phase, Milestone, Block, Task, SubTask],
        item_type: str,
    ) -> None:
        """Remove an item from its parent's list."""
        parent_path = self.navigator._get_parent_path(path)

        if item_type == "phase":
            self.project.phases.remove(item)
        else:
            parent_resolved = self.navigator.resolve_path(parent_path)
            parent = parent_resolved.item

            if item_type == "milestone":
                parent.milestones.remove(item)
            elif item_type == "block":
                parent.blocks.remove(item)
            elif item_type == "task":
                parent.tasks.remove(item)
            elif item_type == "subtask":
                parent.subtasks.remove(item)

    def _add_to_parent(
        self,
        parent: Union[Phase, Milestone, Block, Task],
        item: Union[Milestone, Block, Task, SubTask],
        item_type: str,
    ) -> None:
        """Add an item to a parent's list."""
        if item_type == "milestone":
            parent.milestones.append(item)
        elif item_type == "block":
            parent.blocks.append(item)
        elif item_type == "task":
            parent.tasks.append(item)
        elif item_type == "subtask":
            parent.subtasks.append(item)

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
        if hasattr(item, "milestones") and item.milestones:
            has_children = True
        elif hasattr(item, "blocks") and item.blocks:
            has_children = True
        elif hasattr(item, "tasks") and item.tasks:
            has_children = True
        elif hasattr(item, "subtasks") and item.subtasks:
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
    ) -> List[tuple[str, Union[Phase, Milestone, Block, Task, SubTask]]]:
        """
        Search for items matching criteria.

        Returns:
            List of (path, item) tuples
        """
        results = []

        # Search phases
        for phase in self.project.phases:
            if self._matches_search(phase, query, "phase", item_type, status):
                results.append((phase.slug, phase))

            # Search milestones
            for milestone in phase.milestones:
                m_path = f"{phase.slug}/{milestone.slug}"
                if self._matches_search(
                    milestone, query, "milestone", item_type, status
                ):
                    results.append((m_path, milestone))

                # Search blocks
                for block in milestone.blocks:
                    b_path = f"{m_path}/{block.slug}"
                    if self._matches_search(block, query, "block", item_type, status):
                        results.append((b_path, block))

                    # Search tasks
                    for task in block.tasks:
                        t_path = f"{b_path}/{task.slug}"
                        if self._matches_search(task, query, "task", item_type, status):
                            results.append((t_path, task))

                        # Search subtasks
                        for subtask in task.subtasks:
                            s_path = f"{t_path}/{subtask.slug}"
                            if self._matches_search(
                                subtask, query, "subtask", item_type, status
                            ):
                                results.append((s_path, subtask))

        return results

    def _matches_search(
        self,
        item: Union[Phase, Milestone, Block, Task, SubTask],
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

    def start_item(self, path: str) -> Union[Phase, Milestone, Block, Task, SubTask]:
        """Mark an item as in-progress."""
        item = self.get_item(path)

        if item.status == ItemStatus.COMPLETED:
            raise ValueError(f"Cannot start completed item: {item.name}")

        item.status = ItemStatus.IN_PROGRESS
        item.updated_at = datetime.now()
        self.project.updated_at = datetime.now()
        return item

    def complete_item(self, path: str) -> Union[Phase, Milestone, Block, Task, SubTask]:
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
    ) -> Union[Phase, Milestone, Block, Task, SubTask]:
        """Mark an item as blocked with an optional reason."""
        item = self.get_item(path)

        if item.status == ItemStatus.COMPLETED:
            raise ValueError(f"Cannot block completed item: {item.name}")

        item.status = ItemStatus.BLOCKED

        # Only tasks have blocked_reason field
        if hasattr(item, "blocked_reason"):
            item.blocked_reason = reason

        item.updated_at = datetime.now()
        self.project.updated_at = datetime.now()
        return item

    def unblock_item(self, path: str) -> Union[Phase, Milestone, Block, Task, SubTask]:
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
        self, item: Union[Phase, Milestone, Block, Task, SubTask]
    ) -> List[Union[Phase, Milestone, Block, Task, SubTask]]:
        """Get all incomplete children of an item."""
        incomplete = []

        if hasattr(item, "milestones"):
            incomplete.extend(
                [m for m in item.milestones if m.status != ItemStatus.COMPLETED]
            )
        elif hasattr(item, "blocks"):
            incomplete.extend(
                [b for b in item.blocks if b.status != ItemStatus.COMPLETED]
            )
        elif hasattr(item, "tasks"):
            incomplete.extend(
                [t for t in item.tasks if t.status != ItemStatus.COMPLETED]
            )
        elif hasattr(item, "subtasks"):
            incomplete.extend(
                [s for s in item.subtasks if s.status != ItemStatus.COMPLETED]
            )

        return incomplete

    def get_status_summary(self, path: Optional[str] = None) -> dict:
        """
        Get status summary with completion statistics.

        Returns:
            Dictionary with status counts and percentages
        """
        if path:
            item = self.get_item(path)
            children = []

            if hasattr(item, "milestones"):
                children = item.milestones
            elif hasattr(item, "blocks"):
                children = item.blocks
            elif hasattr(item, "tasks"):
                children = item.tasks
            elif hasattr(item, "subtasks"):
                children = item.subtasks
        else:
            # Summary for entire project
            children = self.project.phases

        # Count statuses
        status_counts = {
            ItemStatus.PENDING: 0,
            ItemStatus.IN_PROGRESS: 0,
            ItemStatus.COMPLETED: 0,
            ItemStatus.BLOCKED: 0,
        }

        for child in children:
            status_counts[child.status] += 1

        total = len(children)

        if total == 0:
            return {
                "total": 0,
                "pending": 0,
                "in_progress": 0,
                "completed": 0,
                "blocked": 0,
                "completion_percentage": 0.0,
            }

        return {
            "total": total,
            "pending": status_counts[ItemStatus.PENDING],
            "in_progress": status_counts[ItemStatus.IN_PROGRESS],
            "completed": status_counts[ItemStatus.COMPLETED],
            "blocked": status_counts[ItemStatus.BLOCKED],
            "completion_percentage": (status_counts[ItemStatus.COMPLETED] / total)
            * 100,
        }

    def get_all_incomplete(
        self, item_type: Optional[str] = None
    ) -> List[tuple[str, Union[Phase, Milestone, Block, Task, SubTask]]]:
        """
        Get all incomplete items in the project.

        Args:
            item_type: Optional filter by type

        Returns:
            List of (path, item) tuples
        """
        results = []

        for phase in self.project.phases:
            if phase.status != ItemStatus.COMPLETED:
                if not item_type or item_type == "phase":
                    results.append((phase.slug, phase))

            for milestone in phase.milestones:
                m_path = f"{phase.slug}/{milestone.slug}"
                if milestone.status != ItemStatus.COMPLETED:
                    if not item_type or item_type == "milestone":
                        results.append((m_path, milestone))

                for block in milestone.blocks:
                    b_path = f"{m_path}/{block.slug}"
                    if block.status != ItemStatus.COMPLETED:
                        if not item_type or item_type == "block":
                            results.append((b_path, block))

                    for task in block.tasks:
                        t_path = f"{b_path}/{task.slug}"
                        if task.status != ItemStatus.COMPLETED:
                            if not item_type or item_type == "task":
                                results.append((t_path, task))

                        for subtask in task.subtasks:
                            s_path = f"{t_path}/{subtask.slug}"
                            if subtask.status != ItemStatus.COMPLETED:
                                if not item_type or item_type == "subtask":
                                    results.append((s_path, subtask))

        return results

    def get_blocked_items(
        self,
    ) -> List[tuple[str, Union[Phase, Milestone, Block, Task, SubTask]]]:
        """Get all blocked items in the project."""
        results = []

        for phase in self.project.phases:
            if phase.status == ItemStatus.BLOCKED:
                results.append((phase.slug, phase))

            for milestone in phase.milestones:
                m_path = f"{phase.slug}/{milestone.slug}"
                if milestone.status == ItemStatus.BLOCKED:
                    results.append((m_path, milestone))

                for block in milestone.blocks:
                    b_path = f"{m_path}/{block.slug}"
                    if block.status == ItemStatus.BLOCKED:
                        results.append((b_path, block))

                    for task in block.tasks:
                        t_path = f"{b_path}/{task.slug}"
                        if task.status == ItemStatus.BLOCKED:
                            results.append((t_path, task))

                        for subtask in task.subtasks:
                            s_path = f"{t_path}/{subtask.slug}"
                            if subtask.status == ItemStatus.BLOCKED:
                                results.append((s_path, subtask))

        return results

    # ============================================================================
    # ORPHAN MANAGEMENT OPERATIONS
    # ============================================================================

    def add_orphan(
        self,
        name: str,
        description: Optional[str] = None,
    ) -> Task:
        """
        Create a new orphan task idea.

        Orphans are unparented tasks that can be fostered into the tree later.

        Args:
            name: Orphan name
            description: Optional description

        Returns:
            The created orphan Task
        """
        slug = slugify(name)

        # Check for duplicate slug in orphans
        if any(o.slug == slug for o in self.project.orphans):
            raise ValueError(f"Orphan with slug '{slug}' already exists")

        orphan = Task(
            slug=slug,
            name=name,
            description=description,
            status=ItemStatus.PENDING,
            subtasks=[],
            blocked_reason=None,
        )

        self.project.orphans.append(orphan)
        self.project.updated_at = datetime.now()
        return orphan

    def list_orphans(self) -> List[Task]:
        """
        List all orphan tasks.

        Returns:
            List of orphan tasks
        """
        return self.project.orphans

    def get_orphan(self, slug: str) -> Task:
        """
        Get an orphan by slug.

        Args:
            slug: The orphan's slug

        Returns:
            The orphan task

        Raises:
            ValueError: If orphan not found
        """
        for orphan in self.project.orphans:
            if orphan.slug == slug:
                return orphan

        raise ValueError(f"Orphan not found: {slug}")

    def update_orphan(
        self,
        slug: str,
        name: Optional[str] = None,
        description: Optional[str] = None,
    ) -> Task:
        """
        Update an orphan's properties.

        Args:
            slug: The orphan's slug
            name: New name
            description: New description

        Returns:
            The updated orphan
        """
        orphan = self.get_orphan(slug)

        if name is not None:
            new_slug = slugify(name)
            # Check for conflicts
            if new_slug != slug and any(
                o.slug == new_slug for o in self.project.orphans
            ):
                raise ValueError(f"Orphan with slug '{new_slug}' already exists")
            orphan.name = name
            orphan.slug = new_slug

        if description is not None:
            orphan.description = description

        orphan.updated_at = datetime.now()
        self.project.updated_at = datetime.now()
        return orphan

    def delete_orphan(self, slug: str) -> None:
        """
        Delete an orphan.

        Args:
            slug: The orphan's slug

        Raises:
            ValueError: If orphan not found
        """
        orphan = self.get_orphan(slug)
        self.project.orphans.remove(orphan)
        self.project.updated_at = datetime.now()

    def foster_orphan(
        self,
        orphan_slug: str,
        parent_path: str,
        new_slug: Optional[str] = None,
    ) -> Task:
        """
        Adopt an orphan into the project tree.

        Moves the orphan from the orphans list into a block as a task.

        Args:
            orphan_slug: Slug of the orphan to foster
            parent_path: Path to the parent block
            new_slug: Optional new slug for the fostered task

        Returns:
            The fostered task (now part of the tree)

        Raises:
            ValueError: If orphan not found or parent is not a block
        """
        # Get the orphan
        orphan = self.get_orphan(orphan_slug)

        # Validate parent is a block
        resolved = self.navigator.resolve_path(parent_path)
        if resolved.item_type != "block":
            raise ValueError(
                f"Orphans can only be fostered into blocks, got {resolved.item_type}"
            )

        block = resolved.item

        # Determine the slug for the fostered task
        target_slug = new_slug if new_slug else orphan.slug
        if new_slug:
            target_slug = slugify(new_slug)

        # Check for slug conflicts in target block
        if any(t.slug == target_slug for t in block.tasks):
            raise ValueError(f"Task with slug '{target_slug}' already exists in block")

        # Update orphan's slug if needed
        if target_slug != orphan.slug:
            orphan.slug = target_slug

        # Remove from orphans list
        self.project.orphans.remove(orphan)

        # Add to block's tasks
        block.tasks.append(orphan)

        # Update timestamps
        orphan.updated_at = datetime.now()
        block.updated_at = datetime.now()
        self.project.updated_at = datetime.now()

        return orphan

    def orphan_task(self, task_path: str) -> Task:
        """
        Convert an existing task in the tree into an orphan.

        This is the reverse of fostering - removes a task from its block
        and adds it to the orphans list.

        Args:
            task_path: Path to the task to orphan

        Returns:
            The orphaned task

        Raises:
            ValueError: If path doesn't point to a task or task has subtasks
        """
        resolved = self.navigator.resolve_path(task_path)

        if resolved.item_type != "task":
            raise ValueError(f"Can only orphan tasks, got {resolved.item_type}")

        task = resolved.item

        # Don't allow orphaning tasks with subtasks
        if task.subtasks:
            raise ValueError(
                f"Cannot orphan task '{task.name}' because it has {len(task.subtasks)} subtasks. "
                "Delete or move subtasks first."
            )

        # Check for slug conflicts in orphans
        if any(o.slug == task.slug for o in self.project.orphans):
            # Generate a unique slug
            base_slug = task.slug
            counter = 1
            while any(o.slug == f"{base_slug}-{counter}" for o in self.project.orphans):
                counter += 1
            task.slug = f"{base_slug}-{counter}"

        # Remove from parent block
        parent_path = resolved.parent_path
        parent_resolved = self.navigator.resolve_path(parent_path)
        parent_block = parent_resolved.item
        parent_block.tasks.remove(task)

        # Add to orphans
        self.project.orphans.append(task)

        # Update timestamps
        task.updated_at = datetime.now()
        parent_block.updated_at = datetime.now()
        self.project.updated_at = datetime.now()

        return task

    def search_orphans(self, query: str) -> List[Task]:
        """
        Search orphans by name or description.

        Args:
            query: Search query

        Returns:
            List of matching orphans
        """
        query_lower = query.lower()
        results = []

        for orphan in self.project.orphans:
            name_match = query_lower in orphan.name.lower()
            desc_match = (
                orphan.description and query_lower in orphan.description.lower()
            )

            if name_match or desc_match:
                results.append(orphan)

        return results
