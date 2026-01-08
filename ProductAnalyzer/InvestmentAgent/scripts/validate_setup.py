#!/usr/bin/env python
"""
Setup validation script.
Checks if all requirements are met for running the Investment Agent.
"""

import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from rich.console import Console
from rich.table import Table
from rich.panel import Panel

console = Console()


def check_dependencies():
    """Check if all required Python packages are installed."""
    console.print("\n[bold cyan]Checking Dependencies...[/bold cyan]")

    required_packages = [
        "langchain",
        "langgraph",
        "openai",
        "sqlalchemy",
        "pandas",
        "yfinance",
        "matplotlib",
        "pydantic",
        "loguru",
        "rich"
    ]

    missing = []
    installed = []

    for package in required_packages:
        try:
            __import__(package.replace("-", "_"))
            installed.append(package)
            console.print(f"  ✓ {package}", style="green")
        except ImportError:
            missing.append(package)
            console.print(f"  ✗ {package}", style="red")

    if missing:
        console.print(f"\n[red]Missing packages: {', '.join(missing)}[/red]")
        console.print("[yellow]Run: pip install -r requirements.txt[/yellow]")
        return False
    else:
        console.print(f"\n[green]All {len(installed)} required packages installed ✓[/green]")
        return True


def check_env_file():
    """Check if .env file exists and has required variables."""
    console.print("\n[bold cyan]Checking Environment Variables...[/bold cyan]")

    env_file = Path(".env")

    if not env_file.exists():
        console.print("  [red]✗ .env file not found[/red]")
        console.print("  [yellow]Run: cp .env.example .env[/yellow]")
        return False

    console.print("  [green]✓ .env file exists[/green]")

    # Check if required variables are set
    required_vars = ["OPENAI_API_KEY", "ALPHA_VANTAGE_API_KEY"]
    env_content = env_file.read_text()

    missing_vars = []
    for var in required_vars:
        if f"{var}=" in env_content and "your-" not in env_content.lower():
            console.print(f"  [green]✓ {var} is set[/green]")
        else:
            console.print(f"  [yellow]⚠ {var} needs configuration[/yellow]")
            missing_vars.append(var)

    if missing_vars:
        console.print(f"\n[yellow]Configure these in .env: {', '.join(missing_vars)}[/yellow]")
        return False

    return True


def check_config_files():
    """Check if configuration files exist."""
    console.print("\n[bold cyan]Checking Configuration Files...[/bold cyan]")

    config_files = [
        ("config/settings.py", "Settings module"),
        ("config/portfolio_config.yaml", "Portfolio configuration"),
    ]

    all_exist = True
    for file_path, description in config_files:
        if Path(file_path).exists():
            console.print(f"  [green]✓ {description}[/green]")
        else:
            console.print(f"  [red]✗ {description} missing[/red]")
            all_exist = False

    return all_exist


def check_database():
    """Check if database can be initialized."""
    console.print("\n[bold cyan]Checking Database...[/bold cyan]")

    try:
        from src.data.database import get_database
        from config.settings import app_settings

        db_path = Path(app_settings.database_path)

        if db_path.exists():
            size_kb = db_path.stat().st_size / 1024
            console.print(f"  [green]✓ Database exists ({size_kb:.2f} KB)[/green]")
        else:
            console.print("  [yellow]⚠ Database not initialized[/yellow]")
            console.print("  [yellow]Run: python scripts/init_database.py[/yellow]")
            return False

        # Try to connect
        db = get_database()
        with db.session_scope() as session:
            # Test query
            from src.data.models import Transaction
            count = session.query(Transaction).count()
            console.print(f"  [green]✓ Database connection OK ({count} transactions)[/green]")

        return True

    except Exception as e:
        console.print(f"  [red]✗ Database error: {e}[/red]")
        return False


def check_directory_structure():
    """Check if all required directories exist."""
    console.print("\n[bold cyan]Checking Directory Structure...[/bold cyan]")

    required_dirs = [
        "config",
        "src/agent",
        "src/tools",
        "src/data",
        "src/services",
        "src/analytics",
        "src/utils",
        "data",
        "scripts",
        "tests"
    ]

    all_exist = True
    for dir_path in required_dirs:
        if Path(dir_path).exists():
            console.print(f"  [green]✓ {dir_path}/[/green]")
        else:
            console.print(f"  [red]✗ {dir_path}/ missing[/red]")
            all_exist = False

    return all_exist


def check_imports():
    """Check if core modules can be imported."""
    console.print("\n[bold cyan]Checking Core Modules...[/bold cyan]")

    modules = [
        ("src.data.models", "Database models"),
        ("src.data.database", "Database connection"),
        ("src.data.repositories", "Data repositories"),
        ("src.utils.exceptions", "Exception classes"),
        ("src.utils.logging_config", "Logging configuration"),
        ("config.settings", "Settings"),
    ]

    all_ok = True
    for module_name, description in modules:
        try:
            __import__(module_name)
            console.print(f"  [green]✓ {description}[/green]")
        except Exception as e:
            console.print(f"  [red]✗ {description}: {e}[/red]")
            all_ok = False

    return all_ok


def main():
    """Run all validation checks."""
    console.print(Panel.fit(
        "[bold cyan]Investment Agent - Setup Validation[/bold cyan]\n"
        "Checking if everything is ready...",
        border_style="cyan"
    ))

    checks = [
        ("Dependencies", check_dependencies),
        ("Environment Variables", check_env_file),
        ("Configuration Files", check_config_files),
        ("Directory Structure", check_directory_structure),
        ("Core Modules", check_imports),
        ("Database", check_database),
    ]

    results = {}
    for name, check_func in checks:
        results[name] = check_func()

    # Summary
    console.print("\n" + "=" * 60)
    console.print("[bold cyan]Validation Summary[/bold cyan]\n")

    table = Table(show_header=True, header_style="bold cyan")
    table.add_column("Check", style="cyan", width=30)
    table.add_column("Status", width=15)

    all_passed = True
    for name, passed in results.items():
        if passed:
            table.add_row(name, "[green]✓ PASS[/green]")
        else:
            table.add_row(name, "[red]✗ FAIL[/red]")
            all_passed = False

    console.print(table)

    if all_passed:
        console.print("\n[bold green]✓ All checks passed! Setup is complete.[/bold green]")
        console.print("[cyan]You can now start implementing Phase 2 (Core Services)[/cyan]")
        return 0
    else:
        console.print("\n[bold yellow]⚠ Some checks failed. Please fix the issues above.[/bold yellow]")
        return 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        console.print("\n[yellow]Validation cancelled.[/yellow]")
        sys.exit(1)
    except Exception as e:
        console.print(f"\n[red]Validation error: {e}[/red]")
        sys.exit(1)
