import os
import pytest
from datetime import datetime, timedelta
from prism.models import PrismProject, Phase, Milestone, ItemStatus, NavigationState
from prism.core import PrismCore
from prism.storage import StorageManager
from click.testing import CliRunner
from prism.cli import cli, strat
import json

@pytest.fixture
def empty_project_core():
    project = PrismProject(name="Test Project")
    return PrismCore(project)

@pytest.fixture
def cli_runner():
    return CliRunner()

@pytest.fixture
def setup_project_with_cli_and_core(tmp_path):
    project_name = "Test Project CLI"
    
    # Store the original working directory
    original_cwd = os.getcwd()
    # Change to the temporary directory
    os.chdir(tmp_path)

    # Initialize a new project using the CLI in the temporary directory
    runner = CliRunner()
    result = runner.invoke(cli, ["init", project_name])
    assert result.exit_code == 0
    assert "Initialized project 'Test Project CLI' in .prism/" in result.output

    # Load the project using StorageManager (it will look in the current CWD)
    storage_manager = StorageManager()

    # Change back to the original working directory
    os.chdir(original_cwd)

    return runner, storage_manager

# Helper function to invoke CLI commands and reload project state
def invoke_and_reload(runner, cli_args, storage_manager):
    # Change to the project's temporary directory before invoking CLI command
    # This ensures the CLI command operates on the correct project file
    original_cwd = os.getcwd()
    os.chdir(storage_manager.find_project_root())
    
    result = runner.invoke(cli, cli_args)
    
    # Change back to the original working directory
    os.chdir(original_cwd)

    project_reloaded = storage_manager.load_project()
    core_reloaded = PrismCore(project_reloaded)
    return result, core_reloaded

class TestStratNewCommand:
    def test_new_milestone_no_active_milestone(self, setup_project_with_cli_and_core):
        runner, storage_manager = setup_project_with_cli_and_core
        
        result, core = invoke_and_reload(runner, ["strat", "new", "-m", "-n", "Milestone 1", "-d", "Description 1"], storage_manager)
        assert result.exit_code == 0
        assert "Added new strategic milestone: milestone-1" in result.output
        assert core.project.current_strategic_milestone_slug == "milestone-1"
        assert core.project.strategic_milestones[0].name == "Milestone 1"
        assert core.project.strategic_milestones[0].status == ItemStatus.PENDING

    def test_new_milestone_with_active_milestone(self, setup_project_with_cli_and_core):
        runner, storage_manager = setup_project_with_cli_and_core
        
        # Create an initial milestone
        invoke_and_reload(runner, ["strat", "new", "-m", "-n", "Milestone A", "-d", "Desc A"], storage_manager)
        
        # Create a second milestone, which should complete and archive Milestone A
        result, core = invoke_and_reload(runner, ["strat", "new", "-m", "-n", "Milestone B", "-d", "Desc B"], storage_manager)
        assert result.exit_code == 0
        assert "Added new strategic milestone: milestone-b" in result.output
        
        assert core.project.current_strategic_milestone_slug == "milestone-b"
        
        # Verify old milestone is completed and archived
        milestone_a = core.get_strategic_milestone("milestone-a", include_archived=True)
        assert milestone_a.status == ItemStatus.COMPLETED
        assert milestone_a.completed_at is not None
        
        milestone_b = core.get_strategic_milestone("milestone-b")
        assert milestone_b.status == ItemStatus.PENDING

    def test_new_phase_no_active_phase(self, setup_project_with_cli_and_core):
        runner, storage_manager = setup_project_with_cli_and_core
        
        result, core = invoke_and_reload(runner, ["strat", "new", "-p", "-n", "Phase 1", "-d", "Description 1"], storage_manager)
        assert result.exit_code == 0
        assert "Added new strategic phase: phase-1" in result.output
        assert core.project.current_strategic_phase_slug == "phase-1"
        assert core.project.strategic_phases[0].name == "Phase 1"
        assert core.project.strategic_phases[0].status == ItemStatus.PENDING

    def test_new_phase_with_active_phase_and_milestone(self, setup_project_with_cli_and_core):
        runner, storage_manager = setup_project_with_cli_and_core
        
        # Create an initial phase and milestone
        invoke_and_reload(runner, ["strat", "new", "-p", "-n", "Phase Alpha", "-d", "Desc Alpha"], storage_manager)
        invoke_and_reload(runner, ["strat", "new", "-m", "-n", "Milestone A", "-d", "Desc A"], storage_manager)
        
        # Manually complete Milestone A so that Phase Alpha can be completed implicitly
        invoke_and_reload(runner, ["complete", "milestone-a"], storage_manager)

        # Create a second phase, which should complete and archive Phase Alpha and Milestone A
        result, core = invoke_and_reload(runner, ["strat", "new", "-p", "-n", "Phase Beta", "-d", "Desc Beta"], storage_manager)
        assert result.exit_code == 0
        assert "Added new strategic phase: phase-beta" in result.output
        
        assert core.project.current_strategic_phase_slug == "phase-beta"
        assert core.project.current_strategic_milestone_slug is None # Milestone should be cleared
        
        # Verify old phase is completed and archived
        phase_alpha = core.get_strategic_phase("phase-alpha", include_archived=True)
        assert phase_alpha.status == ItemStatus.COMPLETED
        assert phase_alpha.completed_at is not None
        
        # Verify old milestone is completed and archived
        milestone_a = core.get_strategic_milestone("milestone-a", include_archived=True)
        assert milestone_a.status == ItemStatus.COMPLETED
        assert milestone_a.completed_at is not None

    def test_new_command_missing_type_flag(self, setup_project_with_cli_and_core):
        runner, _ = setup_project_with_cli_and_core
        result = runner.invoke(cli, ["strat", "new", "-n", "Item Name"])
        assert result.exit_code == 1
        assert "Error: Please specify either --milestone or --phase, but not both." in result.output

    def test_new_command_both_type_flags(self, setup_project_with_cli_and_core):
        runner, _ = setup_project_with_cli_and_core
        result = runner.invoke(cli, ["strat", "new", "-m", "-p", "-n", "Item Name"])
        assert result.exit_code == 1
        assert "Error: Please specify either --milestone or --phase, but not both." in result.output

