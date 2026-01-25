"""CLI command definitions using Click."""

from pathlib import Path
from typing import Optional

import click

from prism.core import PrismCore
from prism.models import ItemStatus, Phase, Milestone, Objective, Deliverable, Action
from prism.storage import ProjectNotFoundError, StorageError, StorageManager


# ============================================================================
# HELPER FUNCTIONS
# ============================================================================


def get_storage() -> StorageManager:
    """Get storage manager instance."""
    return StorageManager()

def load_project_and_core() -> tuple[StorageManager, PrismCore]:
    """Load project and return storage manager and core instance."""
    storage = get_storage()
    try:
        project = storage.load_project()
        core = PrismCore(project)
        return storage, core
    except ProjectNotFoundError:
        click.echo("Error: No project found. Initialize with 'prsm init <name>'")
        raise click.Abort()
    except StorageError as e:
        click.echo(f"Error loading project: {e}")
        raise click.Abort()

def save_project(storage: StorageManager, core: PrismCore) -> None:
    """Save project to disk."""
    try:
        storage.save_project(core.project)
    except StorageError as e:
        click.echo(f"Error saving project: {e}")
        raise click.Abort()


# ============================================================================
# MAIN CLI GROUP
# ============================================================================


@click.group()
@click.version_option(version="0.1.0", prog_name="prsm")
@click.pass_context
def cli(ctx: click.Context) -> None:
    """Prism - Hierarchical project management for developers."""
    ctx.ensure_object(dict)


# ============================================================================
# PROJECT MANAGEMENT COMMANDS
# ============================================================================


@cli.command()
@click.argument("project_name")
@click.option("--description", "-d", help="Project description")
def init(project_name: str, description: Optional[str]) -> None:
    """Initialize a new Prism project."""
    storage = get_storage()

    try:
        project = storage.init_project(project_name, description)
        click.echo(f"Initialized project '{project.name}' in .prism/")
        click.echo(f"Project file: {storage.get_project_file_path()}")
    except StorageError as e:
        click.echo(f"Error: {e}")
        raise click.Abort()


@cli.command()
@click.pass_context
def info(ctx: click.Context) -> None:
    """Show current project information."""
    storage, core = load_project_and_core()

    project = core.project

    click.echo(f"\nProject: {project.name}")
    if project.description:
        click.echo(f"Description: {project.description}")
    click.echo(f"Current path: {project.navigation.current_path or '~'}")

    click.echo(f"\nProject Status:")
    click.echo(f"  Overall Project Status: {project.project_status.value}")
    if project.current_strategic_phase_slug:
        click.echo(f"  Current Strategic Phase: {project.current_strategic_phase_slug}")
    if project.current_strategic_milestone_slug:
        click.echo(f"  Current Strategic Milestone: {project.current_strategic_milestone_slug}")


# ============================================================================
# STRATEGIC PLANNING COMMANDS
# ============================================================================


@cli.group()
def project() -> None:
    """Manage project-level strategic phases and milestones."""
    pass


@project.command("add-strategic-phase")
@click.option("--name", "-n", required=True, help="Name of the strategic phase")
@click.option("--description", "-d", help="Strategic phase description")
@click.pass_context
def add_strategic_phase(
    ctx: click.Context, name: str, description: Optional[str]
) -> None:
    """Add a new strategic phase to the project."""
    storage, core = load_project_and_core()

    try:
        phase = core.add_strategic_phase(name, description)
        save_project(storage, core)
        click.echo(f"Added strategic phase: {phase.slug}")
    except ValueError as e:
        click.echo(f"Error: {e}")
        raise click.Abort()


@project.command("get-strategic-phase")
@click.argument("slug")
@click.pass_context
def get_strategic_phase(ctx: click.Context, slug: str) -> None:
    """Show details of a strategic phase."""
    storage, core = load_project_and_core()

    try:
        phase = core.get_strategic_phase(slug)
        click.echo(f"\nStrategic Phase: {phase.name}")
        click.echo(f"Slug: {phase.slug}")
        if phase.description:
            click.echo(f"Description: {phase.description}")
        click.echo(f"Status: {phase.status.value}")
        click.echo(f"Created: {phase.created_at}")
        click.echo(f"Updated: {phase.updated_at}")
    except ValueError as e:
        click.echo(f"Error: {e}")
        raise click.Abort()


