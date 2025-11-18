"""CLI command definitions using Click."""

from pathlib import Path
from typing import Optional

import click

from prism.core import PrismCore
from prism.models import ItemStatus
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
        click.echo("Error: No project found. Initialize with 'prism init <name>'")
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
@click.version_option(version="0.1.0", prog_name="prism")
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

    # Show summary statistics
    summary = core.get_status_summary()
    click.echo(f"\nProject Status:")
    click.echo(f"  Total phases: {summary['total']}")
    click.echo(f"  Completed: {summary['completed']}")
    click.echo(f"  In Progress: {summary['in_progress']}")
    click.echo(f"  Pending: {summary['pending']}")
    click.echo(f"  Blocked: {summary['blocked']}")
    click.echo(f"  Completion: {summary['completion_percentage']:.1f}%")

    # Show orphan count
    orphan_count = len(project.orphans)
    if orphan_count > 0:
        click.echo(f"\nOrphans: {orphan_count}")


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
@click.pass_context
def path(ctx: click.Context) -> None:
    """Show current navigation path."""
    storage, core = load_project_and_core()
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
@click.argument("name", required=False)
@click.option("-p", "--path", "target_path", help="Parent path (default: current)")
@click.option("-n", "--nav", is_flag=True, help="Navigate to created item after adding")
@click.pass_context
def add(
    ctx: click.Context, name: Optional[str], target_path: Optional[str], nav: bool
) -> None:
    """Add a new item."""
    if not name:
        name = click.prompt("Item name")

    description = click.prompt("Description (optional)", default="", show_default=False)

    storage, core = load_project_and_core()

    try:
        path = target_path or core.project.navigation.current_path

        created_path = None

        # Determine what to add based on current location
        if not path or path == "~":
            # At root, add phase
            item = core.add_phase(name, description)
            click.echo(f"Created phase: {item.slug}")
            created_path = item.slug
        else:
            resolved = core.navigator.resolve_path(path)
            item_type = resolved.item_type

            if item_type == "phase":
                item = core.add_milestone(path, name, description)
                click.echo(f"Created milestone: {item.slug}")
                created_path = f"{path}/{item.slug}"
            elif item_type == "milestone":
                item = core.add_block(path, name, description)
                click.echo(f"Created block: {item.slug}")
                created_path = f"{path}/{item.slug}"
            elif item_type == "block":
                item = core.add_task(path, name, description)
                click.echo(f"Created task: {item.slug}")
                created_path = f"{path}/{item.slug}"
            elif item_type == "task":
                item = core.add_subtask(path, name, description)
                click.echo(f"Created subtask: {item.slug}")
                created_path = f"{path}/{item.slug}"
            else:
                click.echo(f"Error: Cannot add children to {item_type}")
                raise click.Abort()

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
@click.pass_context
def status(ctx: click.Context, target_path: Optional[str]) -> None:
    """Show status overview with completion statistics."""
    storage, core = load_project_and_core()

    try:
        summary = core.get_status_summary(target_path)

        click.echo("\nStatus Summary:")
        click.echo(f"  Total: {summary['total']}")
        click.echo(f"  Pending: {summary['pending']}")
        click.echo(f"  In Progress: {summary['in_progress']}")
        click.echo(f"  Completed: {summary['completed']}")
        click.echo(f"  Blocked: {summary['blocked']}")
        click.echo(f"  Completion: {summary['completion_percentage']:.1f}%")

    except ValueError as e:
        click.echo(f"Error: {e}")
        raise click.Abort()


# ============================================================================
# SEARCH COMMANDS
# ============================================================================


@cli.command()
@click.argument("query")
@click.option(
    "--type",
    "item_type",
    type=click.Choice(["phase", "milestone", "block", "task", "subtask"]),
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
# ORPHAN COMMANDS
# ============================================================================


@cli.group()
def orphan() -> None:
    """Manage orphaned task ideas."""
    pass


@orphan.command("add")
@click.argument("name")
@click.option("--description", "-d", help="Orphan description")
@click.pass_context
def orphan_add(ctx: click.Context, name: str, description: Optional[str]) -> None:
    """Create a new orphan idea."""
    storage, core = load_project_and_core()

    try:
        orphan = core.add_orphan(name, description)
        save_project(storage, core)

        click.echo(f"Created orphan: {orphan.slug}")

    except ValueError as e:
        click.echo(f"Error: {e}")
        raise click.Abort()


@orphan.command("list")
@click.pass_context
def orphan_list(ctx: click.Context) -> None:
    """List all orphaned ideas."""
    storage, core = load_project_and_core()

    orphans = core.list_orphans()

    if not orphans:
        click.echo("No orphans found.")
        return

    click.echo(f"\nOrphans ({len(orphans)}):")
    for orphan in orphans:
        status_symbol = {
            ItemStatus.PENDING: "○",
            ItemStatus.IN_PROGRESS: "◐",
            ItemStatus.COMPLETED: "●",
            ItemStatus.BLOCKED: "✕",
        }[orphan.status]

        click.echo(f"{status_symbol} {orphan.slug} - {orphan.name}")


@orphan.command("show")
@click.argument("orphan_slug")
@click.pass_context
def orphan_show(ctx: click.Context, orphan_slug: str) -> None:
    """Show details of an orphan."""
    storage, core = load_project_and_core()

    try:
        orphan = core.get_orphan(orphan_slug)

        click.echo(f"\nName: {orphan.name}")
        click.echo(f"Slug: {orphan.slug}")
        click.echo(f"Status: {orphan.status.value}")

        if orphan.description:
            click.echo(f"Description: {orphan.description}")

        click.echo(f"Created: {orphan.created_at}")
        click.echo(f"Updated: {orphan.updated_at}")

    except ValueError as e:
        click.echo(f"Error: {e}")
        raise click.Abort()


@orphan.command("foster")
@click.argument("orphan_slug")
@click.argument("target_path")
@click.option("--as", "new_slug", help="New slug for the fostered item")
@click.pass_context
def orphan_foster(
    ctx: click.Context, orphan_slug: str, target_path: str, new_slug: Optional[str]
) -> None:
    """Adopt an orphan into the project tree."""
    storage, core = load_project_and_core()

    try:
        task = core.foster_orphan(orphan_slug, target_path, new_slug)
        save_project(storage, core)

        click.echo(f"Fostered '{task.name}' into {target_path}")

    except ValueError as e:
        click.echo(f"Error: {e}")
        raise click.Abort()


@orphan.command("del")
@click.argument("orphan_slug")
@click.option("-f", "--force", is_flag=True, help="Delete without confirmation")
@click.pass_context
def orphan_del(ctx: click.Context, orphan_slug: str, force: bool) -> None:
    """Delete an orphan."""
    storage, core = load_project_and_core()

    try:
        orphan = core.get_orphan(orphan_slug)

        if not force:
            if not click.confirm(f"Delete orphan '{orphan.name}'?"):
                click.echo("Cancelled")
                return

        core.delete_orphan(orphan_slug)
        save_project(storage, core)

        click.echo(f"Deleted orphan: {orphan.name}")

    except ValueError as e:
        click.echo(f"Error: {e}")
        raise click.Abort()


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
