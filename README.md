# Prism Project Manager

> A hierarchical terminal-based project management tool for developers who live in the command line.

[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

## 🎯 What is Prism?

Prism is a CLI-based project management tool that breaks down large projects into increasingly granular tasks using a filesystem-like hierarchy. If you're comfortable with `git`, `cd`, and `ls`, you'll feel right at home with Prism.

### Key Features

- **📊 5-Level Hierarchy**: Phase → Milestone → Block → Task → Subtask
- **🗂️ Path-Based Navigation**: Use filesystem-like paths (`pre-alpha/auth/api-router/user-crud`)
- **🔍 Smart Path Resolution**: Supports relative paths, shortcuts, and special symbols
- **💡 Orphan System**: Capture ideas before you know where they belong
- **💾 Single JSON File**: Git-friendly storage with Pydantic validation
- **🚀 Git-like Workflow**: Works from any subdirectory in your project
- **⚡ Fast & Lightweight**: Pure Python, minimal dependencies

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

### 2. Add Structure
```bash
# Navigate to a phase
prism nav pre-alpha

# Add a milestone
prism add auth "Authentication & Users"

# Navigate to the milestone
prism nav auth

# Add a block
prism add api-router "API Router Implementation"
```

### 3. Work with Tasks
```bash
# Navigate to the block
prism nav api-router

# Add tasks
prism add user-crud "User CRUD Endpoints"
prism add user-settings "User Settings API"

# Start working on a task
prism start user-crud

# View current location
prism path
# Output: pre-alpha/auth/api-router

# Complete the task
prism complete user-crud
```

### 4. View Your Progress
```bash
# List current items
prism list

# Show full project tree
prism tree ~

# Navigate to next task
prism nav >
```

## 💡 Concepts

### Hierarchy Levels

Prism organizes projects into five levels of granularity:

```
Project
├── Phases         (Planning, Pre-Alpha, Alpha, Beta, Release)
│   ├── Milestones (Major feature groupings)
│   │   ├── Blocks (Feature components)
│   │   │   ├── Tasks (Actual work items)
│   │   │   │   └── Subtasks (Checklist items)
```

#### 1. **Phase** - Development stages
- `planning`: Requirements, design, architecture
- `pre-alpha`: Core functionality development
- `alpha`: Feature completion
- `beta`: UX polish and bug fixes
- `release`: Post-release updates

#### 2. **Milestone** - Major feature groupings
- Example: "Authentication System", "Database Layer", "API Development"

#### 3. **Block** - Feature components
- Example: "User Models", "API Router", "Middleware"

#### 4. **Task** - Actual work items
- Example: "Implement User CRUD", "Add Authentication Middleware"

#### 5. **Subtask** - Checklist items and reminders
- Example: "Write tests", "Add documentation", "Update README"

### Orphans

**Orphans** are task ideas that don't yet have a parent block. They're perfect for:
- Capturing ideas during development
- Noting future improvements
- Storing suggestions from testing

You can "foster" orphans into the project tree when you're ready to work on them.

### Path System

Prism uses filesystem-like paths to reference items:

```bash
# Full path
pre-alpha/auth/api-router/user-crud

# Relative to current location
./user-crud
../testing/unit-tests

# Special symbols
~       # Project root
.       # Current location
..      # Parent
>       # Next sibling
<       # Previous sibling
>>      # Next incomplete sibling
```

## 📚 Command Reference

### Project Management

| Command | Description |
|---------|-------------|
| `prism init <name>` | Initialize a new project |
| `prism info` | Show project information |

### Navigation

| Command | Description |
|---------|-------------|
| `prism nav <path>` | Navigate to a path |
| `prism nav ~` | Go to project root |
| `prism nav ..` | Go up one level |
| `prism nav >` | Go to next sibling |
| `prism nav <` | Go to previous sibling |
| `prism path` | Show current path |
| `prism back` | Return to previous location |

### Viewing

| Command | Description |
|---------|-------------|
| `prism list [-p path]` | List items at path |
| `prism list --status pending` | Filter by status |
| `prism list --type task` | Filter by type |
| `prism tree [-p path]` | Show tree structure |
| `prism tree --depth 2` | Limit tree depth |
| `prism show [-p path]` | Show item details |

### CRUD Operations

| Command | Description |
|---------|-------------|
| `prism add <name> [-p path]` | Add new item |
| `prism edit [-p path]` | Edit item |
| `prism del [-p path]` | Delete item (with confirmation) |
| `prism del -p <path> -f` | Force delete without confirmation |
| `prism move <to-path>` | Move current item |
| `prism move <from> <to>` | Move item to new location |

### Status Management

| Command | Description |
|---------|-------------|
| `prism start [-p path]` | Mark as in-progress |
| `prism complete [-p path]` | Mark as completed |
| `prism block [-p path]` | Mark as blocked |
| `prism unblock [-p path]` | Unblock item |
| `prism status [-p path]` | Show status overview |

### Orphan Management

| Command | Description |
|---------|-------------|
| `prism orphan add <name>` | Create orphan idea |
| `prism orphan list` | List all orphans |
| `prism orphan show <slug>` | Show orphan details |
| `prism orphan foster <orphan> <path>` | Adopt orphan into tree |
| `prism orphan foster <orphan> <path> --as <slug>` | Foster with new name |
| `prism orphan del <slug>` | Delete orphan |

## 🛤️ Path System

### Absolute Paths
```bash
# Full path from root
prism show pre-alpha/auth/api-router/user-crud
```

### Relative Paths
```bash
# Relative to current location
prism show ./user-crud
prism show ../testing/unit-tests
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

### Example 1: Starting a Web Application

```bash
# Initialize
prism init "My Web App"

# Set up structure
prism nav pre-alpha
prism add backend "Backend Development"
prism add frontend "Frontend Development"

# Work on backend
prism nav backend
prism add api "REST API"
prism add database "Database Layer"
prism add auth "Authentication"

# Add tasks to auth
prism nav auth
prism add user-models "User Data Models"
prism add jwt-tokens "JWT Token Implementation"
prism add middleware "Auth Middleware"

# Start working
prism start user-models
prism complete user-models
prism nav >
prism start jwt-tokens
```

### Example 2: Using Orphans

```bash
# Capture an idea while working
prism orphan add "Add rate limiting to API"
prism orphan add "Implement caching layer"
prism orphan add "Add API documentation"

# Later, view orphans
prism orphan list

# Foster an orphan when ready
prism nav pre-alpha/backend/api
prism orphan foster rate-limiting middleware
# Creates: pre-alpha/backend/api/middleware/rate-limiting
```

### Example 3: Viewing Progress

```bash
# See full project tree
prism tree ~

# See just pre-alpha phase
prism tree -p pre-alpha

# List incomplete tasks
prism list --status pending --type task

# Show blocked items
prism list --status blocked

# Navigate through incomplete work
prism nav >>  # Jump to next incomplete item
```

### Example 4: Status Workflow

```bash
# Current location: pre-alpha/auth/api-router

# Start working on current item
prism start .

# Block with reason
prism block . "Waiting for database schema"

# Unblock later
prism unblock .

# Complete
prism complete .

# Check status of parent
prism status -p ..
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
- Complete hierarchy (phases → milestones → blocks → tasks → subtasks)
- Orphaned tasks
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
│   ├── models.py       # Pydantic data models
│   ├── core.py         # Business logic
│   ├── storage.py      # JSON persistence
│   ├── navigation.py   # Navigation system
│   ├── path_resolver.py # Path resolution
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

1. Fork the repository
2. Create your feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add some amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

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