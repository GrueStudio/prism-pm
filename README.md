# Prism Project Manager

> A hierarchical terminal-based project management tool for developers who live in the command line.

[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![License: GPL3.0](https://img.shields.io/badge/License-GPL3.0-yellow.svg)](https://opensource.org/licenses/MIT)

## 🎯 What is Prism?



Prism is a CLI-based project management tool that helps you manage your projects with a streamlined 3-level execution hierarchy and decoupled strategic planning. If you're comfortable with `git`, `cd`, and `ls`, you'll feel right at home with Prism.



### Key Features







-   **📊 3-Level Execution Hierarchy**: Objective → Deliverable → Action



-   **⭐ Decoupled Strategic Planning**: Define project-level Strategic Phases and Milestones separately from the execution hierarchy, with flexible linking and clear archiving of past strategic alignments.



-   **📚 Archived Strategic Data**: View past Strategic Phases and Milestones, complete with the execution hierarchy (Objectives, Deliverables, Actions) that was completed under them.



-   **🗂️ Path-Based Navigation**: Use filesystem-like paths (`feature-x/backend/database-schema`)



-   **🔍 Smart Path Resolution**: Supports relative paths, shortcuts, and special symbols



-   **💾 Single JSON File**: Git-friendly storage with Pydantic validation



-   **🚀 Git-like Workflow**: Works from any subdirectory in your project



-   **⚡ Fast & Lightweight**: Pure Python, minimal dependencies

## 📖 Table of Contents

- [Installation](#installation)
- [Quick Start](#quick-start)
- [Concepts](#concepts)
- [Command Reference](#command-reference)
- [Path System](#path-system)
- [Examples](#examples)
- [Development](#development)
- [License](#license)

## 🚀 Installation

### From PyPI (Coming Soon)
```bash
pip install prism-pm
```

### From Source (Current)
```bash
# Clone the repository
git clone https://github.com/yourusername/prism-project-manager.git
cd prism-project-manager

# Install in editable mode
pip install -e .

# Or with development dependencies
pip install -e ".[dev]"
```

### Verify Installation
```bash
prism --version
prism --help
```

## ⚡ Quick Start

### 1. Initialize a Project
```bash
# Create a new project
prism init my-awesome-app

# Check project info
prism info
```

### 2. Define Strategic Goals
```bash
# Add strategic phases
prism project add-strategic-phase --name "Discovery" --description "Initial research and design"
prism project add-strategic-phase --name "Development Alpha" --description "Core feature implementation"

# Add strategic milestones, optionally linking to phases
prism project add-strategic-milestone --name "Architecture Approved" --description "Finalized system architecture" --link-to-phase "discovery"
prism project add-strategic-milestone --name "Core API Complete" --description "All essential API endpoints are functional" --link-to-phase "development-alpha"

# Set the current strategic alignment for the project
prism project set-current-strategic --phase "discovery" --milestone "architecture-approved"
```

### 3. Add Execution Structure
```bash
# Add top-level objectives (optionally linked to current strategic milestone)
prism add objective --name "Implement User Auth" --description "Develop full user authentication system" --link-to-milestone "architecture-approved"

# Navigate into an objective
prism nav implement-user-auth

# Add deliverables
prism add deliverable --name "User Model & Schema" --description "Design and implement database schema for users"
prism add deliverable --name "Login Endpoint" --description "Create API endpoint for user login"

# Navigate into a deliverable
prism nav user-model-schema

# Add actions
prism add action --name "Define Pydantic models"
prism add action --name "Create SQLAlchemy models"
prism add action --name "Run database migrations"
```

### 4. Work with Execution Items
```bash
# Start working on an action
prism start define-pydantic-models

# View current location
prism path
# Output: implement-user-auth/user-model-schema

# Complete the action
prism complete define-pydantic-models
```

### 5. View Your Progress
```bash
# List current items
prism list

# Show full project tree
prism tree ~

# Navigate to next incomplete action
prism nav >>
```

## 💡 Concepts

### Execution Hierarchy

Prism organizes project *execution* into three levels of granularity, designed for actionable, day-to-day work:

```
Project
├── Objectives (Major goals or features)
│   ├── Deliverables (Specific outputs or components to achieve an objective)
│   │   └── Actions (Small, atomic steps to complete a deliverable)
```

#### 1. **Objective** - Major goals or features
- Example: "Implement User Authentication", "Build Core API", "Integrate Payment Gateway"

#### 2. **Deliverable** - Specific outputs or components
- Example: "User Model & Schema", "Login Endpoint", "JWT Token Generation", "Stripe API Integration"

#### 3. **Action** - Small, atomic steps
- Example: "Define user Pydantic model", "Write unit tests for login endpoint", "Configure Stripe webhook"

### Strategic Planning (Decoupled)

While the execution hierarchy focuses on immediate tasks, Prism allows for decoupled *strategic planning* using **Strategic Phases** and **Strategic Milestones**. These are project-level descriptors that provide long-term context.

```
Project
├── Strategic Phases (Broad stages of the project lifecycle)
│
└── Strategic Milestones (Key checkpoints or achievements)
```

#### 1. **Strategic Phase** - Broad stages of the project lifecycle
- Example: "Discovery", "Design", "Development Alpha", "Beta Testing", "Launch"
- A project can be aligned with a `current_strategic_phase`.
- **Archiving**: When a new Strategic Phase is set as current, the previously current phase (if any) is automatically completed and archived. All milestones linked to the archived phase are also completed and archived.

#### 2. **Strategic Milestone** - Key checkpoints or achievements
- Example: "Architecture Approved", "API Spec Finalized", "All Tests Pass", "User Acceptance Complete"
- A project can be aligned with a `current_strategic_milestone`.
- **Archiving**: When a new Strategic Milestone is set as current, the previously current milestone (if any) is automatically completed and archived.
- **Linking**: `Objectives` can be optionally linked to a `Strategic Milestone` for contextual alignment. Similarly, `Strategic Milestones` can be linked to a `Strategic Phase`. These links are crucial for viewing archived data, as the execution hierarchy (Objectives, Deliverables, Actions) linked to a Milestone (and indirectly, to a Phase) at the time of its completion is captured and associated with the archived strategic item.

## 📚 Command Reference

### Project Management

| Command | Description |
|---------|-------------|
| `prism init <name>` | Initialize a new project |
| `prism info` | Show project information |

### Strategic Planning Management

| Command | Description |
|---------|-------------|
| `prism project add-strategic-phase <name> [-d desc]` | Add a new strategic phase |
| `prism project get-strategic-phase <slug>` | Get a strategic phase by slug |
| `prism project update-strategic-phase <slug> [-n name] [-d desc]` | Update a strategic phase |
| `prism project del-strategic-phase <slug>` | Delete a strategic phase |
| `prism project add-strategic-milestone <name> [-d desc] [--link-to-phase phase_slug]` | Add a new strategic milestone |
| `prism project get-strategic-milestone <slug>` | Get a strategic milestone by slug |
| `prism project update-strategic-milestone <slug> [-n name] [-d desc]` | Update a strategic milestone |
| `prism project del-strategic-milestone <slug>` | Delete a strategic milestone |
| `prism project set-current-strategic [--phase phase_slug] [--milestone milestone_slug]` | Set current project strategic alignment |
| `prism project show-strategy` | Show current project strategic phases and milestones |

### Navigation

| Command | Description |
|---------|-------------|
| `prism nav <path>` | Navigate to a path within the execution hierarchy |
| `prism nav ~` | Go to project root (Execution) |
| `prism nav ..` | Go up one level in execution hierarchy |
| `prism nav >` | Go to next sibling in execution hierarchy |
| `prism nav <` | Go to previous sibling in execution hierarchy |
| `prism nav >>` | Go to next incomplete sibling |
| `prism path` | Show current execution path |
| `prism back` | Return to previous execution location |

### Viewing

| Command | Description |
|---------|-------------|
| `prism list [-p path]` | List items at current or specified execution path |
| `prism list --status pending` | Filter execution items by status |
| `prism list --type objective` | Filter execution items by type (objective, deliverable, action) |
| `prism tree [-p path]` | Show execution tree structure |
| `prism tree --depth 2` | Limit execution tree depth |
| `prism show [-p path]` | Show execution item details |
| `prism strategic-archive` | Show archived strategic phases and milestones with their execution hierarchies |

### CRUD Operations (Execution Hierarchy)

| Command | Description |
|---------|-------------|
| `prism add objective <name> [-d desc] [--link-to-milestone milestone_slug]` | Add new objective |
| `prism add deliverable <name> [-d desc]` | Add new deliverable to current objective |
| `prism add action <name> [-d desc]` | Add new action to current deliverable |
| `prism edit [-p path]` | Edit item at path |
| `prism del [-p path]` | Delete item (with confirmation) |
| `prism del -p <path> -f` | Force delete without confirmation |
| `prism move <to-path>` | Move current execution item |
| `prism move <from> <to>` | Move execution item to new location |

### Status Management (Execution Hierarchy)

| Command | Description |
|---------|-------------|
| `prism start [-p path]` | Mark execution item as in-progress |
| `prism complete [-p path]` | Mark execution item as completed |
| `prism block [-p path] [-r reason]` | Mark execution item as blocked with reason |
| `prism unblock [-p path]` | Unblock execution item |
| `prism status [-p path]` | Show status overview, current strategic context, and current execution hierarchy |



## 🛤️ Path System

### Absolute Paths
```bash
# Full path from root
prism show implement-user-auth/user-model-schema/define-pydantic-models
```

### Relative Paths
```bash
# Relative to current location
prism show ./define-pydantic-models
prism show ../login-endpoint
```

### Special Symbols
```bash
# Root
prism tree ~

# Navigate up
prism nav ..
prism nav ../..

# Sibling navigation
prism nav >   # Next sibling
prism nav <   # Previous sibling
prism nav >>  # Next incomplete sibling

# Use in commands
prism show -p >     # Show next sibling
prism list -p ..    # List parent's children
```

## 📝 Examples

### Example 1: Starting a Web Application (New Hybrid Workflow)

```bash
# Initialize
prism init "My Web App"

# Define strategic phases and set current strategic alignment
prism project add-strategic-phase --name "Discovery" --description "Initial phase for research and design"
prism project add-strategic-phase --name "Development" --description "Core development work"
prism project add-strategic-milestone --name "MVP Feature Complete" --description "All MVP features are implemented" --link-to-phase "development"
prism project set-current-strategic --phase "development" --milestone "mvp-feature-complete"

# Add top-level objectives (optionally linking to the current strategic milestone)
prism add objective --name "Backend Development" --description "Implement backend services" --link-to-milestone "mvp-feature-complete"
prism add objective --name "Frontend Development" --description "Develop user interface" --link-to-milestone "mvp-feature-complete"

# Work on backend objective
prism nav backend-development
prism add deliverable --name "REST API"
prism add deliverable --name "Database Layer"
prism add deliverable --name "Authentication Module"

# Add actions to the authentication module deliverable
prism nav authentication-module
prism add action --name "Implement User Model"
prism add action --name "Create Login Endpoint"
prism add action --name "Integrate JWT Tokens"

# Start working
prism start implement-user-model
prism complete implement-user-model
prism nav > # Move to next action
prism start create-login-endpoint
```

### Example 2: Viewing Progress

```bash
# See full execution tree
prism tree ~

# See just the "Backend Development" objective
prism tree -p backend-development

# List incomplete deliverables
prism list --status pending --type deliverable

# Show blocked actions
prism list --status blocked --type action

# Navigate through incomplete work
prism nav >>  # Jump to next incomplete item

# Show project's strategic overview
prism project show-strategy
```

### Example 3: Status Workflow

```bash
# Current location: backend-development/authentication-module

# Start working on current item
prism start .

# Block with reason
prism block . "Waiting for frontend API definitions"

# Unblock later
prism unblock .

# Complete
prism complete .

# Check current overall status (no archived data)
prism status

# View archived strategic data
prism strategic-archive
```

## 🏗️ Project Structure

When you initialize a Prism project, it creates a `.prism/` directory:

```
your-project/
├── .prism/
│   └── project.json    # All project data
├── src/
├── tests/
└── docs/
```

The `project.json` file contains:
- Project settings and metadata
- Strategic phases and milestones
- Execution hierarchy (objectives → deliverables → actions)
- Navigation state

### Git-Like Project Detection

Prism searches up the directory tree to find `.prism/`, so you can run commands from anywhere in your project:

```bash
cd ~/projects/my-app/src/api/routes
prism list  # Works! Finds project root automatically
```

## 🔮 Future Features

Prism is under active development. Planned features include:

- **Bug Tracking**: Integrate bug management with severity levels
- **Time Tracking**: Self-reported time tracking and estimates
- **Distributed Sync**: Git-like push/pull for team collaboration
- **Search**: Full-text search across all items
- **Tags**: Cross-cutting concern tagging
- **Dependencies**: Task dependency management
- **Export**: Export to Markdown, HTML, PDF
- **Shell Completion**: Bash/Zsh completion scripts

## 🛠️ Development

### Setting Up Development Environment

```bash
# Clone the repository
git clone https://github.com/yourusername/prism-project-manager.git
cd prism-project-manager

# Install with dev dependencies
pip install -e ".[dev]"

# Run tests
pytest

# Run tests with coverage
pytest --cov=prism --cov-report=term-missing

# Format code
black prism/

# Lint
ruff check prism/

# Type check
mypy prism/
```

### Project Structure

```
prism-project-manager/
├── prism/              # Main package
│   ├── cli.py          # Click CLI commands
│   ├── models.py       # Pydantic data models (Execution hierarchy & Strategic planning)
│   ├── core.py         # Business logic (Execution & Strategic operations)
│   ├── storage.py      # JSON persistence
│   ├── navigation.py   # Navigation system (Execution hierarchy traversal)
│   └── utils.py        # Utilities
└── tests/              # Test suite
```

### Running Tests

```bash
# All tests
pytest

# Specific test file
pytest tests/test_models.py

# With coverage
pytest --cov=prism

# Verbose output
pytest -v
```

## 🤝 Contributing

Contributions are welcome! Please feel free to submit a Pull Request. For major changes, please open an issue first to discuss what you would like to change.

## 📄 License

This project is licensed under the GPL 3.0 License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- Inspired by the need for a developer-friendly CLI project manager
- Built with [Click](https://click.palletsprojects.com/) for the CLI
- Data validation powered by [Pydantic](https://docs.pydantic.dev/)

## 📞 Support

- **Issues**: [GitHub Issues](https://github.com/yourusername/prism-project-manager/issues)
- **Documentation**: [GitHub Wiki](https://github.com/yourusername/prism-project-manager/wiki)
- **Discussions**: [GitHub Discussions](https://github.com/yourusername/prism-project-manager/discussions)

---

**Made with ❤️ for developers who live in the terminal**
