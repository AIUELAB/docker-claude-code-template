#!/usr/bin/env python3
"""
AIUELAB Template CLI - Create Claude Code optimized projects

Usage:
    ./create-project.py                  # Interactive mode
    ./create-project.py list             # List available templates
    ./create-project.py new <template> <name> [--path <dir>]
"""

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

# Get the CLI directory and template directory
CLI_DIR = Path(__file__).parent.resolve()
REPO_ROOT = CLI_DIR.parent
TEMPLATES_DIR = REPO_ROOT / "templates"

# Template definitions (local templates)
TEMPLATES = {
    "swift-ios": {
        "name": "Swift iOS",
        "description": "Swift 6 + SwiftUI + Supabase + MVVM",
        "dir": "swift-ios",
        "tech": ["Swift 6", "SwiftUI", "Supabase", "XcodeGen"],
        "post_setup": "make init",
    },
    "laravel": {
        "name": "Laravel",
        "description": "Laravel 11 + PHP 8.3 + Supabase + Docker",
        "dir": "laravel",
        "tech": ["PHP 8.3", "Laravel 11", "Supabase", "Docker"],
        "post_setup": "make init",
    },
    "nextjs": {
        "name": "Next.js",
        "description": "Next.js 15 + TypeScript + TailwindCSS",
        "dir": "nextjs",
        "tech": ["Next.js 15", "TypeScript", "React 19", "TailwindCSS"],
        "post_setup": "npm install",
    },
    "python-cli": {
        "name": "Python CLI",
        "description": "Python CLI tool with uv + Ruff + pytest",
        "dir": "python-cli",
        "tech": ["Python 3.11+", "uv", "Ruff", "pytest"],
        "post_setup": "./scripts/setup.sh",
    },
}

# Aliases for backward compatibility
TEMPLATE_ALIASES = {
    "ios": "swift-ios",
    "python": "python-cli",
    "next": "nextjs",
}


# Colors for terminal output
class Colors:
    HEADER = "\033[95m"
    BLUE = "\033[94m"
    CYAN = "\033[96m"
    GREEN = "\033[92m"
    YELLOW = "\033[93m"
    RED = "\033[91m"
    ENDC = "\033[0m"
    BOLD = "\033[1m"
    DIM = "\033[2m"


def print_banner():
    """Print the CLI banner."""
    print(f"""
{Colors.CYAN}{Colors.BOLD}
╔═══════════════════════════════════════════════════════════╗
║     🚀 AIUELAB Template CLI - Claude Code Optimized       ║
╚═══════════════════════════════════════════════════════════╝
{Colors.ENDC}""")


def list_templates():
    """List all available templates."""
    print(f"\n{Colors.BOLD}Available Templates:{Colors.ENDC}\n")

    for key, template in TEMPLATES.items():
        # Check if template exists locally
        template_path = TEMPLATES_DIR / template["dir"]
        exists = "✓" if template_path.exists() else "✗"
        status_color = Colors.GREEN if template_path.exists() else Colors.RED

        print(f"  {Colors.GREEN}{key}{Colors.ENDC} {status_color}[{exists}]{Colors.ENDC}")
        print(f"    {template['description']}")
        print(f"    {Colors.DIM}Tech: {', '.join(template['tech'])}{Colors.ENDC}")
        print()

    # Show aliases
    print(f"{Colors.DIM}Aliases: ios→swift-ios, python→python-cli, next→nextjs{Colors.ENDC}\n")


def resolve_template(key: str) -> str:
    """Resolve template alias to actual template key."""
    return TEMPLATE_ALIASES.get(key, key)


def select_template_interactive():
    """Interactive template selection."""
    print(f"\n{Colors.BOLD}Select a template:{Colors.ENDC}\n")

    templates_list = list(TEMPLATES.items())
    for i, (key, template) in enumerate(templates_list, 1):
        print(f"  {Colors.CYAN}{i}{Colors.ENDC}. {template['name']}")
        print(f"     {template['description']}")
        print()

    while True:
        try:
            choice = input(f"{Colors.YELLOW}Enter number (1-{len(templates_list)}): {Colors.ENDC}")
            idx = int(choice) - 1
            if 0 <= idx < len(templates_list):
                return templates_list[idx][0]
        except (ValueError, EOFError):
            pass
        print(f"{Colors.RED}Invalid selection. Please try again.{Colors.ENDC}")


def get_project_name():
    """Get project name from user."""
    while True:
        try:
            name = input(f"\n{Colors.YELLOW}Project name: {Colors.ENDC}").strip()
        except EOFError:
            print(f"{Colors.RED}Input required. Exiting.{Colors.ENDC}")
            sys.exit(1)

        if name and name.replace("-", "").replace("_", "").isalnum():
            return name
        print(f"{Colors.RED}Invalid name. Use letters, numbers, hyphens, and underscores only.{Colors.ENDC}")


def get_project_path(name: str):
    """Get project path from user."""
    default_path = Path.cwd() / name
    try:
        path_input = input(
            f"{Colors.YELLOW}Project path [{default_path}]: {Colors.ENDC}"
        ).strip()
    except EOFError:
        path_input = ""

    if not path_input:
        return default_path
    return Path(path_input).expanduser().resolve()


