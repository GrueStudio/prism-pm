"""Tests for storage operations."""

import shutil
import tempfile
from pathlib import Path

import pytest

from prism.models import ItemStatus, Phase, PrismProject
from prism.storage import ProjectNotFoundError, StorageError, StorageManager


@pytest.fixture
def temp_dir():
    """Create a temporary directory for testing."""
    temp = tempfile.mkdtemp()
    yield Path(temp)
    shutil.rmtree(temp)


@pytest.fixture
def storage_manager(temp_dir):
    """Create a StorageManager instance."""
    return StorageManager(temp_dir)


def test_init_project(storage_manager, temp_dir):
    """Test project initialization."""
    project = storage_manager.init_project("Test Project")

    assert project.name == "Test Project"
    assert (temp_dir / ".prism").exists()
    assert (temp_dir / ".prism" / "project.json").exists()


def test_init_project_existing_raises_error(storage_manager, temp_dir):
    """Test that initializing over existing project raises error."""
    storage_manager.init_project("Test Project")

    with pytest.raises(StorageError, match="already exists"):
        storage_manager.init_project("Another Project")


def test_load_project(storage_manager, temp_dir):
    """Test loading a project from disk."""
    # Initialize project
    original = storage_manager.init_project("Test Project")

    # Load it back
    loaded = storage_manager.load_project()

    assert loaded.name == original.name
    assert loaded.created_at == original.created_at


def test_save_project(storage_manager, temp_dir):
    """Test saving project changes."""
    project = storage_manager.init_project("Test Project")

    # Add a phase
    phase = Phase(name="Phase 1", slug="phase-1")
    project.strategic_phases.append(phase)

    # Save
    storage_manager.save_project(project)

    # Load and verify
    loaded = storage_manager.load_project()
    assert len(loaded.strategic_phases) == 1
    assert loaded.strategic_phases[0].name == "Phase 1"


def test_find_project_root_current_dir(storage_manager, temp_dir):
    """Test finding project root in current directory."""
    storage_manager.init_project("Test Project")

    found_root = storage_manager.find_project_root()
    assert found_root == temp_dir


def test_find_project_root_parent_dir(temp_dir):
    """Test finding project root in parent directory."""
    # Create .prism in parent
    (temp_dir / ".prism").mkdir()
    project_file = temp_dir / ".prism" / "project.json"
    project_file.write_text(
        '{"name": "Test", "strategic_phases": [], "strategic_milestones": [], "objectives": [], "orphans": [], "navigation": {"current_path": null, "history": []}, "metadata": {}}'
    )

    # Create subdirectory
    subdir = temp_dir / "subdir" / "nested"
    subdir.mkdir(parents=True)

    # Should find root from nested directory
    manager = StorageManager(subdir)
    found_root = manager.find_project_root()
    assert found_root == temp_dir


def test_find_project_root_not_found(temp_dir):
    """Test that find_project_root returns None when not found."""
    manager = StorageManager(temp_dir)
    found_root = manager.find_project_root()
    assert found_root is None


def test_backup_project(storage_manager, temp_dir):
    """Test backup creation."""
    project = storage_manager.init_project("Test Project")

    backup_path = storage_manager.backup_project()

    assert backup_path.exists()
    assert backup_path.suffix == ".json"
    assert "backup" in backup_path.name


def test_load_nonexistent_project_raises_error(storage_manager):
    """Test that loading nonexistent project raises error."""
    with pytest.raises(ProjectNotFoundError):
        storage_manager.load_project()


def test_project_persistence(storage_manager, temp_dir):
    """Test that project data persists across save/load cycles."""
    # Create project with data
    project = storage_manager.init_project("Test Project")
    phase = Phase(name="Phase 1", slug="phase-1", status=ItemStatus.IN_PROGRESS)
    project.strategic_phases.append(phase)
    storage_manager.save_project(project)

    # Load and verify
    loaded = storage_manager.load_project()
    assert len(loaded.strategic_phases) == 1
    assert loaded.strategic_phases[0].status == ItemStatus.IN_PROGRESS

    # Modify and save again
    loaded.strategic_phases[0].status = ItemStatus.COMPLETED
    storage_manager.save_project(loaded)

    # Load and verify changes
    reloaded = storage_manager.load_project()
    assert reloaded.strategic_phases[0].status == ItemStatus.COMPLETED


def test_updated_at_timestamp(storage_manager):
    """Test that updated_at timestamp changes on save."""
    project = storage_manager.init_project("Test Project")
    original_updated = project.updated_at

    # Small delay to ensure timestamp difference
    import time

    time.sleep(0.01)

    # Save project
    storage_manager.save_project(project)

    # Load and check timestamp
    loaded = storage_manager.load_project()
    assert loaded.updated_at > original_updated