@project.command("update-strategic-phase")
@click.argument("slug")
@click.option("--name", "-n", help="New name for the strategic phase")
@click.option("--description", "-d", help="New description for the strategic phase")
@click.pass_context
def update_strategic_phase(
    ctx: click.Context,
    slug: str,
    name: Optional[str],
    description: Optional[str],
) -> None:
    """Update a strategic phase."""
    storage, core = load_project_and_core()

    try:
        phase = core.update_strategic_phase(slug, name, description)
        save_project(storage, core)
        click.echo(f"Updated strategic phase: {phase.slug}")
    except ValueError as e:
        click.echo(f"Error: {e}")
        raise click.Abort()


@project.command("del-strategic-phase")
@click.argument("slug")
@click.option("-f", "--force", is_flag=True, help="Delete without confirmation")
@click.pass_context
def del_strategic_phase(ctx: click.Context, slug: str, force: bool) -> None:
    """Delete a strategic phase."""
    storage, core = load_project_and_core()

    try:
        phase = core.get_strategic_phase(slug) # Get to confirm existence
        if not force:
            if not click.confirm(f"Delete strategic phase '{phase.name}'?"):
                click.echo("Cancelled")
                return
        # TODO: Add logic to check if any milestones are linked to this phase before deleting
        core.delete_strategic_phase(slug)
        save_project(storage, core)
        click.echo(f"Deleted strategic phase: {phase.name}")
    except ValueError as e:
        click.echo(f"Error: {e}")
        raise click.Abort()


@project.command("add-strategic-milestone")
@click.option("--name", "-n", required=True, help="Name of the strategic milestone")
@click.option("--description", "-d", help="Strategic milestone description")
@click.option(
    "--link-to-phase",
    help="Slug of the strategic phase to link this milestone to (default: current strategic phase)",
)
@click.pass_context
def add_strategic_milestone(
    ctx: click.Context,
    name: str,
    description: Optional[str],
    link_to_phase: Optional[str],
) -> None:
    """Add a new strategic milestone to the project."""
    storage, core = load_project_and_core()

    try:
        milestone = core.add_strategic_milestone(name, description, link_to_phase)
        save_project(storage, core)
        click.echo(f"Added strategic milestone: {milestone.slug}")
    except ValueError as e:
        click.echo(f"Error: {e}")
        raise click.Abort()


@project.command("get-strategic-milestone")
@click.argument("slug")
@click.pass_context
def get_strategic_milestone(ctx: click.Context, slug: str) -> None:
    """Show details of a strategic milestone."""
    storage, core = load_project_and_core()

    try:
        milestone = core.get_strategic_milestone(slug)
        click.echo(f"\nStrategic Milestone: {milestone.name}")
        click.echo(f"Slug: {milestone.slug}")
        if milestone.description:
            click.echo(f"Description: {milestone.description}")
        click.echo(f"Status: {milestone.status.value}")
        if milestone.linked_strategic_phase_slug:
            click.echo(f"Linked to Phase: {milestone.linked_strategic_phase_slug}")
        click.echo(f"Created: {milestone.created_at}")
        click.echo(f"Updated: {milestone.updated_at}")
    except ValueError as e:
        click.echo(f"Error: {e}")
        raise click.Abort()


@project.command("update-strategic-milestone")
@click.argument("slug")
@click.option("--name", "-n", help="New name for the strategic milestone")
@click.option("--description", "-d", help="New description for the strategic milestone")
@click.pass_context
def update_strategic_milestone(
    ctx: click.Context,
    slug: str,
    name: Optional[str],
    description: Optional[str],
) -> None:
    """Update a strategic milestone."""
    storage, core = load_project_and_core()

    try:
        milestone = core.update_strategic_milestone(slug, name, description)
        save_project(storage, core)
        click.echo(f"Updated strategic milestone: {milestone.slug}")
    except ValueError as e:
        click.echo(f"Error: {e}")
        raise click.Abort()


@project.command("complete-strategic-phase")
@click.argument("slug")
@click.pass_context
def complete_strategic_phase(ctx: click.Context, slug: str) -> None:
    """Mark a strategic phase as completed."""
    storage, core = load_project_and_core()

    try:
        phase = core.complete_strategic_phase(slug)
        save_project(storage, core)
        click.echo(f"Completed strategic phase: {phase.slug}")
    except ValueError as e:
        click.echo(f"Error: {e}")
        raise click.Abort()


@project.command("complete-strategic-milestone")
@click.argument("slug")
@click.pass_context
def complete_strategic_milestone(ctx: click.Context, slug: str) -> None:
    """Mark a strategic milestone as completed."""
    storage, core = load_project_and_core()

    try:
        milestone = core.complete_strategic_milestone(slug)
        save_project(storage, core)
        click.echo(f"Completed strategic milestone: {milestone.slug}")
    except ValueError as e:
        click.echo(f"Error: {e}")
        raise click.Abort()


