#!/usr/bin/env python3
"""
K8sQuest - Interactive Kubernetes Learning Game
🎮 Now with Retro Gaming UI! 🎮
"""

import json
import os
import select
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

import yaml
from rich import box

# i18n support
from i18n import get_lang, set_lang, t
from rich.console import Console
from rich.live import Live
from rich.markdown import Markdown
from rich.panel import Panel
from rich.progress import BarColumn, Progress, SpinnerColumn, TextColumn
from rich.prompt import Confirm, Prompt
from rich.table import Table
from rich.text import Text

# Platform-specific imports for pagination
if os.name == 'nt':  # Windows
    import msvcrt
else:  # Unix/Linux/Mac
    import tty
    import termios

# Import retro UI components
try:
    from retro_ui import (
        celebrate_milestone,
        show_command_menu,
        show_game_complete,
        show_level_start,
        show_power_up_notification,
        show_retro_header,
        show_retro_welcome,
        show_victory,
        show_xp_bar,
    )

    RETRO_UI_ENABLED = True
except ImportError:
    RETRO_UI_ENABLED = False
    print(t("retro_ui_unavailable"))

# Import player name generator
try:
    from player_name import get_player_name
except ImportError:

    def get_player_name(console, current_name=None):
        from rich.prompt import Prompt

        return Prompt.ask("Enter your name", default="K8s Explorer")


# Import safety guards
try:
    from safety import print_safety_info, validate_kubectl_command

    SAFETY_ENABLED = os.environ.get("K8SQUEST_SAFETY", "on").lower() != "off"
except ImportError:
    SAFETY_ENABLED = False
    print(t("safety_module_missing"))

console = Console()


class PaginatedDisplay:
    """Helper class for paginating long content like man pages"""

    def __init__(self, console, lines_per_page=None):
        self.console = console
        self.lines_per_page = lines_per_page or self._calculate_lines_per_page()

    def _calculate_lines_per_page(self):
        """Pick a sensible default based on terminal height"""
        default_height = 24
        try:
            size = getattr(self.console, "size", None)
            if size and getattr(size, "height", None):
                default_height = size.height
            elif hasattr(self.console, "height"):
                default_height = self.console.height
        except Exception:
            pass
        # Reserve space for title, borders, and navigation prompts
        return max(8, default_height - 8)

    def _get_keypress(self):
        """Read a single keypress (cross-platform) and return it"""
        if os.name == 'nt':  # Windows
            while True:
                ch = msvcrt.getwch()
                # Arrow/page keys emit a null prefix - skip them
                if ch in ("\x00", "\xe0"):
                    msvcrt.getwch()
                    continue
                if ch == "\r":
                    return "\n"
                return ch
        else:  # Unix/Linux/Mac
            fd = sys.stdin.fileno()
            old_settings = termios.tcgetattr(fd)
            try:
                tty.setraw(fd)
                ch = sys.stdin.read(1)
                if ch == "\x1b":
                    # Arrow/Page keys send an escape sequence quickly; detect extra bytes
                    if select.select([sys.stdin], [], [], 0.01)[0]:
                        sys.stdin.read(2)
                        return ""
                    # Treat a lone ESC as a quick exit request
                    return 'q'
                # Convert carriage return to newline (Enter key in raw mode)
                if ch == "\r":
                    return "\n"
                return ch
            finally:
                termios.tcsetattr(fd, termios.TCSADRAIN, old_settings)

    @staticmethod
    def _build_code_block_states(lines):
        """Track whether each line is inside a fenced code block"""
        states = []
        inside_code = False
        for line in lines:
            states.append(inside_code)
            stripped = line.strip()
            if stripped.startswith("```"):
                inside_code = not inside_code
        return states

    def _build_page_ranges(self, lines):
        """Create page ranges that avoid splitting fenced code blocks"""
        if not lines:
            return [(0, 0)]

        code_states = self._build_code_block_states(lines)
        ranges = []
        start = 0
        line_count = len(lines)

        while start < line_count:
            end = min(start + self.lines_per_page, line_count)
            # Avoid splitting inside a code block by extending to the closing fence
            while end < line_count and code_states[end - 1]:
                end += 1
            if end == start:  # Safety: ensure progress
                end = min(start + self.lines_per_page, line_count)
            ranges.append((start, end))
            start = end

        return ranges

    def _render_page(self, page_content, title, border_style, page_num=None, total_pages=None):
        # More aggressive screen clearing for cleaner navigation
        # Use ANSI escape codes for proper clearing
        self.console.print("\033[2J", end="")  # Clear entire screen
        self.console.print("\033[H", end="")   # Move cursor to home (0,0)

        if page_num is not None and total_pages is not None:
            page_indicator = f" [{t('page_indicator', page_num=page_num, total_pages=total_pages)}]"
        else:
            page_indicator = ""

        self.console.print(
            Panel(
                Markdown(page_content),
                title=f"[bold {border_style}]{title}{page_indicator}[/bold {border_style}]",
                border_style=border_style,
                box=box.DOUBLE,
            )
        )

    def _print_navigation_hint(self, page_index, total_pages):
        nav_parts = [
            f"[dim]{t('nav_label')}[/dim]",
            f"[cyan]Enter/Space[/cyan] {t('nav_next_word')}",
        ]
        if page_index > 0:
            nav_parts.append(f"[cyan]b[/cyan] {t('nav_back_word')}")
        if total_pages > 1:
            nav_parts.append(f"[cyan]g[/cyan] {t('nav_start_word')}")
        nav_parts.append(f"[cyan]q[/cyan] {t('nav_skip_word')}")
        if page_index == total_pages - 1:
            nav_parts.append(f"[cyan]Enter[/cyan] {t('nav_finish_word')}")
        hint = " • ".join(nav_parts)
        self.console.print(hint)

    def display_paginated(self, content, title="Content", border_style="green", use_alt_buffer=False):
        """Display content with pagination like man pages
        
        Args:
            content: The content to display
            title: Title for the panel
            border_style: Color/style of the border
            use_alt_buffer: If True, use alternative screen buffer (content disappears after exit)
                          If False, content stays in terminal history (better for learning content)
        """
        lines = content.split('\n')
        page_ranges = self._build_page_ranges(lines)
        total_pages = len(page_ranges)

        if total_pages == 1:
            self._render_page(content, title, border_style)
            self.console.print()
            Prompt.ask(f"\n[dim]{t('nav_press_enter')}[/dim]", default="")
            return

        # Optionally enter alternative screen buffer (like less/man pages)
        # For debriefs, we want content to stay visible in terminal history
        if use_alt_buffer:
            sys.stdout.write("\033[?1049h")  # Enable alternative buffer
            sys.stdout.flush()

        try:
            page_index = 0

            while True:
                # Clear screen for clean page display (but stay in main buffer if use_alt_buffer=False)
                if not use_alt_buffer:
                    self.console.clear()
                
                start_idx, end_idx = page_ranges[page_index]
                page_content = '\n'.join(lines[start_idx:end_idx])
                self._render_page(page_content, title, border_style, page_index + 1, total_pages)
                self.console.print()
                self._print_navigation_hint(page_index, total_pages)

                key = self._get_keypress()
                if not key:
                    continue

                key_lower = key.lower()
                if key in ('\n', ' ', ''):
                    if page_index == total_pages - 1:
                        break
                    page_index = min(total_pages - 1, page_index + 1)
                elif key_lower == 'b' and page_index > 0:
                    page_index -= 1
                elif key_lower == 'g':
                    page_index = 0
                elif key_lower == 'q':
                    # Skip remaining pages
                    break
                else:
                    # Unrecognized input - ignore and wait again
                    continue
        finally:
            # Exit alternative screen buffer if it was enabled
            if use_alt_buffer:
                sys.stdout.write("\033[?1049l")  # Disable alternative buffer
                sys.stdout.flush()

        self.console.print()