def copy_template(template_key: str, dest_path: Path) -> bool:
    """Copy template from local templates directory."""
    template = TEMPLATES[template_key]
    source_path = TEMPLATES_DIR / template["dir"]

    if not source_path.exists():
        print(f"{Colors.RED}✗ Template not found: {source_path}{Colors.ENDC}")
        return False

    print(f"\n{Colors.CYAN}Copying {template['name']} template...{Colors.ENDC}")

    try:
        # Copy template directory
        shutil.copytree(
            source_path,
            dest_path,
            ignore=shutil.ignore_patterns(
                "__pycache__",
                "*.pyc",
                ".DS_Store",
                "DerivedData",
                "node_modules",
                ".git",
                "venv",
                ".venv",
            ),
        )

        print(f"{Colors.GREEN}✓ Template copied successfully{Colors.ENDC}")
        return True

    except Exception as e:
        print(f"{Colors.RED}✗ Failed to copy template: {e}{Colors.ENDC}")
        return False


def replace_placeholders(dest_path: Path, project_name: str):
    """Replace placeholder values in template files."""
    placeholders = {
        "{{PROJECT_NAME}}": project_name,
        "{{project_name}}": project_name.lower().replace("-", "_"),
        "{{ProjectName}}": project_name.replace("-", "").replace("_", "").title(),
        "MyApp": project_name.replace("-", "").replace("_", "").title(),
    }

    # Files to process
    extensions = {".md", ".json", ".yaml", ".yml", ".toml", ".py", ".swift", ".ts", ".tsx", ".php"}

    for file_path in dest_path.rglob("*"):
        if file_path.is_file() and file_path.suffix in extensions:
            try:
                content = file_path.read_text(encoding="utf-8")
                original = content

                for placeholder, value in placeholders.items():
                    content = content.replace(placeholder, value)

                if content != original:
                    file_path.write_text(content, encoding="utf-8")
            except (UnicodeDecodeError, PermissionError):
                continue


def initialize_git(dest_path: Path):
    """Initialize a new git repository."""
    print(f"{Colors.CYAN}Initializing git repository...{Colors.ENDC}")

    try:
        subprocess.run(
            ["git", "init"],
            cwd=dest_path,
            check=True,
            capture_output=True,
        )
        subprocess.run(
            ["git", "add", "."],
            cwd=dest_path,
            check=True,
            capture_output=True,
        )
        subprocess.run(
            ["git", "commit", "-m", "Initial commit from AIUELAB template"],
            cwd=dest_path,
            check=True,
            capture_output=True,
        )
        print(f"{Colors.GREEN}✓ Git repository initialized{Colors.ENDC}")
        return True
    except subprocess.CalledProcessError:
        print(f"{Colors.YELLOW}⚠ Git initialization skipped{Colors.ENDC}")
        return False


def create_project(template_key: str, name: str, path: Path = None):
    """Create a new project from template."""
    # Resolve alias
    template_key = resolve_template(template_key)

    if template_key not in TEMPLATES:
        print(f"{Colors.RED}Unknown template: {template_key}{Colors.ENDC}")
        print(f"Available: {', '.join(TEMPLATES.keys())}")
        return False

    template = TEMPLATES[template_key]
    dest_path = path or (Path.cwd() / name)

    if dest_path.exists():
        print(f"{Colors.RED}✗ Directory already exists: {dest_path}{Colors.ENDC}")
        return False

    print(f"\n{Colors.BOLD}Creating {template['name']} project: {name}{Colors.ENDC}")
    print(f"  Location: {dest_path}")

    # Copy template
    if not copy_template(template_key, dest_path):
        return False

    # Replace placeholders
    print(f"{Colors.CYAN}Configuring project...{Colors.ENDC}")
    replace_placeholders(dest_path, name)
    print(f"{Colors.GREEN}✓ Project configured{Colors.ENDC}")

    # Initialize git
    initialize_git(dest_path)

    # Print success message
    post_setup = template.get("post_setup", "")
    print(f"""
{Colors.GREEN}{Colors.BOLD}
╔═══════════════════════════════════════════════════════════╗
║                    ✓ Project Created!                     ║
╚═══════════════════════════════════════════════════════════╝
{Colors.ENDC}
{Colors.CYAN}Next steps:{Colors.ENDC}

  1. cd {dest_path.name}
  2. {post_setup}

{Colors.CYAN}Or open in Claude Code:{Colors.ENDC}

  claude {dest_path}
""")

    return True


def interactive_mode():
    """Run in interactive mode."""
    print_banner()

    try:
        template_key = select_template_interactive()
        name = get_project_name()
        path = get_project_path(name)

        create_project(template_key, name, path)
    except KeyboardInterrupt:
        print(f"\n{Colors.YELLOW}Cancelled.{Colors.ENDC}")
        sys.exit(0)


def main():
    parser = argparse.ArgumentParser(
        description="AIUELAB Template CLI - Create Claude Code optimized projects",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s                           # Interactive mode
  %(prog)s list                      # List templates
  %(prog)s new nextjs my-app         # Create Next.js project
  %(prog)s new python-cli my-tool    # Create Python CLI project
  %(prog)s new swift-ios MyApp --path ~/Projects/MyApp
        """,
    )

    subparsers = parser.add_subparsers(dest="command")

    # List command
    subparsers.add_parser("list", help="List available templates")

    # New command
    all_choices = list(TEMPLATES.keys()) + list(TEMPLATE_ALIASES.keys())
    new_parser = subparsers.add_parser("new", help="Create a new project")
    new_parser.add_argument("template", choices=all_choices, help="Template to use")
    new_parser.add_argument("name", help="Project name")
    new_parser.add_argument("--path", "-p", help="Project path (default: ./<name>)")

    args = parser.parse_args()

    if args.command == "list":
        print_banner()
        list_templates()
    elif args.command == "new":
        print_banner()
        path = Path(args.path) if args.path else None
        create_project(args.template, args.name, path)
    else:
        interactive_mode()


if __name__ == "__main__":
    main()