@project.command("uncomplete-strategic-phase")
@click.argument("slug")
@click.pass_context
def uncomplete_strategic_phase(ctx: click.Context, slug: str) -> None:
    """Unmark a strategic phase as completed (set to pending)."""
    storage, core = load_project_and_core()

    try:
        phase = core.update_strategic_phase(slug, status=ItemStatus.PENDING)
        save_project(storage, core)
        click.echo(f"Strategic phase '{phase.slug}' set to pending.")
    except ValueError as e:
        click.echo(f"Error: {e}")
        raise click.Abort()


@project.command("uncomplete-strategic-milestone")
@click.argument("slug")
@click.pass_context
def uncomplete_strategic_milestone(ctx: click.Context, slug: str) -> None:
    """Unmark a strategic milestone as completed (set to pending)."""
    storage, core = load_project_and_core()

    try:
        milestone = core.update_strategic_milestone(slug, status=ItemStatus.PENDING)
        save_project(storage, core)
        click.echo(f"Strategic milestone '{milestone.slug}' set to pending.")
    except ValueError as e:
        click.echo(f"Error: {e}")
        raise click.Abort()


@project.command("del-strategic-milestone")
@click.argument("slug")
@click.option("-f", "--force", is_flag=True, help="Delete without confirmation")
@click.pass_context
def del_strategic_milestone(ctx: click.Context, slug: str, force: bool) -> None:
    """Delete a strategic milestone."""
    storage, core = load_project_and_core()

    try:
        milestone = core.get_strategic_milestone(slug) # Get to confirm existence
        if not force:
            if not click.confirm(f"Delete strategic milestone '{milestone.name}'?"):
                click.echo("Cancelled")
                return
        # TODO: Add logic to check if any objectives are linked before deleting
        core.delete_strategic_milestone(slug)
        save_project(storage, core)
        click.echo(f"Deleted strategic milestone: {milestone.name}")
    except ValueError as e:
        click.echo(f"Error: {e}")
        raise click.Abort()


@project.command("set-current-strategic")
@click.option("--phase", help="Slug of the strategic phase to set as current")
@click.option("--milestone", help="Slug of the strategic milestone to set as current")
@click.pass_context
def set_current_strategic(
    ctx: click.Context, phase: Optional[str], milestone: Optional[str]
) -> None:
    """Set the current strategic phase and/or milestone for the project."""
    storage, core = load_project_and_core()

    try:
        if phase:
            core._set_current_strategic_phase(phase)
        if milestone:
            core._set_current_strategic_milestone(milestone)
        
        save_project(storage, core)
        click.echo("Current strategic alignment updated.")
        click.echo(f"  Current Phase: {core.project.current_strategic_phase_slug or 'None'}")
        click.echo(f"  Current Milestone: {core.project.current_strategic_milestone_slug or 'None'}")
    except ValueError as e:
        click.echo(f"Error: {e}")
        raise click.Abort()


@project.command("show-strategy")
@click.pass_context
def show_strategy(ctx: click.Context) -> None:
    """Show current project's strategic phases and milestones."""
    storage, core = load_project_and_core()

    project = core.project

    click.echo(f"\nProject: {project.name}")
    if project.description:
        click.echo(f"Description: {project.description}")

    click.echo("\nStrategic Phases:")
    if not project.strategic_phases:
        click.echo("  No strategic phases defined.")
    for phase in project.strategic_phases:
        current_marker = " (Current)" if project.current_strategic_phase_slug == phase.slug else ""
        click.echo(f"  - {phase.slug}: {phase.name}{current_marker}")
        if phase.description:
            click.echo(f"    Description: {phase.description}")
        click.echo(f"    Status: {phase.status.value}")

    click.echo("\nStrategic Milestones:")
    if not project.strategic_milestones:
        click.echo("  No strategic milestones defined.")
    for milestone in project.strategic_milestones:
        current_marker = " (Current)" if project.current_strategic_milestone_slug == milestone.slug else ""
        linked_phase = f" (Linked to: {milestone.linked_strategic_phase_slug})" if milestone.linked_strategic_phase_slug else ""
        click.echo(f"  - {milestone.slug}: {milestone.name}{current_marker}{linked_phase}")
        if milestone.description:
            click.echo(f"    Description: {milestone.description}")
        click.echo(f"    Status: {milestone.status.value}")


# ============================================================================
# NAVIGATION COMMANDS
# ============================================================================


@cli.command()
@click.argument("path")
@click.pass_context
def nav(ctx: click.Context, path: str) -> None:
    """Navigate to a path in the project."""
    storage, core = load_project_and_core()

    try:
        new_state = core.navigator.navigate(path)
        core.project.navigation = new_state
        save_project(storage, core)
        click.echo(f"Navigated to: {new_state.current_path}")
    except ValueError as e:
        click.echo(f"Error: {e}")
        raise click.Abort()


