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

# Template definitions
TEMPLATES = {
    "nextjs": {
        "name": "Next.js",
        "description": "Next.js 15 + TypeScript + TailwindCSS",
        "repo": "https://github.com/AIUELAB/nextjs-claude-code-template.git",
        "tech": ["Next.js 15", "TypeScript", "React 19", "TailwindCSS"],
    },
    "laravel": {
        "name": "Laravel",
        "description": "Laravel 11 + PHP 8.3 + Docker",
        "repo": "https://github.com/AIUELAB/laravel-claude-code-template.git",
        "tech": ["PHP 8.3", "Laravel 11", "MySQL", "Docker"],
    },
    "ios": {
        "name": "iOS",
        "description": "Swift 6 + SwiftUI + MVVM",
        "repo": "https://github.com/AIUELAB/ios-claude-code-template.git",
        "tech": ["Swift 6", "SwiftUI", "MVVM", "XcodeGen"],
    },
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
        print(f"  {Colors.GREEN}{key}{Colors.ENDC}")
        print(f"    {template['description']}")
        print(f"    Tech: {', '.join(template['tech'])}")
        print()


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
        except ValueError:
            pass
        print(f"{Colors.RED}Invalid selection. Please try again.{Colors.ENDC}")


def get_project_name():
    """Get project name from user."""
    while True:
        name = input(f"\n{Colors.YELLOW}Project name: {Colors.ENDC}").strip()
        if name and name.replace("-", "").replace("_", "").isalnum():
            return name
        print(f"{Colors.RED}Invalid name. Use letters, numbers, hyphens, and underscores only.{Colors.ENDC}")


def get_project_path(name: str):
    """Get project path from user."""
    default_path = Path.cwd() / name
    path_input = input(
        f"{Colors.YELLOW}Project path [{default_path}]: {Colors.ENDC}"
    ).strip()
    
    if not path_input:
        return default_path
    return Path(path_input).expanduser().resolve()


def clone_template(template_key: str, dest_path: Path):
    """Clone template from GitHub."""
    template = TEMPLATES[template_key]
    repo_url = template["repo"]
    
    print(f"\n{Colors.CYAN}Cloning {template['name']} template...{Colors.ENDC}")
    
    try:
        subprocess.run(
            ["git", "clone", "--depth", "1", repo_url, str(dest_path)],
            check=True,
            capture_output=True,
            text=True,
        )
        
        # Remove .git directory to start fresh
        git_dir = dest_path / ".git"
        if git_dir.exists():
            shutil.rmtree(git_dir)
        
        print(f"{Colors.GREEN}✓ Template cloned successfully{Colors.ENDC}")
        return True
        
    except subprocess.CalledProcessError as e:
        print(f"{Colors.RED}✗ Failed to clone template: {e.stderr}{Colors.ENDC}")
        return False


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


def run_setup(dest_path: Path):
    """Run the template setup script if available."""
    setup_script = dest_path / "scripts" / "setup-project.sh"

    if setup_script.exists():
        print(f"\n{Colors.CYAN}Running setup script...{Colors.ENDC}")
        try:
            run_setup_input = input(f"{Colors.YELLOW}Run interactive setup? [Y/n]: {Colors.ENDC}").strip().lower()
        except EOFError:
            # Non-interactive environment, skip setup
            print(f"{Colors.YELLOW}⚠ Non-interactive mode, skipping setup script{Colors.ENDC}")
            print(f"{Colors.CYAN}Run 'make init' in the project directory to set up later{Colors.ENDC}")
            return False

        if run_setup_input != "n":
            try:
                subprocess.run(
                    ["bash", str(setup_script)],
                    cwd=dest_path,
                    check=True,
                )
                return True
            except subprocess.CalledProcessError:
                print(f"{Colors.YELLOW}⚠ Setup script encountered issues{Colors.ENDC}")

    return False


def create_project(template_key: str, name: str, path: Path = None):
    """Create a new project from template."""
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
    
    # Clone template
    if not clone_template(template_key, dest_path):
        return False
    
    # Initialize git
    initialize_git(dest_path)
    
    # Print success message
    print(f"""
{Colors.GREEN}{Colors.BOLD}
╔═══════════════════════════════════════════════════════════╗
║                    ✓ Project Created!                     ║
╚═══════════════════════════════════════════════════════════╝
{Colors.ENDC}
{Colors.CYAN}Next steps:{Colors.ENDC}

  1. cd {dest_path}
  2. make init          # Run interactive setup
  3. make run           # Start development

{Colors.CYAN}Or open in Claude Code:{Colors.ENDC}

  claude {dest_path}
""")
    
    # Offer to run setup
    run_setup(dest_path)
    
    return True


def interactive_mode():
    """Run in interactive mode."""
    print_banner()
    
    template_key = select_template_interactive()
    name = get_project_name()
    path = get_project_path(name)
    
    create_project(template_key, name, path)


def main():
    parser = argparse.ArgumentParser(
        description="AIUELAB Template CLI - Create Claude Code optimized projects",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s                           # Interactive mode
  %(prog)s list                      # List templates
  %(prog)s new nextjs my-app         # Create Next.js project
  %(prog)s new ios MyApp --path ~/Projects/MyApp
        """,
    )
    
    subparsers = parser.add_subparsers(dest="command")
    
    # List command
    subparsers.add_parser("list", help="List available templates")
    
    # New command
    new_parser = subparsers.add_parser("new", help="Create a new project")
    new_parser.add_argument("template", choices=TEMPLATES.keys(), help="Template to use")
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