class TestStratEditCommand:
    def test_edit_milestone(self, setup_project_with_cli_and_core):
        runner, storage_manager = setup_project_with_cli_and_core
        invoke_and_reload(runner, ["strat", "new", "-m", "-n", "Milestone to Edit"], storage_manager)

        result, core = invoke_and_reload(runner, ["strat", "edit", "milestone-to-edit", "-m", "-n", "Edited Milestone", "-d", "New Description"], storage_manager)
        assert result.exit_code == 0
        assert "Updated strategic milestone: edited-milestone" in result.output

        edited_milestone = core.get_strategic_milestone("edited-milestone")
        assert edited_milestone.name == "Edited Milestone"
        assert edited_milestone.description == "New Description"

    def test_edit_phase(self, setup_project_with_cli_and_core):
        runner, storage_manager = setup_project_with_cli_and_core
        invoke_and_reload(runner, ["strat", "new", "-p", "-n", "Phase to Edit"], storage_manager)

        result, core = invoke_and_reload(runner, ["strat", "edit", "phase-to-edit", "-p", "-n", "Edited Phase", "-d", "New Phase Description"], storage_manager)
        assert result.exit_code == 0
        assert "Updated strategic phase: edited-phase" in result.output

        edited_phase = core.get_strategic_phase("edited-phase")
        assert edited_phase.name == "Edited Phase"
        assert edited_phase.description == "New Phase Description"

    def test_edit_nonexistent_item(self, setup_project_with_cli_and_core):
        runner, _ = setup_project_with_cli_and_core
        result = runner.invoke(cli, ["strat", "edit", "nonexistent-milestone", "-m", "-n", "New Name"])
        assert result.exit_code == 1
        assert "Error: Strategic Milestone with slug 'nonexistent-milestone' not found." in result.output
    
    def test_edit_command_missing_type_flag(self, setup_project_with_cli_and_core):
        runner, _ = setup_project_with_cli_and_core
        result = runner.invoke(cli, ["strat", "edit", "some-slug", "-n", "New Name"])
        assert result.exit_code == 1
        assert "Error: Please specify either --milestone or --phase, but not both." in result.output

    def test_edit_command_both_type_flags(self, setup_project_with_cli_and_core):
        runner, _ = setup_project_with_cli_and_core
        result = runner.invoke(cli, ["strat", "edit", "some-slug", "-m", "-p", "-n", "New Name"])
        assert result.exit_code == 1
        assert "Error: Please specify either --milestone or --phase, but not both." in result.output

class TestStratArchiveCommand:
    def test_archive_displays_archived_phases_and_milestones(self, setup_project_with_cli_and_core):
        runner, storage_manager = setup_project_with_cli_and_core

        # Create and complete a phase and its milestone
        invoke_and_reload(runner, ["strat", "new", "-p", "-n", "Phase Alpha", "-d", "Desc Alpha"], storage_manager)
        invoke_and_reload(runner, ["strat", "new", "-m", "-n", "Milestone A", "-d", "Desc A"], storage_manager)
        
        # Create a new phase/milestone to archive the previous ones
        invoke_and_reload(runner, ["strat", "new", "-p", "-n", "Phase Beta", "-d", "Desc Beta"], storage_manager)
        invoke_and_reload(runner, ["strat", "new", "-m", "-n", "Milestone B", "-d", "Desc B"], storage_manager)

        result, core = invoke_and_reload(runner, ["strat", "archive"], storage_manager)
        assert result.exit_code == 0