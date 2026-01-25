"""Storage layer for project persistence using JSON."""

import json
from datetime import datetime
from pathlib import Path
from typing import Optional

from pydantic import ValidationError

from prism.models import NavigationState, PrismProject


class StorageError(Exception):
    """Base exception for storage-related errors."""

    pass


class ProjectNotFoundError(StorageError):
    """Raised when no project file is found."""

    pass


class StorageManager:
    """Manages project persistence to/from JSON files."""

    PROJECT_DIR = ".prism"
    PROJECT_FILE = "project.json"

    def __init__(self, start_path: Optional[Path] = None):
        """
        Initialize storage manager.

        Args:
            start_path: Starting directory for project search (defaults to cwd)
        """
        self.start_path = start_path or Path.cwd()
        self._project_root: Optional[Path] = None

    def find_project_root(self) -> Optional[Path]:
        """
        Search for .prism directory starting from current directory and moving up.
        Similar to how git finds .git directory.

        Returns:
            Path to directory containing .prism, or None if not found
        """
        current = self.start_path.resolve()

        # Search up the directory tree
        while True:
            prism_dir = current / self.PROJECT_DIR
            if prism_dir.exists() and prism_dir.is_dir():
                self._project_root = current
                return current

            # Move to parent directory
            parent = current.parent
            if parent == current:  # Reached filesystem root
                break
            current = parent

        return None

    def get_project_file_path(self) -> Path:
        """
        Get the path to the project.json file.

        Returns:
            Path to project.json

        Raises:
            ProjectNotFoundError: If no project root is found
        """
        if not self._project_root:
            root = self.find_project_root()
            if not root:
                raise ProjectNotFoundError(
                    "No .prism directory found. Initialize a project with 'prism init'"
                )

        return self._project_root / self.PROJECT_DIR / self.PROJECT_FILE

    def project_exists(self) -> bool:
        """Check if a project exists in current or parent directories."""
        try:
            path = self.get_project_file_path()
            return path.exists()
        except ProjectNotFoundError:
            return False

    def load_project(self) -> PrismProject:
        """
        Load project from JSON file with Pydantic validation.

        Returns:
            Validated PrismProject instance

        Raises:
            ProjectNotFoundError: If project file not found
            StorageError: If JSON is invalid or validation fails
        """
        project_path = self.get_project_file_path()

        if not project_path.exists():
            raise ProjectNotFoundError(f"Project file not found: {project_path}")

        try:
            with open(project_path, "r", encoding="utf-8") as f:
                data = json.load(f)

            # Validate and parse with Pydantic
            project = PrismProject.model_validate(data)
            return project

        except json.JSONDecodeError as e:
            raise StorageError(f"Invalid JSON in project file: {e}")
        except ValidationError as e:
            raise StorageError(f"Project validation failed: {e}")
        except Exception as e:
            raise StorageError(f"Failed to load project: {e}")

    def save_project(self, project: PrismProject) -> None:
        """
        Save project to JSON file with Pydantic serialization.

        Args:
            project: PrismProject instance to save

        Raises:
            StorageError: If save operation fails
        """
        project_path = self.get_project_file_path()

        try:
            # Ensure .prism directory exists
            project_path.parent.mkdir(parents=True, exist_ok=True)

            # Update the project's updated_at timestamp
            project.updated_at = datetime.now()

            # Serialize with Pydantic
            data = project.model_dump(mode="json", exclude_none=False)

            # Write to file with pretty formatting
            with open(project_path, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
                f.write("\n")  # Add trailing newline for git-friendliness

        except Exception as e:
            raise StorageError(f"Failed to save project: {e}")

    def init_project(
        self,
        name: str,
        description: Optional[str] = None,
        target_dir: Optional[Path] = None,
    ) -> PrismProject:
        """
        Initialize a new project in the specified directory.

        Args:
            name: Project name
            description: Optional project description
            target_dir: Directory to initialize in (defaults to current directory)

        Returns:
            New PrismProject instance

        Raises:
            StorageError: If project already exists or initialization fails
        """
        target = target_dir or self.start_path
        prism_dir = target / self.PROJECT_DIR

        # Check if project already exists
        if prism_dir.exists():
            raise StorageError(
                f"Project already exists at {target}. "
                "Use a different directory or remove existing .prism folder."
            )

        # Create new project with default structure
        project = PrismProject(
            name=name,
            description=description,
            phases=[],
            orphans=[],
            navigation=NavigationState(current_path=None, history=[]),
        )

        # Update internal state
        self._project_root = target

        # Save the project
        self.save_project(project)

        return project

    def backup_project(self, backup_path: Optional[Path] = None) -> Path:
        """
        Create a backup copy of the project file.

        Args:
            backup_path: Optional custom backup location

        Returns:
            Path to backup file

        Raises:
            StorageError: If backup fails
        """
        project_path = self.get_project_file_path()

        if backup_path is None:
            # Default: create timestamped backup in same directory
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            backup_path = project_path.parent / f"project.backup.{timestamp}.json"

        try:
            import shutil

            shutil.copy2(project_path, backup_path)
            return backup_path
        except Exception as e:
            raise StorageError(f"Failed to create backup: {e}")