@cli.command()
@click.option("--indicator", is_flag=True, help="Show status indicators in path")
@click.pass_context
def path(ctx: click.Context, indicator: bool) -> None:
    """Show current navigation path."""
    storage, core = load_project_and_core()
    if indicator:
        click.echo(core.get_path_with_indicators())
    else:
        click.echo(core.project.navigation.current_path)


@cli.command()
@click.pass_context
def back(ctx: click.Context) -> None:
    """Go back to previous location."""
    storage, core = load_project_and_core()

    try:
        new_state = core.navigator.back()
        core.project.navigation = new_state
        save_project(storage, core)
        click.echo(f"Navigated back to: {new_state.current_path}")
    except ValueError as e:
        click.echo(f"Error: {e}")
        raise click.Abort()


# ============================================================================
# VIEWING COMMANDS
# ============================================================================


@cli.command()
@click.option("-p", "--path", "target_path", help="Path to list (default: current)")
@click.option(
    "--status", type=click.Choice(["pending", "in-progress", "completed", "blocked"])
)
@click.option(
    "--type",
    "item_type",
    type=click.Choice(["phase", "milestone", "block", "task", "subtask"]),
)
@click.option("--incomplete", is_flag=True, help="Show only incomplete items")
@click.pass_context
def list(
    ctx: click.Context,
    target_path: Optional[str],
    status: Optional[str],
    item_type: Optional[str],
    incomplete: bool,
) -> None:
    """List items at a path."""
    storage, core = load_project_and_core()

    try:
        children = core.list_children(target_path)

        # Apply filters
        if status:
            status_enum = ItemStatus(status.replace("-", "_").upper())
            children = [c for c in children if c.status == status_enum]

        if incomplete:
            children = [c for c in children if c.status != ItemStatus.COMPLETED]

        if not children:
            click.echo("No items found.")
            return

        # Display items
        for child in children:
            status_symbol = {
                ItemStatus.PENDING: "○",
                ItemStatus.IN_PROGRESS: "◐",
                ItemStatus.COMPLETED: "●",
                ItemStatus.BLOCKED: "✕",
            }[child.status]

            click.echo(f"{status_symbol} {child.slug} - {child.name}")

    except ValueError as e:
        click.echo(f"Error: {e}")
        raise click.Abort()


@cli.command()
@click.option("-p", "--path", "target_path", help="Root path for tree (default: ~)")
@click.option("--depth", type=int, help="Maximum depth to display")
@click.pass_context
def tree(ctx: click.Context, target_path: Optional[str], depth: Optional[int]) -> None:
    """Show project tree structure."""
    storage, core = load_project_and_core()

    def print_tree(items, level=0, max_depth=None):
        if max_depth is not None and level >= max_depth:
            return

        for item in items:
            indent = "  " * level
            status_symbol = {
                ItemStatus.PENDING: "○",
                ItemStatus.IN_PROGRESS: "◐",
                ItemStatus.COMPLETED: "●",
                ItemStatus.BLOCKED: "✕",
            }[item.status]

            click.echo(f"{indent}{status_symbol} {item.name}")

            # Recursively print children
            if hasattr(item, "milestones") and item.milestones:
                print_tree(item.milestones, level + 1, max_depth)
            elif hasattr(item, "blocks") and item.blocks:
                print_tree(item.blocks, level + 1, max_depth)
            elif hasattr(item, "tasks") and item.tasks:
                print_tree(item.tasks, level + 1, max_depth)
            elif hasattr(item, "subtasks") and item.subtasks:
                print_tree(item.subtasks, level + 1, max_depth)

    try:
        if target_path:
            item = core.get_item(target_path)
            click.echo(f"{item.name}:")
            if hasattr(item, "milestones"):
                print_tree(item.milestones, 1, depth)
            elif hasattr(item, "blocks"):
                print_tree(item.blocks, 1, depth)
            elif hasattr(item, "tasks"):
                print_tree(item.tasks, 1, depth)
            elif hasattr(item, "subtasks"):
                print_tree(item.subtasks, 1, depth)
        else:
            click.echo(f"{core.project.name}:")
            print_tree(core.project.phases, 0, depth)

    except ValueError as e:
        click.echo(f"Error: {e}")
        raise click.Abort()