class K8sQuest:
    def __init__(self):
        self.base_dir = Path(__file__).parent.parent
        self.progress_file = self.base_dir / "progress.json"
        self.progress = self.load_progress()

    def load_progress(self):
        """Load player progress from JSON file"""
        if self.progress_file.exists():
            with open(self.progress_file, "r", encoding='utf-8', errors='replace') as f:
                progress = json.load(f)
                # Ensure current_level exists for resume functionality
                if "current_level" not in progress:
                    progress["current_level"] = None
                return progress
        return {
            "total_xp": 0,
            "completed_levels": [],
            "current_world": "world-1-basics",
            "current_level": None,
            "player_name": "Padawan",
        }

    def save_progress(self):
        """Save player progress"""
        with open(self.progress_file, "w", encoding='utf-8') as f:
            json.dump(self.progress, indent=2, fp=f)

    def show_welcome(self):
        """Display welcome screen with retro gaming style"""
        if RETRO_UI_ENABLED:
            show_retro_welcome()
            time.sleep(1)

        console.clear()

        # Retro-style title
        title = """
    ╦╔═╔═╗╔═╗ ╦ ╦╔═╗╔═╗╔╦╗
    ╠╩╗╚═╗║═╬╗║ ║║╣ ╚═╗ ║
    ╩ ╩╚═╝╚═╝╚╚═╝╚═╝╚═╝ ╩
        """

        welcome_panel = Panel(
            Text(title, style="bold cyan")
            + Text(f"\n{t('retro_welcome_game')}\n", style="bold yellow")
            + Text("Contra-Style Learning | Arcade Action | Boss Battles", style="dim"),
            title="[bold magenta]⚔️  K8SQUEST  ⚔️[/bold magenta]",
            border_style="cyan",
            box=box.HEAVY,
        )

        console.print(welcome_panel)
        console.print()

        # Player stats in retro gaming style
        stats = Table(show_header=False, box=box.HEAVY, border_style="yellow")
        stats.add_column("Stat", style="cyan bold")
        stats.add_column("Value", style="yellow bold")
        stats.add_row(t("stat_player"), self.progress["player_name"])
        stats.add_row(t("stat_total_xp"), str(self.progress["total_xp"]))
        stats.add_row(
            t("stat_levels_cleared"), f"{len(self.progress['completed_levels'])}/50"
        )

        # Calculate completion percentage
        completion = (len(self.progress["completed_levels"]) / 50) * 100
        progress_bar = "█" * int(completion / 5) + "░" * (20 - int(completion / 5))
        stats.add_row(t("stat_progress"), f"[{progress_bar}] {completion:.0f}%")

        # Show current level if resuming
        if self.progress.get("current_level"):
            stats.add_row(t("stat_current_mission"), self.progress["current_level"])

        # Add safety status with gaming flair
        safety_status = t("shield_active") if SAFETY_ENABLED else t("shield_disabled")
        safety_color = "green" if SAFETY_ENABLED else "red"
        stats.add_row(t("stat_shields"), f"[{safety_color}]{safety_status}[/{safety_color}]")

        console.print(
            Panel(
                stats,
                title=f"[bold yellow]{t('player_status_title')}[/bold yellow]",
                border_style="yellow",
                box=box.HEAVY,
            )
        )

        # Show XP progress bar
        if RETRO_UI_ENABLED:
            console.print()
            console.print(show_xp_bar(self.progress["total_xp"], 10200))

        # Show safety reminder if enabled with gaming theme
        if SAFETY_ENABLED:
            console.print()
            console.print(
                Panel(
                    t("safety_panel_content"),
                    border_style="green",
                    box=box.HEAVY,
                    title=f"[bold green]{t('safety_panel_title')}[/bold green]",
                )
            )
        console.print()

    def load_mission(self, level_path):
        """Load mission metadata, applying RU overrides when language is ru"""
        mission_file = level_path / "mission.yaml"
        with open(mission_file, "r", encoding='utf-8', errors='replace') as f:
            data = yaml.safe_load(f)
        if get_lang() == "ru":
            for field in ("name", "description", "objective"):
                ru_val = data.get(f"{field}_ru")
                if ru_val:
                    data[field] = ru_val
        return data

    def show_mission_briefing(self, mission, level_name):
        """Display mission briefing screen"""
        console.clear()

        briefing = (
            f"# 🎯 {mission['name']}\n\n"
            f"**{t('mission_label')}**: {mission['description']}\n\n"
            f"**{t('objective_label')}**: {mission['objective']}\n\n"
            f"**{t('xp_reward_label')}**: {mission['xp']} XP\n"
        )

        console.print(
            Panel(
                Markdown(briefing),
                title=f"[bold cyan]{t('level_label')}: {level_name}[/bold cyan]",
                border_style="yellow",
                box=box.DOUBLE,
            )
        )
        console.print()

    def show_progressive_hints(self, level_path, hint_level=1, show_all=False):
        """Show hints progressively - unlock more as players struggle

        Args:
            level_path: Path to the level directory
            hint_level: Current hint level (1-3)
            show_all: If True, show all unlocked hints. If False, show only the current hint level.
        """
        hints_available = []

        for i in range(1, 4):
            if get_lang() == "ru":
                ru_file = level_path / f"hint-{i}_ru.txt"
                hint_file = ru_file if ru_file.exists() else level_path / f"hint-{i}.txt"
            else:
                hint_file = level_path / f"hint-{i}.txt"
            if hint_file.exists():
                hints_available.append((i, hint_file))

        if not hints_available:
            console.print(t("no_hints"))
            return

        # Show header with progress
        console.print(
            Panel(
                f"[bold yellow]{t('hints_header', unlocked=min(hint_level, len(hints_available)), total=len(hints_available))}[/bold yellow]",
                border_style="yellow",
            )
        )

        if show_all:
            # Show all unlocked hints
            for i, hint_file in hints_available:
                if i <= hint_level:
                    with open(hint_file, "r", encoding='utf-8', errors='replace') as f:
                        hint_content = f.read().strip()

                    hint_style = "cyan" if i == 1 else ("yellow" if i == 2 else "green")
                    console.print(
                        f"\n[bold {hint_style}]{t('hint_label', n=i)}:[/bold {hint_style}] {hint_content}"
                    )
                else:
                    console.print(f"\n[dim]{t('hint_locked', n=i)}[/dim]")
        else:
            # Show only the current hint level (newest unlocked hint)
            if hint_level <= len(hints_available):
                i, hint_file = hints_available[hint_level - 1]
                with open(hint_file, "r", encoding='utf-8', errors='replace') as f:
                    hint_content = f.read().strip()

                hint_style = (
                    "cyan"
                    if hint_level == 1
                    else ("yellow" if hint_level == 2 else "green")
                )
                console.print(
                    f"\n[bold {hint_style}]{t('hint_label', n=hint_level)}:[/bold {hint_style}] {hint_content}"
                )

                # Show status of other hints
                for j in range(1, len(hints_available) + 1):
                    if j < hint_level:
                        console.print(f"\n[dim]{t('hint_prev_unlocked', n=j)}[/dim]")
                    elif j > hint_level:
                        console.print(f"\n[dim]{t('hint_locked', n=j)}[/dim]")
            else:
                console.print(t("all_hints_unlocked"))
                console.print(t("type_hints_again"))

        console.print()
        return min(hint_level, len(hints_available))

    def show_debrief(self, level_path):
        """Show the post-mission debrief with learning explanations"""
        if get_lang() == "ru":
            ru_file = level_path / "debrief_ru.md"
            debrief_file = ru_file if ru_file.exists() else level_path / "debrief.md"
        else:
            debrief_file = level_path / "debrief.md"

        if not debrief_file.exists():
            console.print(t("no_debrief"))
            return

        with open(debrief_file, "r", encoding='utf-8', errors='replace') as f:
            debrief_content = f.read()

        # Use paginated display WITHOUT alternative buffer
        # This keeps the debrief visible in terminal history for reference
        paginator = PaginatedDisplay(console)
        paginator.display_paginated(
            debrief_content,
            title=t("debrief_title"),
            border_style="green",
            use_alt_buffer=False  # Keep debrief in terminal history
        )

    def show_solution_file(self, level_path):
        """Display the solution.yaml file contents"""
        solution_file = level_path / "solution.yaml"

        if not solution_file.exists():
            console.print(t("no_solution"))
            return

        with open(solution_file, "r", encoding='utf-8', errors='replace') as f:
            solution_content = f.read()

        console.print(
            Panel(
                f"[cyan]{solution_content}[/cyan]",
                title=f"[bold green]{t('solution_title')}[/bold green]",
                border_style="green",
                box=box.ROUNDED,
            )
        )
        console.print()

    def show_hints(self, level_name, level_path=None):
        """Show helpful hints based on the level - DEPRECATED, use show_progressive_hints"""
        hints = {
            "level-1-pods": [
                "Use `kubectl get pod nginx-broken -n k8squest` to check status",
                "Use `kubectl describe pod nginx-broken -n k8squest` to see events",
                "Use `kubectl logs nginx-broken -n k8squest` to check logs",
                "The pod has a bad command. Check what command is being run.",
                "Remember: You can't edit a running pod - delete and recreate it!",
            ],
            "level-2-deployments": [
                "Use `kubectl get deployment web -n k8squest` to check status",
                "Use `kubectl describe deployment web -n k8squest` for details",
                "Scale with `kubectl scale deployment web --replicas=N -n k8squest`",
                "Or edit with `kubectl edit deployment web -n k8squest`",
            ],
        }

        level_hints = hints.get(level_name, ["Explore with kubectl commands!"])

        hint_table = Table(
            title="💡 Helpful Commands", box=box.ROUNDED, border_style="blue"
        )  # deprecated method, keeping EN title
        hint_table.add_column("Hint", style="cyan")

        for hint in level_hints:
            hint_table.add_row(hint)

        console.print(hint_table)
        console.print()

        # Ask if they want to see the solution
        if level_path:
            if Confirm.ask(t("solution_ask"), default=False):
                console.print()
                self.show_solution_file(level_path)
                console.print(t("solution_tip") + "\n")

    def get_resource_status(self, level_name):
        """Get current status of Kubernetes resources in k8squest namespace"""
        try:
            # Get common resource types
            resource_types = [
                "pods",
                "deployments",
                "services",
                "ingress",
                "pvc",
                "configmaps",
            ]
            status_parts = []

            for resource_type in resource_types:
                result = subprocess.run(
                    ["kubectl", "get", resource_type, "-n", "k8squest", "--no-headers"],
                    capture_output=True,
                    text=True,
                    timeout=3,
                )

                if result.returncode == 0 and result.stdout.strip():
                    lines = result.stdout.strip().split("\n")

                    for line in lines[:2]:  # Show up to 2 of each type
                        parts = line.split()
                        if len(parts) >= 2:
                            name = parts[0]
                            status = parts[1] if len(parts) > 1 else "?"

                            # Format based on resource type
                            if resource_type == "pods":
                                status_parts.append(f"Pod {name}: {status}")
                            elif resource_type == "deployments":
                                status_parts.append(f"Deploy {name}: {status}")
                            elif resource_type == "services":
                                svc_type = parts[1] if len(parts) > 1 else "?"
                                status_parts.append(f"Svc {name}: {svc_type}")
                            elif resource_type == "ingress":
                                hosts = parts[2] if len(parts) > 2 else "?"
                                status_parts.append(f"Ingress {name}: {hosts}")
                            elif resource_type == "pvc":
                                status_parts.append(f"PVC {name}: {status}")
                            elif resource_type == "configmaps":
                                status_parts.append(f"CM {name}")

                    # Limit total status parts to avoid clutter
                    if len(status_parts) >= 3:
                        break

            if status_parts:
                return " | ".join(status_parts[:3])
            else:
                return t("no_resources")

        except subprocess.TimeoutExpired:
            return t("timeout")
        except Exception:
            return t("checking")

        return t("checking")

    def show_terminal_instructions(self, level_name):
        """Show clear instructions about opening another terminal"""
        instructions = Panel(
            Text.from_markup(t("terminal_content")),
            title=f"[bold red]{t('terminal_title')}[/bold red]",
            border_style="red",
            box=box.DOUBLE,
        )
        console.print(instructions)
        console.print()

    def monitor_status(self, level_name, duration=10):
        """Monitor resource status in real-time"""
        console.print(t("monitoring", duration=duration))

        status_table = Table(box=box.SIMPLE, show_header=True, header_style="bold cyan")
        status_table.add_column(t("monitor_col_time"), style="dim")
        status_table.add_column(t("monitor_col_status"), style="yellow")

        with Live(status_table, refresh_per_second=2, console=console) as live:
            for i in range(duration):
                status = self.get_resource_status(level_name)
                status_table.add_row(datetime.now().strftime("%H:%M:%S"), status)
                time.sleep(1)

        console.print()

    def show_step_by_step_guide(self, level_name):
        """Show detailed step-by-step guide for beginners"""
        guides_en = {
            "level-1-pods": """
# 🎓 Step-by-Step Guide: Fix the Crashing Pod

## What's Wrong?
The pod has a bad command `nginxzz` that doesn't exist.

## How to Fix It:

### Step 1: Check what's wrong
```bash
kubectl get pod nginx-broken -n k8squest
kubectl describe pod nginx-broken -n k8squest
```

### Step 2: View the solution
Look at the file: `worlds/world-1-basics/level-1-pods/solution.yaml`

### Step 3: Delete the broken pod
```bash
kubectl delete pod nginx-broken -n k8squest
```

### Step 4: Apply the fix
```bash
kubectl apply -n k8squest -f worlds/world-1-basics/level-1-pods/solution.yaml
```

### Step 5: Verify it's working
```bash
kubectl get pod nginx-broken -n k8squest
```
Look for "Running" status!
            """,
            "level-2-deployments": """
# 🎓 Step-by-Step Guide: Fix the Deployment

## What's Wrong?
The deployment has 0 replicas, so no pods are running.

## How to Fix It:

### Step 1: Check the deployment
```bash
kubectl get deployment web -n k8squest
```

### Step 2: Scale up the replicas
```bash
kubectl scale deployment web --replicas=2 -n k8squest
```

### Step 3: Verify it's working
```bash
kubectl get deployment web -n k8squest
kubectl get pods -n k8squest
```
Look for "2/2" ready replicas!
            """,
        }

        guides_ru = {
            "level-1-pods": """
# 🎓 Пошаговое руководство: Исправь падающий Pod

## В чём проблема?
У Pod неверная команда `nginxzz`, которой не существует.

## Как исправить:

### Шаг 1: Проверь что сломано
```bash
kubectl get pod nginx-broken -n k8squest
kubectl describe pod nginx-broken -n k8squest
```

### Шаг 2: Посмотри решение
Файл: `worlds/world-1-basics/level-1-pods/solution.yaml`

### Шаг 3: Удали сломанный Pod
```bash
kubectl delete pod nginx-broken -n k8squest
```

### Шаг 4: Примени исправление
```bash
kubectl apply -n k8squest -f worlds/world-1-basics/level-1-pods/solution.yaml
```

### Шаг 5: Проверь что работает
```bash
kubectl get pod nginx-broken -n k8squest
```
Ищи статус "Running"!
            """,
            "level-2-deployments": """
# 🎓 Пошаговое руководство: Исправь Deployment

## В чём проблема?
У Deployment 0 реплик — ни один Pod не запущен.

## Как исправить:

### Шаг 1: Проверь Deployment
```bash
kubectl get deployment web -n k8squest
```

### Шаг 2: Увеличь количество реплик
```bash
kubectl scale deployment web --replicas=2 -n k8squest
```

### Шаг 3: Проверь что работает
```bash
kubectl get deployment web -n k8squest
kubectl get pods -n k8squest
```
Ищи "2/2" готовых реплик!
            """,
        }

        guides = guides_ru if get_lang() == "ru" else guides_en
        guide = guides.get(level_name, t("no_guide"))

        console.print(
            Panel(
                Markdown(guide),
                title=f"[bold green]{t('guide_title')}[/bold green]",
                border_style="green",
                box=box.ROUNDED,
            )
        )
        console.print()

    def deploy_mission(self, level_path, level_name):
        """Deploy the broken Kubernetes resources"""
        console.print(t("deploying"))

        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            console=console,
        ) as progress:
            task = progress.add_task(t("deploy_task_namespace"), total=3)

            # Delete and recreate namespace
            result = subprocess.run(
                ["kubectl", "delete", "namespace", "k8squest", "--ignore-not-found"],
                capture_output=True,
                text=True,
            )
            progress.advance(task)

            result = subprocess.run(
                ["kubectl", "create", "namespace", "k8squest"],
                capture_output=True,
                text=True,
            )
            
            # Check for namespace creation errors
            if result.returncode != 0:
                console.print(t("deploy_namespace_fail"))
                console.print(f"[dim red]{result.stderr}[/dim red]")
                console.print(t("deploy_context_hint"))
                console.print(t("deploy_context_cmd"))
                return False

            progress.update(task, description=t("deploy_task_resources"))
            progress.advance(task)

            # Check if level has a setup script (for levels needing history like rollback)
            setup_script = level_path / "setup.sh"
            if setup_script.exists():
                console.print(t("deploy_setup_script"))
                result = subprocess.run(
                    ["bash", str(setup_script)],
                    cwd=str(level_path),
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                )
                if result.returncode != 0:
                    console.print(t("deploy_setup_failed"))
                    console.print(f"[dim red]{result.stderr}[/dim red]")
                    if result.stdout:
                        console.print(f"[dim]{result.stdout}[/dim]")
                    return False
            else:
                # Apply broken config (without forcing namespace to respect YAML)
                result = subprocess.run(
                    ["kubectl", "apply", "-f", str(level_path / "broken.yaml")],
                    capture_output=True,
                    text=True,
                )
                # Show errors if deployment fails
                if result.returncode != 0:
                    console.print(t("deploy_failed"))
                    console.print(f"[dim red]{result.stderr}[/dim red]")
                    return False

            progress.update(task, description=t("deploy_task_ready"))
            progress.advance(task)

        console.print("\n")
        console.print(
            Panel(
                Text(t("mission_deployed_title"), style="bold red", justify="center")
                + Text(f"\n\n{t('mission_deployed_body')}", style="yellow")
                + Text(f"\n{t('mission_deployed_goal')}", style="cyan"),
                border_style="red",
                box=box.DOUBLE,
            )
        )
        console.print()
        return True  # Deployment successful

    def validate_mission(self, level_path, level_name):
        """Run validation script and show results"""
        console.print(t("validating"))

        validate_script = level_path / "validate.sh"
        
        # Run validation script from the level directory with proper environment
        result = subprocess.run(
            ["bash", str(validate_script)],
            cwd=str(level_path),  # CRITICAL: Run from level directory
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            env={**os.environ}  # Pass through environment variables
        )

        # Always show output for debugging
        if result.stdout:
            console.print(f"[dim]{result.stdout}[/dim]")
        if result.stderr and result.returncode != 0:
            console.print(f"[dim red]Error output: {result.stderr}[/dim red]")

        if result.returncode == 0:
            # Success!
            console.print(
                Panel(
                    Text(t("validation_success"), style="bold green", justify="center")
                    + Text(f"\n\n{result.stdout}", style="green"),
                    border_style="green",
                    box=box.DOUBLE,
                )
            )
            return True
        else:
            # Failed
            console.print(
                Panel(
                    Text(t("validation_fail"), style="bold red", justify="center")
                    + Text(f"\n\n{result.stdout}", style="red"),
                    border_style="red",
                    box=box.ROUNDED,
                )
            )
            return False

    def play_level(self, level_path, level_name):
        """Play a single level with retro gaming UI"""
        mission = self.load_mission(level_path)

        # Show retro level start screen
        if RETRO_UI_ENABLED:
            level_num = int(level_name.split("-")[1]) if "level-" in level_name else 0
            show_level_start(
                level_num,
                mission["name"],
                mission["xp"],
                mission.get("difficulty", "beginner"),
            )
            input()  # Wait for player to press any key

        # Show mission briefing with metadata
        console.clear()

        # Display retro-style header
        if RETRO_UI_ENABLED:
            console.print(
                show_retro_header(
                    mission["name"], mission["xp"], self.progress["total_xp"]
                )
            )
            console.print()

        # Display difficulty and time estimate with gaming flair
        difficulty_colors = {
            "beginner": "green",
            "intermediate": "yellow",
            "advanced": "red",
            "expert": "magenta",
        }
        diff_color = difficulty_colors.get(
            mission.get("difficulty", "beginner"), "cyan"
        )

        difficulty_icons = {
            "beginner": "⚡",
            "intermediate": "⚡⚡",
            "advanced": "⚡⚡⚡",
            "expert": "💀",
        }
        diff_icon = difficulty_icons.get(mission.get("difficulty", "beginner"), "⚡")

        metadata = f"[{diff_color}]{diff_icon}[/{diff_color}] {mission.get('difficulty', 'Unknown').upper()}"
        metadata += f"  |  ⏱️  ~{mission.get('expected_time', '?')}"
        if "concepts" in mission:
            metadata += f"  |  🎯 {', '.join(mission['concepts'])}"

        console.print(Panel(metadata, border_style=diff_color, box=box.HEAVY))
        console.print()

        self.show_mission_briefing(mission, level_name)

        # Deploy the mission
        deployment_success = self.deploy_mission(level_path, level_name)
        
        # If deployment failed, offer to retry or skip
        if not deployment_success:
            console.print(t("deploy_mission_failed"))
            console.print(t("deploy_fail_reasons"))
            console.print(t("deploy_fail_1"))
            console.print(t("deploy_fail_2"))
            console.print(t("deploy_fail_3"))
            console.print()

            if Confirm.ask(t("deploy_skip_ask"), default=False):
                return True
            else:
                return False

        # Show terminal instructions prominently
        self.show_terminal_instructions(level_name)

        # Start with hint level 0 (no hints shown yet)
        current_hint_level = 0

        # Interactive loop with retro UI
        attempts = 0
        while True:
            console.print()

            # Show retro command menu
            if RETRO_UI_ENABLED:
                console.print(show_command_menu())
            else:
                console.print("=" * 60)
                console.print(t("cmd_menu_title"))
                console.print("=" * 60)
                console.print(f"  [cyan]check[/cyan]     - {t('cmd_check_desc')}")
                console.print(f"  [cyan]guide[/cyan]     - {t('cmd_guide_desc')}")
                console.print(f"  [cyan]hints[/cyan]     - {t('cmd_hints_desc')}")
                console.print(f"  [cyan]solution[/cyan]  - {t('cmd_solution_desc')}")
                console.print(f"  [cyan]validate[/cyan]  - {t('cmd_validate_desc')}")
                console.print(f"  [cyan]skip[/cyan]      - {t('cmd_skip_desc')}")
                console.print(f"  [cyan]quit[/cyan]      - {t('cmd_quit_desc')}")
                console.print("=" * 60)

            console.print()

            action = Prompt.ask(
                t("action_prompt"),
                choices=[
                    "check",
                    "guide",
                    "hints",
                    "solution",
                    "validate",
                    "skip",
                    "quit",
                ],
                default="check",
            )

            if action == "check":
                # Real-time status monitoring
                self.monitor_status(level_name, duration=10)

            elif action == "guide":
                if RETRO_UI_ENABLED:
                    show_power_up_notification("guide")
                self.show_step_by_step_guide(level_name)

            elif action == "hints":
                # Unlock next hint level
                current_hint_level += 1
                if RETRO_UI_ENABLED:
                    show_power_up_notification("hint")
                console.print()
                # Show only the newly unlocked hint (not all previous hints)
                self.show_progressive_hints(
                    level_path, current_hint_level, show_all=False
                )

            elif action == "solution":
                console.print(t("showing_solution"))
                if RETRO_UI_ENABLED:
                    show_power_up_notification("solution")
                self.show_solution_file(level_path)
                console.print(t("solution_ref_tip") + "\n")

            elif action == "validate":
                attempts += 1
                console.print(t("attempt_label", n=attempts))

                if self.validate_mission(level_path, level_name):
                    # Victory with retro UI!
                    if RETRO_UI_ENABLED:
                        xp_earned = mission["xp"]
                        self.progress["total_xp"] += xp_earned
                        show_victory(xp_earned, self.progress["total_xp"])
                    else:
                        # Standard success animation
                        console.print("\n")
                        for i in range(3):
                            console.print("⭐ " * 20)
                            time.sleep(0.2)

                        # Award XP
                        xp_earned = mission["xp"]
                        self.progress["total_xp"] += xp_earned

                    if level_name not in self.progress["completed_levels"]:
                        self.progress["completed_levels"].append(level_name)
                    self.save_progress()

                    if not RETRO_UI_ENABLED:
                        console.print(t("xp_earned", xp=xp_earned, total=self.progress["total_xp"]))
                    console.print(t("cleared_in", n=attempts))

                    # Check for milestones
                    if RETRO_UI_ENABLED:
                        completed_count = len(self.progress["completed_levels"])
                        if completed_count == 10:
                            celebrate_milestone("world_complete")
                        elif completed_count == 25:
                            celebrate_milestone("halfway")
                        elif completed_count == 49:
                            celebrate_milestone("final_boss")
                        elif completed_count == 50:
                            show_game_complete()

                    # Show debrief - THE LEARNING MOMENT!
                    self.show_debrief(level_path)
                    
                    # Pause before asking about next challenge
                    console.print(t("press_enter_continue"))
                    input()

                    if Confirm.ask(t("next_challenge"), default=True):
                        return True
                    else:
                        return False
                else:
                    # Unlock next hint on failure
                    current_hint_level = min(current_hint_level + 1, 3)
                    encouragement = [
                        t("encouragement_1"),
                        t("encouragement_2"),
                        t("encouragement_3"),
                        t("encouragement_4"),
                    ]
                    console.print(
                        f"\n[yellow]{encouragement[attempts % len(encouragement)]}[/yellow]\n"
                    )

                    if not Confirm.ask(t("try_again"), default=True):
                        return False

            elif action == "skip":
                if Confirm.ask(t("skip_confirm"), default=False):
                    return True

            elif action == "quit":
                console.print(t("quit_message"))
                sys.exit(0)

    def play_specific_level(self):
        """Allow user to select and play a specific level"""
        import re

        # Get all worlds and their levels
        worlds = {}
        all_worlds = [
            "world-1-basics",
            "world-2-deployments",
            "world-3-networking",
            "world-4-storage",
            "world-5-security",
        ]

        def natural_sort_key(path):
            """Extract numbers from path for natural sorting"""
            parts = re.split(r"(\d+)", path.name)
            return [int(part) if part.isdigit() else part for part in parts]

        # Collect all levels from all worlds
        for world_name in all_worlds:
            world_path = self.base_dir / "worlds" / world_name
            if world_path.exists():
                levels = sorted(
                    [d for d in world_path.iterdir() if d.is_dir()],
                    key=natural_sort_key,
                )
                worlds[world_name] = levels

        # Display all levels organized by world
        console.clear()
        console.print(
            Panel(t("select_level_title"), border_style="cyan")
        )
        console.print()

        level_choices = []
        display_list = []

        for world_name in all_worlds:
            if world_name not in worlds:
                continue

            world_display = (
                world_name.replace("world-", "World ").replace("-", " ").title()
            )
            console.print(f"\n[bold yellow]{world_display}[/bold yellow]")

            for level_path in worlds[world_name]:
                level_name = level_path.name
                # Check if completed
                status = (
                    "✅" if level_name in self.progress["completed_levels"] else "⭕"
                )

                # Load mission to get the name
                mission_file = level_path / "mission.yaml"
                if mission_file.exists():
                    with open(mission_file, "r", encoding='utf-8', errors='replace') as f:
                        mission = yaml.safe_load(f)
                        display_name = mission.get("name", level_name)
                else:
                    display_name = level_name

                level_num = len(level_choices) + 1
                level_choices.append((level_name, world_name, level_path))
                display_list.append(f"  [{level_num:2d}] {status} {display_name}")
                console.print(display_list[-1])

        console.print(f"\n[dim]{t('level_select_prompt')}[/dim]\n")

        # Get user selection
        choice = Prompt.ask(t("choose_level"), default="q")

        if choice.lower() == "q":
            console.print(t("returning_to_menu"))
            return

        try:
            level_index = int(choice) - 1
            if 0 <= level_index < len(level_choices):
                level_name, world_name, level_path = level_choices[level_index]

                # Update progress to this level
                self.progress["current_level"] = level_name
                self.progress["current_world"] = world_name
                self.save_progress()

                # Play the level
                self.play_level(level_path, level_name)

                # After playing, ask what to do next
                console.print(t("after_level_title"))
                console.print(t("after_level_1"))
                console.print(t("after_level_2"))
                console.print(t("after_level_q"))
                console.print()

                next_choice = Prompt.ask(
                    t("your_choice"), choices=["1", "2", "q"], default="q"
                )

                if next_choice == "1":
                    self.play_specific_level()  # Recursive call to play another
                elif next_choice == "2":
                    # Continue from this world
                    all_worlds_list = [
                        "world-1-basics",
                        "world-2-deployments",
                        "world-3-networking",
                        "world-4-storage",
                        "world-5-security",
                    ]
                    start_world_index = all_worlds_list.index(world_name)
                    for world in all_worlds_list[start_world_index:]:
                        if not self.play_world(world):
                            break
            else:
                console.print(t("invalid_level_num"))
                time.sleep(1)
                self.play_specific_level()
        except ValueError:
            console.print(t("invalid_number"))
            time.sleep(1)
            self.play_specific_level()

    def play_world(self, world_name):
        """Play all levels in a world"""
        world_path = self.base_dir / "worlds" / world_name

        if not world_path.exists():
            console.print(t("world_not_found", name=world_name))
            return False

        # Get all level directories with natural sorting (level-1, level-2, ..., level-10)
        import re

        def natural_sort_key(path):
            """Extract numbers from path for natural sorting"""
            parts = re.split(r"(\d+)", path.name)
            return [int(part) if part.isdigit() else part for part in parts]

        levels = sorted(
            [d for d in world_path.iterdir() if d.is_dir()], key=natural_sort_key
        )

        # Find where to resume from
        start_index = 0
        if self.progress.get("current_level"):
            # Try to find the current level in the list
            for i, level_path in enumerate(levels):
                if level_path.name == self.progress["current_level"]:
                    # If the level is already completed, start from the next one
                    if (
                        self.progress["current_level"]
                        in self.progress["completed_levels"]
                    ):
                        start_index = i + 1
                    else:
                        start_index = i
                    break

        # Play levels starting from resume point
        for level_path in levels[start_index:]:
            level_name = level_path.name

            # Save current level before playing
            self.progress["current_level"] = level_name
            self.progress["current_world"] = world_name
            self.save_progress()

            if not self.play_level(level_path, level_name):
                return False  # Player quit or stopped

        # World complete!
        console.clear()
        console.print(
            Panel(
                Text(t("world_complete_title"), style="bold green", justify="center")
                + Text(
                    f"\n\n{t('world_complete_xp', xp=self.progress['total_xp'])}",
                    style="yellow",
                    justify="center",
                ),
                border_style="green",
                box=box.DOUBLE,
            )
        )
        time.sleep(2)

        return True  # World completed successfully


