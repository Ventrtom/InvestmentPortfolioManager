"""
Pre-installation environment verification script.
Run this BEFORE installing dependencies to check if your system is ready.
"""
import sys
import os
import subprocess
import platform
from pathlib import Path

# Fix encoding for Windows console
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except:
        pass


class EnvironmentVerifier:
    def __init__(self):
        self.passed = []
        self.failed = []
        self.warnings = []

        # Use ASCII-compatible symbols for better Windows compatibility
        self.check_mark = "[OK]"
        self.cross_mark = "[FAIL]"
        self.warning_mark = "[WARN]"

    def print_header(self, text):
        print(f"\n{'='*60}")
        print(f"{text}")
        print('='*60)

    def success(self, msg):
        print(f"{self.check_mark} {msg}")
        self.passed.append(msg)

    def fail(self, msg, error=None):
        error_detail = f" - {error}" if error else ""
        print(f"{self.cross_mark} {msg}{error_detail}")
        self.failed.append(f"{msg}{error_detail}")

    def warn(self, msg):
        print(f"{self.warning_mark} {msg}")
        self.warnings.append(msg)

    def check_python_version(self):
        """Verify Python version is compatible."""
        self.print_header("Python Version Check")

        version = sys.version_info
        version_str = f"{version.major}.{version.minor}.{version.micro}"

        print(f"Python version: {version_str}")
        print(f"Executable: {sys.executable}")
        print(f"Platform: {platform.platform()}")

        if version.major == 3 and version.minor >= 9:
            self.success(f"Python {version_str} is compatible (requires 3.9+)")
        else:
            self.fail(f"Python {version_str} is too old. Requires Python 3.9 or higher.")

    def check_virtual_environment(self):
        """Check if running in a virtual environment."""
        self.print_header("Virtual Environment Check")

        in_venv = hasattr(sys, 'real_prefix') or (
            hasattr(sys, 'base_prefix') and sys.base_prefix != sys.prefix
        )

        if in_venv:
            self.success("Running in virtual environment")
            print(f"  Virtual env: {sys.prefix}")
        else:
            self.warn("Not running in a virtual environment")
            print("  Recommendation: Create and activate a virtual environment:")
            print("    python -m venv .venv")
            if platform.system() == "Windows":
                print("    .venv\\Scripts\\activate")
            else:
                print("    source .venv/bin/activate")

    def check_pip(self):
        """Verify pip is available and up-to-date."""
        self.print_header("Pip Check")

        try:
            result = subprocess.run(
                [sys.executable, "-m", "pip", "--version"],
                capture_output=True,
                text=True,
                check=True
            )
            pip_version = result.stdout.strip()
            self.success(f"Pip is available: {pip_version}")

            # Check if pip is up to date
            try:
                result = subprocess.run(
                    [sys.executable, "-m", "pip", "list", "--outdated"],
                    capture_output=True,
                    text=True,
                    check=True
                )
                if "pip" in result.stdout:
                    self.warn("Pip can be upgraded")
                    print("  Run: python -m pip install --upgrade pip")
            except:
                pass  # Non-critical check

        except subprocess.CalledProcessError as e:
            self.fail("Pip is not available or not working", str(e))

    def check_git(self):
        """Check if git is available."""
        self.print_header("Git Check")

        try:
            result = subprocess.run(
                ["git", "--version"],
                capture_output=True,
                text=True,
                check=True
            )
            git_version = result.stdout.strip()
            self.success(f"Git is available: {git_version}")
        except (subprocess.CalledProcessError, FileNotFoundError):
            self.warn("Git is not available")
            print("  Git is optional but recommended for version control")

    def check_disk_space(self):
        """Check available disk space."""
        self.print_header("Disk Space Check")

        try:
            import shutil
            total, used, free = shutil.disk_usage(Path.cwd())

            free_gb = free / (1024**3)
            total_gb = total / (1024**3)

            print(f"  Total: {total_gb:.2f} GB")
            print(f"  Free: {free_gb:.2f} GB")

            if free_gb > 5:
                self.success(f"Sufficient disk space available ({free_gb:.2f} GB free)")
            elif free_gb > 2:
                self.warn(f"Low disk space ({free_gb:.2f} GB free)")
                print("  Consider freeing up some space")
            else:
                self.fail(f"Insufficient disk space ({free_gb:.2f} GB free)")
                print("  At least 2 GB of free space is recommended")

        except Exception as e:
            self.warn(f"Could not check disk space: {e}")

    def check_project_structure(self):
        """Verify basic project structure."""
        self.print_header("Project Structure Check")

        project_root = Path.cwd()

        required_files = [
            "requirements.txt",
            "src",
        ]

        for item in required_files:
            path = project_root / item
            if path.exists():
                self.success(f"Found: {item}")
            else:
                self.fail(f"Missing: {item}")
                print(f"  Make sure you're in the project root directory")

    def check_env_file(self):
        """Check for .env file."""
        self.print_header("Environment Configuration Check")

        project_root = Path.cwd()
        env_file = project_root / ".env"
        env_example = project_root / ".env.example"

        if env_file.exists():
            self.success("Found .env file")

            # Check if it has content
            try:
                content = env_file.read_text()
                if "OPENAI_API_KEY" in content:
                    self.success(".env file contains OPENAI_API_KEY")
                else:
                    self.warn(".env file exists but may be missing OPENAI_API_KEY")
            except Exception as e:
                self.warn(f"Could not read .env file: {e}")
        else:
            self.warn("No .env file found")
            if env_example.exists():
                print(f"  Copy .env.example to .env and fill in your API keys")
                print(f"  cp .env.example .env")
            else:
                print(f"  Create a .env file with your API keys")
                print(f"  Required: OPENAI_API_KEY")

    def check_network_connectivity(self):
        """Check internet connectivity for package installation."""
        self.print_header("Network Connectivity Check")

        try:
            import socket
            socket.create_connection(("pypi.org", 443), timeout=5)
            self.success("Network connectivity to PyPI is working")
        except OSError:
            self.fail("Cannot connect to PyPI")
            print("  Check your internet connection")
            print("  Package installation requires internet access")

    def check_c_compiler(self):
        """Check if C compiler is available (needed for some packages)."""
        self.print_header("C Compiler Check")

        system = platform.system()

        if system == "Windows":
            self.warn("Cannot automatically detect C compiler on Windows")
            print("  Some packages may require Microsoft C++ Build Tools")
            print("  Download from: https://visualstudio.microsoft.com/visual-cpp-build-tools/")
        else:
            try:
                result = subprocess.run(
                    ["gcc", "--version"],
                    capture_output=True,
                    text=True,
                    check=True
                )
                self.success("C compiler (gcc) is available")
            except (subprocess.CalledProcessError, FileNotFoundError):
                self.warn("C compiler not found")
                print("  Some packages may require a C compiler")
                if system == "Darwin":
                    print("  Install Xcode Command Line Tools: xcode-select --install")
                elif system == "Linux":
                    print("  Install build-essential: sudo apt-get install build-essential")

    def check_requirements_conflicts(self):
        """Check for potential package conflicts in requirements."""
        self.print_header("Requirements Pre-check")

        project_root = Path.cwd()
        req_file = project_root / "requirements.txt"

        if not req_file.exists():
            self.fail("requirements.txt not found")
            return

        try:
            requirements = req_file.read_text().strip().split('\n')
            package_count = len([r for r in requirements if r.strip() and not r.startswith('#')])

            self.success(f"Found {package_count} packages in requirements.txt")

            # Check for known problematic packages
            problematic = {
                'kaleido': 'May have installation issues on some systems',
                'tensorflow': 'Large package, requires significant disk space',
                'torch': 'Large package, requires significant disk space',
            }

            req_text = req_file.read_text().lower()
            for package, warning in problematic.items():
                if package in req_text:
                    self.warn(f"{package}: {warning}")

        except Exception as e:
            self.fail(f"Could not read requirements.txt: {e}")

    def print_summary(self):
        """Print verification summary."""
        self.print_header("ENVIRONMENT VERIFICATION SUMMARY")

        print(f"\n{self.check_mark} Passed: {len(self.passed)}")
        print(f"{self.cross_mark} Failed: {len(self.failed)}")
        print(f"{self.warning_mark} Warnings: {len(self.warnings)}")

        if self.failed:
            print(f"\n{self.cross_mark} FAILED CHECKS:")
            for failure in self.failed:
                print(f"  - {failure}")
            print("\nPlease fix these issues before installing dependencies.")

        if self.warnings:
            print(f"\n{self.warning_mark} WARNINGS:")
            for warning in self.warnings:
                print(f"  - {warning}")
            print("\nYou can proceed but may encounter issues.")

        print("\n" + "="*60)

        if self.failed:
            print(f"\n{self.cross_mark} Environment is NOT ready for installation")
            print("\nNext steps:")
            print("  1. Fix the failed checks above")
            print("  2. Run this script again")
            print("  3. Install dependencies: pip install -r requirements.txt")
            return False
        else:
            print(f"\n{self.check_mark} Environment is ready for installation")
            print("\nNext steps:")
            print("  1. Install dependencies: pip install -r requirements.txt")
            print("  2. Run verification: python tests/test_installation.py")
            print("  3. Initialize database: python scripts/init_database.py")
            return True

    def run_all_checks(self):
        """Run all environment checks."""
        print("\n" + "="*60)
        print("INVESTMENT AGENT - ENVIRONMENT VERIFICATION")
        print("="*60)
        print("\nThis script checks if your system is ready for installation.")

        self.check_python_version()
        self.check_virtual_environment()
        self.check_pip()
        self.check_git()
        self.check_disk_space()
        self.check_project_structure()
        self.check_env_file()
        self.check_network_connectivity()
        self.check_c_compiler()
        self.check_requirements_conflicts()

        success = self.print_summary()

        return 0 if success else 1


if __name__ == "__main__":
    verifier = EnvironmentVerifier()
    sys.exit(verifier.run_all_checks())