@cli.command()
@click.option("-p", "--path", "target_path", help="Path of item to show")
@click.pass_context
def show(ctx: click.Context, target_path: Optional[str]) -> None:
    """Show detailed information about an item."""
    storage, core = load_project_and_core()

    try:
        path = target_path or core.project.navigation.current_path
        if not path or path == "~":
            click.echo("Error: No item specified")
            raise click.Abort()

        item = core.get_item(path)

        click.echo(f"\nName: {item.name}")
        click.echo(f"Slug: {item.slug}")
        click.echo(f"Status: {item.status.value}")

        if item.description:
            click.echo(f"Description: {item.description}")

        if hasattr(item, "blocked_reason") and item.blocked_reason:
            click.echo(f"Blocked reason: {item.blocked_reason}")

        click.echo(f"Created: {item.created_at}")
        click.echo(f"Updated: {item.updated_at}")

    except ValueError as e:
        click.echo(f"Error: {e}")
        raise click.Abort()


# ============================================================================
# CRUD COMMANDS
# ============================================================================


@cli.command()
@click.argument("item_type", type=click.Choice(["objective", "deliverable", "action"]))
@click.argument("name")
@click.option("--description", "-d", help="Item description")
@click.option("--path", "-p", help="Parent path (default: current)")
@click.option("--nav", "-n", is_flag=True, help="Navigate to created item after adding")
@click.option(
    "--link-to-milestone",
    help="Slug of the strategic milestone to link this objective to (only for objectives)",
)
@click.pass_context
def add(
    ctx: click.Context,
    item_type: str,
    name: str,
    description: Optional[str],
    path: Optional[str],
    nav: bool,
    link_to_milestone: Optional[str],
) -> None:
    """Add a new objective, deliverable, or action."""
    storage, core = load_project_and_core()

    try:
        current_path = core.project.navigation.current_path
        target_path = path or current_path
        created_path = None
        
        if item_type == "objective":
            if target_path and target_path != "~":
                raise ValueError("Objectives can only be added at the project root ('~') or without specifying a path.")
            if path and path != "~": # User explicitly provided a path, it must be root.
                click.echo(f"Warning: Objectives are top-level items. Adding '{name}' to project root.")
            
            new_item = core.add_objective(name, description, link_to_milestone)
            click.echo(f"Created objective: {new_item.slug}")
            created_path = new_item.slug

        elif item_type == "deliverable":
            if not target_path or target_path == "~":
                raise ValueError("Deliverables must be added under an objective. Please specify a parent path or navigate into an objective.")
            
            resolved_parent = core.navigator.resolve_path(target_path)
            if resolved_parent.item_type != "objective":
                raise ValueError(f"Deliverables can only be added to objectives, not {resolved_parent.item_type}.")
            
            new_item = core.add_deliverable(target_path, name, description)
            click.echo(f"Created deliverable: {new_item.slug}")
            created_path = f"{target_path}/{new_item.slug}"

        elif item_type == "action":
            if not target_path or target_path == "~":
                raise ValueError("Actions must be added under a deliverable. Please specify a parent path or navigate into a deliverable.")

            resolved_parent = core.navigator.resolve_path(target_path)
            if resolved_parent.item_type != "deliverable":
                raise ValueError(f"Actions can only be added to deliverables, not {resolved_parent.item_type}.")
            
            new_item = core.add_action(target_path, name, description)
            click.echo(f"Created action: {new_item.slug}")
            created_path = f"{target_path}/{new_item.slug}"
        
        else:
            raise ValueError(f"Unknown item type: {item_type}")

        if nav and created_path:
            new_state = core.navigator.navigate(created_path)
            core.project.navigation = new_state
            click.echo(f"→ Navigated to: {created_path}")

        save_project(storage, core)

    except ValueError as e:
        click.echo(f"Error: {e}")
        raise click.Abort()


@cli.command()
@click.option("-p", "--path", "target_path", help="Path of item to edit")
@click.option("--name", help="New name")
@click.option("--description", "-d", help="New description")
@click.pass_context
def edit(
    ctx: click.Context,
    target_path: Optional[str],
    name: Optional[str],
    description: Optional[str],
) -> None:
    """Edit an item."""
    storage, core = load_project_and_core()

    try:
        path = target_path or core.project.navigation.current_path
        if not path or path == "~":
            click.echo("Error: No item specified")
            raise click.Abort()

        item = core.get_item(path)

        # Prompt for new values if not provided
        if not name:
            name = click.prompt("Name", default=item.name)
        if description is None:
            description = click.prompt("Description", default=item.description or "")

        # Update item
        core.update_item(path, name, description)
        save_project(storage, core)

        click.echo(f"Updated: {name}")

    except ValueError as e:
        click.echo(f"Error: {e}")
        raise click.Abort()