def main():
    game = K8sQuest()

    # Language selection (first launch or stored preference)
    stored_lang = game.progress.get("language")
    if stored_lang:
        set_lang(stored_lang)
    else:
        console.print("\n[cyan]Language / Язык:[/cyan]")
        console.print("  [en] English (default)")
        console.print("  [ru] Русский")
        lang = Prompt.ask("Choice / Выбор", choices=["en", "ru"], default="en")
        set_lang(lang)
        game.progress["language"] = lang
        game.save_progress()

    # First time setup - get player name
    if game.progress["player_name"] in ("Padawan", "Падаван"):
        console.print()
        game.progress["player_name"] = get_player_name(console)
        game.save_progress()
        console.print(t("welcome_name", name=game.progress["player_name"]))
        time.sleep(1)

    game.show_welcome()

    # All 5 worlds in order
    all_worlds = [
        "world-1-basics",
        "world-2-deployments",
        "world-3-networking",
        "world-4-storage",
        "world-5-security",
    ]

    # Check if there's progress to resume
    has_progress = len(game.progress["completed_levels"]) > 0 or game.progress.get(
        "current_level"
    )

    if has_progress:
        current_level = game.progress.get("current_level", "None")
        current_world = game.progress.get("current_world", "world-1-basics")
        completed_count = len(game.progress["completed_levels"])

        console.print(
            Panel(
                f"{t('resume_detected')}\n\n"
                f"{t('resume_current_level', level=current_level)}\n"
                f"{t('resume_completed', n=completed_count)}\n"
                f"{t('resume_total_xp', xp=game.progress['total_xp'])}",
                title=f"[bold]{t('resume_title')}[/bold]",
                border_style="yellow",
            )
        )
        console.print()

        # Offer three options
        console.print(t("choose_option"))
        console.print(t("option_continue"))
        console.print(t("option_specific"))
        console.print(t("option_restart"))
        console.print(t("option_quit"))
        console.print()

        choice = Prompt.ask(t("your_choice"), choices=["1", "2", "3", "q"], default="1")

        if choice == "1":
            # Find which world to start from
            start_world_index = 0
            for i, world in enumerate(all_worlds):
                if world == current_world:
                    start_world_index = i
                    break

            # Play from current world through to the end
            for world in all_worlds[start_world_index:]:
                if not game.play_world(world):
                    break  # Player quit

        elif choice == "2":
            # Play specific level
            game.play_specific_level()

        elif choice == "3":
            game.progress["current_level"] = None
            game.progress["completed_levels"] = []
            game.progress["total_xp"] = 0
            game.save_progress()

            # Play all worlds from the beginning
            for world in all_worlds:
                if not game.play_world(world):
                    break  # Player quit
        else:
            console.print(t("see_you_later"))
    else:
        if Confirm.ask(t("ready_to_start"), default=True):
            # Play all worlds from the beginning
            for world in all_worlds:
                if not game.play_world(world):
                    break  # Player quit
        else:
            console.print(t("see_you_later"))


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        console.print(t("game_interrupted"))
        sys.exit(0)
