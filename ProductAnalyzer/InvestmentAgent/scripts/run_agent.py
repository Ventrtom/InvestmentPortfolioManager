#!/usr/bin/env python3
"""
Interactive CLI for the AI Investment Portfolio Agent

Usage:
    python scripts/run_agent.py
"""

import sys
import uuid
import json
from datetime import datetime
from pathlib import Path

from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.markdown import Markdown
from rich.live import Live
from rich.spinner import Spinner
from rich.text import Text
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn
from rich.traceback import install as install_rich_traceback
from prompt_toolkit import PromptSession
from prompt_toolkit.history import InMemoryHistory
from prompt_toolkit.auto_suggest import AutoSuggestFromHistory

from langchain_core.messages import HumanMessage, AIMessage

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.agent.graph import create_agent_with_memory
from src.utils.logging_config import setup_logging
from config.settings import settings

# Initialize
console = Console()
logger = setup_logging()
install_rich_traceback()  # Install rich traceback handler

# Session directory for persistent storage
SESSIONS_DIR = project_root / "data" / "sessions"
SESSIONS_DIR.mkdir(parents=True, exist_ok=True)


class PortfolioAgentCLI:
    """Interactive CLI for the Portfolio Agent"""

    # Node execution display names for progress tracking
    NODE_DISPLAY_NAMES = {
        "intent_classifier": "Understanding your request",
        "portfolio_fetch": "Fetching portfolio data",
        "fetch_market_data": "Fetching market data",
        "run_performance_analysis": "Analyzing performance",
        "run_diversification_analysis": "Analyzing diversification",
        "run_risk_analysis": "Analyzing risk metrics",
        "generate_recommendations": "Generating recommendations",
        "generate_charts": "Creating visualizations",
        "assemble_report": "Assembling report",
        "query_portfolio": "Querying portfolio",
        "log_transaction": "Processing transaction",
        "general_chat": "Processing your message"
    }

    def __init__(self):
        """Initialize the CLI"""
        self.console = console
        self.agent = None
        self.session_id = None
        self.history = InMemoryHistory()
        self.prompt_session = None  # Lazy initialized when run() is called
        self.conversation_history = []  # For session persistence

    def save_session(self):
        """Save current session to disk"""
        try:
            session_file = SESSIONS_DIR / f"{self.session_id}.json"
            session_data = {
                "session_id": self.session_id,
                "created_at": datetime.now().isoformat(),
                "conversation_history": self.conversation_history
            }
            with open(session_file, 'w', encoding='utf-8') as f:
                json.dump(session_data, f, indent=2, ensure_ascii=False)
            logger.debug(f"Session saved to {session_file}")
        except Exception as e:
            logger.error(f"Failed to save session: {e}")

    def load_session(self, session_id: str) -> bool:
        """Load session from disk"""
        try:
            session_file = SESSIONS_DIR / f"{session_id}.json"
            if not session_file.exists():
                return False

            with open(session_file, 'r', encoding='utf-8') as f:
                session_data = json.load(f)

            self.session_id = session_data["session_id"]
            self.conversation_history = session_data.get("conversation_history", [])
            logger.debug(f"Session loaded from {session_file}")
            return True
        except Exception as e:
            logger.error(f"Failed to load session: {e}")
            return False

    def list_recent_sessions(self, limit: int = 5) -> list:
        """List recent session files"""
        try:
            session_files = sorted(
                SESSIONS_DIR.glob("session_*.json"),
                key=lambda p: p.stat().st_mtime,
                reverse=True
            )
            return session_files[:limit]
        except Exception as e:
            logger.error(f"Failed to list sessions: {e}")
            return []

    def initialize_agent(self):
        """Initialize the agent graph"""
        try:
            with self.console.status("[bold green]Initializing agent..."):
                self.agent = create_agent_with_memory()
                if not self.session_id:  # Only create new if not loaded
                    self.session_id = f"session_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{str(uuid.uuid4())[:8]}"
            self.console.print("[green]✓[/green] Agent initialized successfully!")
            return True
        except Exception as e:
            self.console.print(f"[red]✗[/red] Failed to initialize agent: {e}")
            logger.error(f"Agent initialization failed: {e}")
            return False

    def show_welcome_banner(self):
        """Display welcome banner with portfolio summary"""
        banner_text = Text()
        banner_text.append("AI Investment Portfolio Agent v1.0\n", style="bold cyan")
        banner_text.append("═" * 60 + "\n", style="cyan")

        # Try to get portfolio summary
        try:
            from src.services.portfolio_service import PortfolioService
            portfolio_service = PortfolioService()
            summary = portfolio_service.get_portfolio_summary()

            total_value = summary.get('total_value', 0)
            total_gain = summary.get('total_unrealized_gain', 0)
            total_gain_pct = summary.get('total_unrealized_gain_percent', 0)
            num_positions = summary.get('total_positions', 0)

            gain_color = "green" if total_gain >= 0 else "red"
            gain_symbol = "+" if total_gain >= 0 else ""

            banner_text.append(f"Portfolio Value: ", style="white")
            banner_text.append(f"${total_value:,.2f}\n", style="bold yellow")
            banner_text.append(f"Total Return: ", style="white")
            banner_text.append(f"{gain_symbol}${total_gain:,.2f} ({gain_symbol}{total_gain_pct:.2f}%)\n", style=f"bold {gain_color}")
            banner_text.append(f"Positions: ", style="white")
            banner_text.append(f"{num_positions}\n", style="bold blue")
        except Exception as e:
            banner_text.append("Portfolio: Not available\n", style="yellow")
            logger.debug(f"Could not fetch portfolio summary: {e}")

        banner_text.append("═" * 60 + "\n", style="cyan")
        banner_text.append("\nType ", style="white")
        banner_text.append("/help", style="bold cyan")
        banner_text.append(" for commands or chat naturally!\n", style="white")

        panel = Panel(
            banner_text,
            border_style="cyan",
            padding=(1, 2)
        )
        self.console.print(panel)

    def show_help(self):
        """Display help information"""
        help_table = Table(title="Available Commands", show_header=True, header_style="bold cyan")
        help_table.add_column("Command", style="cyan", width=20)
        help_table.add_column("Description", style="white")

        commands = [
            ("/help", "Show this help message"),
            ("/portfolio", "Quick portfolio summary"),
            ("/report", "Generate full portfolio report"),
            ("/log", "Log a transaction interactively"),
            ("/history", "Show conversation history"),
            ("/clear", "Clear current session"),
            ("/exit or /quit", "Exit the agent"),
        ]

        for cmd, desc in commands:
            help_table.add_row(cmd, desc)

        self.console.print(help_table)
        self.console.print("\n[dim]You can also chat naturally, e.g., 'Show my best performing stock' or 'I bought 10 AAPL at $150'[/dim]\n")

    def handle_command(self, user_input: str) -> bool:
        """
        Handle slash commands

        Returns:
            True if should continue, False if should exit
        """
        command = user_input.lower().strip()

        if command in ["/exit", "/quit"]:
            self.console.print("\n[cyan]👋 Goodbye! Your session has been saved.[/cyan]\n")
            return False

        elif command == "/help":
            self.show_help()
            return True

        elif command == "/clear":
            self.console.clear()
            self.show_welcome_banner()
            self.console.print("[green]✓[/green] Session cleared!\n")
            return True

        elif command == "/portfolio":
            self.handle_portfolio_command()
            return True

        elif command == "/report":
            self.send_message("Generate a complete portfolio report for me")
            return True

        elif command == "/log":
            self.console.print("[cyan]💬[/cyan] Please describe your transaction, e.g., 'I bought 10 shares of AAPL at $150 yesterday'\n")
            return True

        elif command == "/history":
            self.show_conversation_history()
            return True

        else:
            self.console.print(f"[red]✗[/red] Unknown command: {command}")
            self.console.print("[dim]Type /help for available commands[/dim]\n")
            return True

    def show_conversation_history(self):
        """Display conversation history from current session"""
        if not self.conversation_history:
            self.console.print("[yellow]ℹ[/yellow]  No conversation history in this session yet.\n")
            return

        self.console.print(f"\n[bold cyan]Conversation History[/bold cyan] ({len(self.conversation_history)} messages)\n")

        for idx, msg in enumerate(self.conversation_history, 1):
            timestamp = datetime.fromisoformat(msg["timestamp"]).strftime("%H:%M:%S")
            role = msg["role"]
            content = msg["content"]

            # Truncate long messages
            if len(content) > 200:
                content = content[:200] + "..."

            if role == "user":
                self.console.print(f"[dim]{timestamp}[/dim] [cyan]You:[/cyan] {content}")
            else:
                nodes = msg.get("nodes_executed", [])
                nodes_str = f" [dim]({len(nodes)} steps)[/dim]" if nodes else ""
                self.console.print(f"[dim]{timestamp}[/dim] [green]Agent:[/green]{nodes_str} {content}")

            self.console.print()

    def handle_portfolio_command(self):
        """Handle /portfolio command - show quick summary"""
        try:
            from src.services.portfolio_service import PortfolioService

            with self.console.status("[bold green]Fetching portfolio..."):
                portfolio_service = PortfolioService()
                summary = portfolio_service.get_portfolio_summary()

            # Create portfolio table
            table = Table(title="Portfolio Summary", show_header=True, header_style="bold cyan")
            table.add_column("Ticker", style="cyan", width=10)
            table.add_column("Shares", justify="right", style="white")
            table.add_column("Value", justify="right", style="yellow")
            table.add_column("Return", justify="right")

            positions = summary.get('positions', [])
            for pos in positions[:10]:  # Show top 10
                ticker = pos.get('ticker', 'N/A')
                quantity = pos.get('quantity', 0)
                value = pos.get('current_value_base_currency', 0)
                return_pct = pos.get('unrealized_gain_percent', 0)

                # Color code returns
                return_color = "green" if return_pct >= 0 else "red"
                return_symbol = "+" if return_pct >= 0 else ""
                return_str = f"[{return_color}]{return_symbol}{return_pct:.2f}%[/{return_color}]"

                table.add_row(
                    ticker,
                    f"{quantity:.0f}",
                    f"${value:,.2f}",
                    return_str
                )

            self.console.print(table)

            # Summary stats
            total_value = summary.get('total_value', 0)
            total_gain = summary.get('total_unrealized_gain', 0)
            total_gain_pct = summary.get('total_unrealized_gain_percent', 0)

            gain_color = "green" if total_gain >= 0 else "red"
            gain_symbol = "+" if total_gain >= 0 else ""

            self.console.print(f"\n[bold]Total Value:[/bold] [yellow]${total_value:,.2f}[/yellow]")
            self.console.print(f"[bold]Total Return:[/bold] [{gain_color}]{gain_symbol}${total_gain:,.2f} ({gain_symbol}{total_gain_pct:.2f}%)[/{gain_color}]\n")

        except Exception as e:
            self.console.print(f"[red]✗[/red] Failed to fetch portfolio: {e}\n")
            logger.error(f"Portfolio fetch failed: {e}")

    def send_message(self, user_input: str):
        """Send message to agent and display response with detailed progress tracking"""
        try:
            # Create message
            message = HumanMessage(content=user_input)

            # Configuration for agent
            config = {
                "configurable": {
                    "thread_id": self.session_id
                }
            }

            # Track conversation history
            self.conversation_history.append({
                "timestamp": datetime.now().isoformat(),
                "role": "user",
                "content": user_input
            })

            # Stream agent execution with progress tracking
            with Progress(
                SpinnerColumn(),
                TextColumn("[progress.description]{task.description}"),
                console=self.console,
                transient=True
            ) as progress:

                task = progress.add_task("[cyan]Processing...", total=None)
                nodes_executed = []

                # Use stream to get node-by-node execution
                try:
                    for event in self.agent.stream(
                        {"messages": [message]},
                        config=config,
                        stream_mode="updates"
                    ):
                        # Event is a dict with node name as key
                        for node_name, node_output in event.items():
                            nodes_executed.append(node_name)
                            display_name = self.NODE_DISPLAY_NAMES.get(node_name, node_name)
                            progress.update(task, description=f"[cyan]{display_name}...")

                            # Small delay to make progress visible
                            import time
                            time.sleep(0.1)

                    # Get final state
                    final_state = self.agent.get_state(config)
                    result = final_state.values if hasattr(final_state, 'values') else {}

                except Exception as stream_error:
                    logger.warning(f"Streaming failed, falling back to invoke: {stream_error}")
                    # Fallback to invoke if streaming fails
                    result = self.agent.invoke(
                        {"messages": [message]},
                        config=config
                    )

            # Show completion summary
            if nodes_executed:
                self.console.print(f"[dim]✓ Completed {len(nodes_executed)} steps[/dim]\n")

            # Display agent response
            messages = result.get("messages", [])
            if messages:
                last_message = messages[-1]
                response_content = last_message.content if hasattr(last_message, 'content') else str(last_message)

                # Track in conversation history
                self.conversation_history.append({
                    "timestamp": datetime.now().isoformat(),
                    "role": "assistant",
                    "content": response_content,
                    "nodes_executed": nodes_executed
                })

                # Save session after each interaction
                self.save_session()

                # Format as markdown if it looks like markdown
                if any(marker in response_content for marker in ['#', '*', '-', '|', '```']):
                    md = Markdown(response_content)
                    self.console.print(Panel(md, border_style="cyan", title="🤖 Agent", title_align="left"))
                else:
                    self.console.print(Panel(response_content, border_style="cyan", title="🤖 Agent", title_align="left"))
            else:
                self.console.print("[yellow]⚠[/yellow]  No response from agent\n")

        except KeyboardInterrupt:
            self.console.print("\n[yellow]⚠[/yellow]  Message cancelled\n")
        except Exception as e:
            # Use rich traceback for better error display
            self.console.print(f"\n[red]✗ Error processing message[/red]\n")
            self.console.print_exception()
            logger.error(f"Message handling failed: {e}")

    def run(self):
        """Main CLI loop"""
        try:
            # Show welcome
            self.console.clear()
            self.show_welcome_banner()

            # Check for recent sessions and offer to load
            recent_sessions = self.list_recent_sessions(limit=3)
            if recent_sessions:
                self.console.print("\n[dim]Recent sessions found. Type session ID to resume, or press Enter for new session.[/dim]")
                for idx, session_file in enumerate(recent_sessions, 1):
                    session_id = session_file.stem
                    # Get modification time
                    mod_time = datetime.fromtimestamp(session_file.stat().st_mtime)
                    time_str = mod_time.strftime("%Y-%m-%d %H:%M")
                    self.console.print(f"  [dim]{idx}.[/dim] [cyan]{session_id}[/cyan] [dim]({time_str})[/dim]")

                # Simple input for session selection
                choice = input("\nEnter session ID or press Enter: ").strip()
                if choice:
                    if self.load_session(choice):
                        self.console.print(f"[green]✓[/green] Loaded session: {choice}\n")
                    else:
                        self.console.print(f"[yellow]⚠[/yellow]  Could not load session, starting new one\n")

            # Initialize agent
            if not self.initialize_agent():
                return

            self.console.print("[dim]Session ID:[/dim] [cyan]{}[/cyan]\n".format(self.session_id))

            # Initialize prompt session (lazy initialization)
            if self.prompt_session is None:
                self.prompt_session = PromptSession(
                    history=self.history,
                    auto_suggest=AutoSuggestFromHistory(),
                )

            # Main loop
            while True:
                try:
                    # Get user input
                    user_input = self.prompt_session.prompt(
                        [("class:prompt", "You: ")],
                        style=None
                    ).strip()

                    if not user_input:
                        continue

                    # Handle commands
                    if user_input.startswith("/"):
                        should_continue = self.handle_command(user_input)
                        if not should_continue:
                            break
                    else:
                        # Send to agent
                        self.send_message(user_input)

                except KeyboardInterrupt:
                    self.console.print("\n[yellow]Type /exit to quit[/yellow]\n")
                    continue

        except Exception as e:
            self.console.print(f"\n[red]Fatal error: {e}[/red]")
            logger.error(f"CLI fatal error: {e}")
        finally:
            # Save session before exit
            if self.session_id and self.conversation_history:
                self.save_session()
                self.console.print(f"[dim]Session saved: {self.session_id}[/dim]")
            self.console.print("[dim]Session ended[/dim]\n")


def main():
    """Entry point"""
    cli = PortfolioAgentCLI()
    cli.run()


if __name__ == "__main__":
    main()