@cli.command()
@click.option("-p", "--path", "target_path", help="Path of item to delete")
@click.option("-f", "--force", is_flag=True, help="Delete without confirmation")
@click.option("-r", "--recursive", is_flag=True, help="Delete children recursively")
@click.pass_context
def delete(
    ctx: click.Context, target_path: Optional[str], force: bool, recursive: bool
) -> None:
    """Delete an item."""
    storage, core = load_project_and_core()

    try:
        path = target_path or core.project.navigation.current_path
        if not path or path == "~":
            click.echo("Error: No item specified")
            raise click.Abort()

        item = core.get_item(path)

        # Confirm deletion
        if not force:
            if not click.confirm(f"Delete '{item.name}'?"):
                click.echo("Cancelled")
                return

        if recursive:
            core.delete_item_recursive(path)
        else:
            core.delete_item(path)
        save_project(storage, core)

        click.echo(f"Deleted: {item.name}")

    except ValueError as e:
        click.echo(f"Error: {e}")
        raise click.Abort()


@cli.command()
@click.argument("to_path")
@click.argument("from_path", required=False)
@click.pass_context
def move(ctx: click.Context, to_path: str, from_path: Optional[str]) -> None:
    """Move an item to a new location."""
    storage, core = load_project_and_core()

    try:
        source = from_path or core.project.navigation.current_path
        if not source or source == "~":
            click.echo("Error: No source item specified")
            raise click.Abort()

        core.move_item(source, to_path)
        save_project(storage, core)

        click.echo(f"Moved to: {to_path}")

    except ValueError as e:
        click.echo(f"Error: {e}")
        raise click.Abort()


# ============================================================================
# STATUS MANAGEMENT COMMANDS
# ============================================================================


@cli.command()
@click.option("-p", "--path", "target_path", help="Path of item to start")
@click.pass_context
def start(ctx: click.Context, target_path: Optional[str]) -> None:
    """Mark an item as in-progress."""
    storage, core = load_project_and_core()

    try:
        path = target_path or core.project.navigation.current_path
        if not path or path == "~":
            click.echo("Error: No item specified")
            raise click.Abort()

        item = core.start_item(path)
        save_project(storage, core)

        click.echo(f"Started: {item.name}")

    except ValueError as e:
        click.echo(f"Error: {e}")
        raise click.Abort()


@cli.command()
@click.option("-p", "--path", "target_path", help="Path of item to complete")
@click.pass_context
def complete(ctx: click.Context, target_path: Optional[str]) -> None:
    """Mark an item as completed."""
    storage, core = load_project_and_core()

    try:
        path = target_path or core.project.navigation.current_path
        if not path or path == "~":
            click.echo("Error: No item specified")
            raise click.Abort()

        item = core.complete_item(path)
        save_project(storage, core)

        click.echo(f"Completed: {item.name}")

    except ValueError as e:
        click.echo(f"Error: {e}")
        raise click.Abort()


@cli.command()
@click.option("-p", "--path", "target_path", help="Path of item to block")
@click.argument("reason", required=False)
@click.pass_context
def block(
    ctx: click.Context, target_path: Optional[str], reason: Optional[str]
) -> None:
    """Mark an item as blocked."""
    storage, core = load_project_and_core()

    try:
        path = target_path or core.project.navigation.current_path
        if not path or path == "~":
            click.echo("Error: No item specified")
            raise click.Abort()

        item = core.block_item(path, reason)
        save_project(storage, core)

        click.echo(f"Blocked: {item.name}")
        if reason:
            click.echo(f"Reason: {reason}")

    except ValueError as e:
        click.echo(f"Error: {e}")
        raise click.Abort()


@cli.command()
@click.option("-p", "--path", "target_path", help="Path of item to unblock")
@click.pass_context
def unblock(ctx: click.Context, target_path: Optional[str]) -> None:
    """Unblock an item (set back to pending)."""
    storage, core = load_project_and_core()

    try:
        path = target_path or core.project.navigation.current_path
        if not path or path == "~":
            click.echo("Error: No item specified")
            raise click.Abort()

        item = core.unblock_item(path)
        save_project(storage, core)

        click.echo(f"Unblocked: {item.name}")

    except ValueError as e:
        click.echo(f"Error: {e}")
        raise click.Abort()


