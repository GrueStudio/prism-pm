"""CLI command definitions using Click."""

from pathlib import Path
from typing import Optional

import click

from prism.models import ItemStatus, Phase, Milestone, Objective, Deliverable, Action # Added Objective, Deliverable, Action

from prism.storage import ProjectNotFoundError, StorageError, StorageManager



# ... (rest of the file remains the same until the add command)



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