@cli.command()
@click.option("-p", "--path", "target_path", help="Path to show status for")
@click.option("--current-objective", "current_objective_flag", is_flag=True, help="Show tree from current objective")
@click.option("--current-deliverable", "current_deliverable_flag", is_flag=True, help="Show tree from current deliverable")
@click.option("--current", "current_flag", is_flag=True, help="Show tree from current context (objective or deliverable)")
@click.pass_context
def status(ctx: click.Context, target_path: Optional[str], current_objective_flag: bool, current_deliverable_flag: bool, current_flag: bool) -> None:
    """Show status overview with completion statistics, current strategic context, and execution hierarchy."""
    storage, core = load_project_and_core()

    try:
        # Determine effective flags for filtering
        effective_current_objective = current_objective_flag
        effective_current_deliverable = current_deliverable_flag

        if current_flag:
            resolved_path = core.navigator.resolve_path(core.project.navigation.current_path)
            if resolved_path.item_type == 'objective':
                effective_current_objective = True
            elif resolved_path.item_type == 'deliverable':
                effective_current_deliverable = True
        
        summary = core.get_status_summary(target_path, current_objective=effective_current_objective, current_deliverable=effective_current_deliverable)

        click.echo("\nStatus Summary:")
        click.echo(f"  Total: {summary['total']}")
        click.echo(f"  Pending: {summary['pending']}")
        click.echo(f"  In Progress: {summary['in_progress']}")
        click.echo(f"  Completed: {summary['completed']}")
        click.echo(f"  Blocked: {summary['blocked']}")
        click.echo(f"  Completion: {summary['completion_percentage']:.1f}%")

        # Current Strategic Phase
        click.echo("\nCurrent Strategic Phase:")
        phase_info = summary["current_phase"]
        if phase_info["name"]:
            click.echo(f"  Name: {phase_info['name']}")
            click.echo(f"  Status: {phase_info['status']}")
            if phase_info["description"]:
                click.echo(f"  Description: {phase_info['description']}")
            if phase_info["status"] == ItemStatus.COMPLETED.value and phase_info.get("completed_at"):
                click.echo(f"  Completed On: {phase_info['completed_at']}")
        else:
            click.echo("  No strategic phase currently active.")

        # Current Strategic Milestone
        click.echo("\nCurrent Strategic Milestone:")
        milestone_info = summary["current_milestone"]
        if milestone_info["name"]:
            click.echo(f"  Name: {milestone_info['name']}")
            click.echo(f"  Status: {milestone_info['status']}")
            if milestone_info["description"]:
                click.echo(f"  Description: {milestone_info['description']}")
            if milestone_info["status"] == ItemStatus.COMPLETED.value and milestone_info.get("completed_at"):
                click.echo(f"  Completed On: {milestone_info['completed_at']}")
        else:
            click.echo("  No strategic milestone currently active.")
        
        # Execution Hierarchy Tree
        path_indicator = ""

        if effective_current_objective:
            path_indicator = core.get_path_with_indicators()
            execution_tree = core.get_execution_hierarchy_tree(current_objective=True)
        elif effective_current_deliverable:
            path_indicator = core.get_path_with_indicators()
            execution_tree = core.get_execution_hierarchy_tree(current_deliverable=True)
        else:
            execution_tree = core.get_execution_hierarchy_tree()

        if path_indicator:
            click.echo(f"\n{path_indicator}")

        click.echo("\nExecution Hierarchy Tree:")
        if execution_tree:
            for node in execution_tree:
                _print_tree_node(node)
        else:
            click.echo("  No objectives defined yet.")

    except ValueError as e:
        click.echo(f"Error: {e}")
        raise click.Abort()

@cli.command("strategic-archive")
@click.pass_context
def strategic_archive(ctx: click.Context) -> None:
    """Show archived strategic phases and milestones with their execution hierarchies."""
    storage, core = load_project_and_core()

    try:
        summary = core.get_status_summary() # Call get_status_summary without path, as it's for the whole project

        # Archived Phases
        if summary["archived_phases"]:
            click.echo("\nArchived Phases:")
            for phase in summary["archived_phases"]:
                click.echo(f"  - {phase['name']} (Completed on {phase['completed_at']}):")
                if phase["description"]:
                    click.echo(f"    Description: {phase['description']}")
                
                if phase["completed_milestones_slugs"]:
                    click.echo("    Completed Milestones:")
                    for milestone_slug in phase["completed_milestones_slugs"]:
                        # Find the actual milestone object to get its objectives
                        milestone_obj = next((m for m in core.project.strategic_milestones if m.slug == milestone_slug), None)
                        if milestone_obj and milestone_obj.completed_objectives_slugs:
                            click.echo(f"      - {milestone_obj.name} (Objectives):")
                            milestone_objectives_tree = core.get_execution_hierarchy_tree(milestone_obj.completed_objectives_slugs)
                            for node in milestone_objectives_tree:
                                _print_tree_node(node, indent_level=4)
                        elif milestone_obj:
                             click.echo(f"      - {milestone_obj.name}: No objectives recorded at completion.")
                else:
                    click.echo("    No milestones completed under this phase.")

        # Archived Milestones (without a linked phase, or if the phase itself isn't explicitly archived yet)
        if summary["archived_milestones"]:
            click.echo("\nArchived Milestones:")
            for milestone in summary["archived_milestones"]:
                # Only display if it's not already displayed as part of an archived phase
                is_part_of_archived_phase = False
                for archived_phase in summary["archived_phases"]:
                    if milestone["slug"] in archived_phase["completed_milestones_slugs"]:
                        is_part_of_archived_phase = True
                        break
                
                if not is_part_of_archived_phase:
                    click.echo(f"  - {milestone['name']} (Completed on {milestone['completed_at']}):")
                    if milestone["description"]:
                        click.echo(f"    Description: {milestone['description']}")
                    
                    if milestone["completed_objectives_slugs"]:
                        click.echo("    Completed Objectives:")
                        milestone_objectives_tree = core.get_execution_hierarchy_tree(milestone["completed_objectives_slugs"])
                        for node in milestone_objectives_tree:
                            _print_tree_node(node, indent_level=3)
                    else:
                        click.echo("    No objectives completed under this milestone.")
        
        if not summary["archived_phases"] and not summary["archived_milestones"]:
            click.echo("No archived strategic phases or milestones found.")


    except ValueError as e:
        click.echo(f"Error: {e}")
        raise click.Abort()

# ============================================================================
# SEARCH COMMANDS
# ============================================================================


def _print_tree_node(node: dict, indent_level: int = 0):
    """Helper to print a single node of the execution hierarchy tree."""
    indent = "  " * indent_level
    status_symbol = {
        ItemStatus.PENDING.value: "○",
        ItemStatus.IN_PROGRESS.value: "◐",
        ItemStatus.COMPLETED.value: "●",
        ItemStatus.BLOCKED.value: "✕",
    }.get(node["status"], "?") # Use .get with default for safety

    click.echo(f"{indent}{status_symbol} {node['name']} ({node['slug']})")
    if node.get("children"):
        for child in node["children"]:
            _print_tree_node(child, indent_level + 1)



@cli.command()
@click.argument("query")
@click.option(
    "--type",
    "item_type",
    type=click.Choice(["objective", "deliverable", "action"]),
)
@click.option(
    "--status", type=click.Choice(["pending", "in-progress", "completed", "blocked"])
)
@click.pass_context
def search(
    ctx: click.Context, query: str, item_type: Optional[str], status: Optional[str]
) -> None:
    """Search for items across the project."""
    storage, core = load_project_and_core()

    try:
        status_enum = ItemStatus(status.replace("-", "_").upper()) if status else None
        results = core.search(query, item_type, status_enum)

        if not results:
            click.echo("No results found.")
            return

        click.echo(f"\nFound {len(results)} results:")
        for path, item in results:
            status_symbol = {
                ItemStatus.PENDING: "○",
                ItemStatus.IN_PROGRESS: "◐",
                ItemStatus.COMPLETED: "●",
                ItemStatus.BLOCKED: "✕",
            }[item.status]

            click.echo(f"{status_symbol} {path} - {item.name}")

    except ValueError as e:
        click.echo(f"Error: {e}")
        raise click.Abort()


@cli.command()
@click.argument("partial_path")
@click.pass_context
def find(ctx: click.Context, partial_path: str) -> None:
    """Find items by partial path matching."""
    storage, core = load_project_and_core()

    # Simple implementation: search for items containing the partial path
    results = core.search(partial_path)

    if not results:
        click.echo("No results found.")
        return

    click.echo(f"\nFound {len(results)} matches:")
    for path, item in results:
        click.echo(f"  {path}")


# ============================================================================
# UTILITY COMMANDS
# ============================================================================


@cli.command()
@click.pass_context
def history(ctx: click.Context) -> None:
    """Show navigation history."""
    storage, core = load_project_and_core()

    history = core.project.navigation.history
    current = core.project.navigation.current_path

    if not history:
        click.echo("No navigation history.")
        return

    click.echo("\nNavigation History:")
    for i, path in enumerate(history, 1):
        click.echo(f"  {i}. {path}")
    click.echo(f"  → {current} (current)")


@cli.command()
@click.pass_context
def undo(ctx: click.Context) -> None:
    """Undo last operation."""
    click.echo("Undo functionality not yet implemented")
    click.echo("This feature will be added in a future version.")


# ============================================================================
# MAIN ENTRY POINT
# ============================================================================

if __name__ == "__main__":
    cli()