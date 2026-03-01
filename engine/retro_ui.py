#!/usr/bin/env python3
"""
K8sQuest Retro Gaming UI - Contra/Mario Style
ASCII art, animations, and classic arcade aesthetics
"""

import time
import random
from rich.console import Console
from rich.panel import Panel
from rich.text import Text
from rich.align import Align
from rich import box

from i18n import t

console = Console()

# Retro Gaming ASCII Art
KUBECTL_HERO = r"""
    ⚔️
   /|\    
   / \    
 KUBECTL 
  HERO!  
"""

KUBERNETES_LOGO = r"""
    ⎈⎈⎈
   ⎈⎈⎈⎈⎈
  ⎈⎈⎈⎈⎈⎈⎈
 ⎈⎈⎈⎈⎈⎈⎈⎈⎈
⎈⎈⎈ K8s ⎈⎈⎈
 ⎈⎈⎈⎈⎈⎈⎈⎈⎈
  ⎈⎈⎈⎈⎈⎈⎈
   ⎈⎈⎈⎈⎈
    ⎈⎈⎈
"""

LEVEL_START_BANNER = r"""
╔══════════════════════════════════════════╗
║  ███╗   ███╗██╗███████╗███████╗██╗ ██████╗ ███╗   ██╗
║  ████╗ ████║██║██╔════╝██╔════╝██║██╔═══██╗████╗  ██║
║  ██╔████╔██║██║███████╗███████╗██║██║   ██║██╔██╗ ██║
║  ██║╚██╔╝██║██║╚════██║╚════██║██║██║   ██║██║╚██╗██║
║  ██║ ╚═╝ ██║██║███████║███████║██║╚██████╔╝██║ ╚████║
║  ╚═╝     ╚═╝╚═╝╚══════╝╚══════╝╚═╝ ╚═════╝ ╚═╝  ╚═══╝
║               🎮 READY PLAYER ONE! 🎮                  
╚══════════════════════════════════════════╝
"""

VICTORY_SCREEN = r"""
██╗   ██╗██╗ ██████╗████████╗ ██████╗ ██████╗ ██╗   ██╗██╗
██║   ██║██║██╔════╝╚══██╔══╝██╔═══██╗██╔══██╗╚██╗ ██╔╝██║
██║   ██║██║██║        ██║   ██║   ██║██████╔╝ ╚████╔╝ ██║
╚██╗ ██╔╝██║██║        ██║   ██║   ██║██╔══██╗  ╚██╔╝  ╚═╝
 ╚████╔╝ ██║╚██████╗   ██║   ╚██████╔╝██║  ██║   ██║   ██╗
  ╚═══╝  ╚═╝ ╚═════╝   ╚═╝    ╚═════╝ ╚═╝  ╚═╝   ╚═╝   ╚═╝
"""

GAME_OVER = r"""
╔═══════════════════════════════════════════════════════╗
║   ██████╗  █████╗ ███╗   ███╗███████╗                ║
║  ██╔════╝ ██╔══██╗████╗ ████║██╔════╝                ║
║  ██║  ███╗███████║██╔████╔██║█████╗                  ║
║  ██║   ██║██╔══██║██║╚██╔╝██║██╔══╝                  ║
║  ╚██████╔╝██║  ██║██║ ╚═╝ ██║███████╗                ║
║   ╚═════╝ ╚═╝  ╚═╝╚═╝     ╚═╝╚══════╝                ║
║   ██████╗ ██╗   ██╗███████╗██████╗                   ║
║  ██╔═══██╗██║   ██║██╔════╝██╔══██╗                  ║
║  ██║   ██║██║   ██║█████╗  ██████╔╝                  ║
║  ██║   ██║╚██╗ ██╔╝██╔══╝  ██╔══██╗                  ║
║  ╚██████╔╝ ╚████╔╝ ███████╗██║  ██║                  ║
║   ╚═════╝   ╚═══╝  ╚══════╝╚═╝  ╚═╝                  ║
╚═══════════════════════════════════════════════════════╝
"""

LIVES_DISPLAY = [
    "❤️❤️❤️",
    "❤️❤️🖤",
    "❤️🖤🖤",
    "🖤🖤🖤"
]

WORLD_BANNERS = {
    "world-1": r"""
    ╔═══════════════════════════════════════╗
    ║   🌍 WORLD 1: KUBERNETES BASICS 🌍   ║
    ║      ⚡ Difficulty: BEGINNER ⚡      ║
    ╚═══════════════════════════════════════╝
    """,
    "world-2": r"""
    ╔═══════════════════════════════════════╗
    ║ 🔥 WORLD 2: DEPLOYMENTS & SCALING 🔥 ║
    ║    ⚡ Difficulty: INTERMEDIATE ⚡    ║
    ╚═══════════════════════════════════════╝
    """,
    "world-3": r"""
    ╔═══════════════════════════════════════╗
    ║   🌐 WORLD 3: NETWORKING NINJA 🌐    ║
    ║    ⚡ Difficulty: INTERMEDIATE ⚡    ║
    ╚═══════════════════════════════════════╝
    """,
    "world-4": r"""
    ╔═══════════════════════════════════════╗
    ║  💾 WORLD 4: STORAGE & STATEFUL 💾   ║
    ║      ⚡ Difficulty: ADVANCED ⚡      ║
    ╚═══════════════════════════════════════╝
    """,
    "world-5": r"""
    ╔═══════════════════════════════════════╗
    ║   🛡️ WORLD 5: SECURITY & OPS 🛡️     ║
    ║      ⚡ Difficulty: EXPERT ⚡       ║
    ╚═══════════════════════════════════════╝
    """
}

COIN_ANIMATION = ["⭐", "💫", "✨", "💎", "⭐"]
POWER_UP = "🍄"
STAR = "⭐"
TROPHY = "🏆"

def typewriter_effect(text, delay=0.03, style="bold green"):
    """Print text with typewriter effect"""
    for char in text:
        console.print(char, end="", style=style)
        time.sleep(delay)
    console.print()

def flash_text(text, count=3, delay=0.3, style="bold yellow"):
    """Flash text on/off"""
    for _ in range(count):
        console.print(text, style=style)
        time.sleep(delay)
        console.clear()
        time.sleep(delay)
    console.print(text, style=style)

def show_retro_welcome():
    """Display retro-style welcome screen"""
    console.clear()
    
    # Main title with animation
    title_art = r"""
    ╦╔═╔═╗╔═╗ ╦ ╦╔═╗╔═╗╔╦╗
    ╠╩╗╚═╗║═╬╗║ ║║╣ ╚═╗ ║ 
    ╩ ╩╚═╝╚═╝╚╚═╝╚═╝╚═╝ ╩ 
    """
    
    console.print(title_art, style="bold cyan")
    console.print()
    console.print(Align.center(t("retro_welcome_game")), style="bold yellow")
    console.print(Align.center("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"), style="cyan")
    console.print()

    # Animated loading
    with console.status(f"[bold green]{t('retro_loading')}", spinner="dots"):
        time.sleep(1.5)

    console.print()
    console.print(Align.center(t("retro_press_start")), style="bold magenta blink")
    console.print()

def show_world_entry(world_num):
    """Animated world entry screen"""
    console.clear()
    
    world_key = f"world-{world_num}"
    if world_key in WORLD_BANNERS:
        console.print(WORLD_BANNERS[world_key], style="bold yellow")
    
    # Countdown
    for i in range(3, 0, -1):
        console.print(Align.center(f"⏱️  {i}"), style="bold red")
        time.sleep(0.5)
        console.clear()
        if world_key in WORLD_BANNERS:
            console.print(WORLD_BANNERS[world_key], style="bold yellow")
    
    console.print(Align.center(t("retro_go")), style="bold green")
    time.sleep(1)

def show_level_start(level_num, title, xp, difficulty):
    """Show level start screen like classic games"""
    console.clear()
    
    console.print(LEVEL_START_BANNER, style="bold cyan")
    console.print()
    
    # Level info
    info_panel = Panel(
        f"[bold yellow]{t('retro_level_label', n=level_num)}[/bold yellow]\n"
        f"[cyan]{title}[/cyan]\n\n"
        f"[green]{t('retro_xp_reward', xp=xp)}[/green]\n"
        f"[magenta]{t('retro_difficulty', diff=difficulty.upper())}[/magenta]",
        border_style="yellow",
        box=box.DOUBLE,
        title=f"[bold red]{t('retro_mission_briefing')}[/bold red]"
    )

    console.print(Align.center(info_panel))
    console.print()
    console.print(Align.center(t("retro_press_any_key")), style="dim")

def show_victory(xp_earned, total_xp):
    """Victory screen with celebration"""
    import os
    
    # XP Animation - cycles through coin emojis
    for coin in COIN_ANIMATION:
        # Clear screen using both methods for compatibility
        os.system('clear' if os.name != 'nt' else 'cls')
        console.print(VICTORY_SCREEN, style="bold green")
        console.print()
        console.print(Align.center(t("retro_mission_complete")), style="bold yellow")
        console.print()
        console.print(Align.center(f"{coin} +{xp_earned} XP {coin}"), style="bold yellow")
        time.sleep(0.4)

    # Final victory screen (no more animation)
    os.system('clear' if os.name != 'nt' else 'cls')
    console.print(VICTORY_SCREEN, style="bold green")
    console.print()
    console.print(Align.center(t("retro_mission_complete")), style="bold yellow")
    console.print()
    console.print(Align.center(t("retro_xp_plus", xp=xp_earned)), style="bold yellow")
    console.print(Align.center(t("retro_total_xp", xp=total_xp)), style="bold cyan")
    console.print()

def show_game_complete():
    """Final game completion screen"""
    console.clear()
    
    console.print(VICTORY_SCREEN, style="bold yellow")
    console.print()
    console.print(Align.center(t("retro_kubernetes_master")), style="bold yellow")
    console.print()
    console.print(Align.center(t("retro_conquered_all")), style="bold green")
    console.print(Align.center(t("retro_perfect")), style="bold cyan")
    console.print()
    
    # Fireworks
    for _ in range(5):
        firework = random.choice(["💥", "✨", "🎆", "🎇", "⭐"])
        console.print(Align.center(f"{firework} {firework} {firework}"), style="bold yellow")
        time.sleep(0.3)

def show_hp_bar(current_hp, max_hp=3):
    """Show health/lives bar like classic games"""
    hearts = "❤️" * current_hp + "🖤" * (max_hp - current_hp)
    return f"[bold red]{t('retro_lives')} {hearts}[/bold red]"

def show_xp_bar(current_xp, max_xp=10200):
    """Show XP progress bar"""
    percentage = (current_xp / max_xp) * 100
    filled = int(percentage / 5)
    bar = "█" * filled + "░" * (20 - filled)
    return f"[bold yellow]XP: [{bar}] {current_xp}/{max_xp}[/bold yellow]"

def show_command_menu():
    """Show retro-style command menu"""
    menu = Panel(
        f"[bold cyan]{t('retro_game_commands')}[/bold cyan]\n\n"
        f"{t('retro_cmd_check')}\n"
        f"{t('retro_cmd_guide')}\n"
        f"{t('retro_cmd_hints')}\n"
        f"{t('retro_cmd_solution')}\n"
        f"{t('retro_cmd_validate')}\n"
        f"{t('retro_cmd_skip')}\n"
        f"{t('retro_cmd_quit')}",
        border_style="cyan",
        box=box.HEAVY,
        title=f"[bold red]{t('retro_actions_title')}[/bold red]"
    )
    return menu

def show_power_up_notification(power_up_type):
    """Show power-up collection notification"""
    power_ups = {
        "hint": ("💡", t("retro_powerup_hint")),
        "guide": ("📖", t("retro_powerup_guide")),
        "solution": ("📄", t("retro_powerup_solution")),
        "skip": ("⏭️", t("retro_powerup_skip")),
        "complete": ("⭐", t("retro_powerup_complete")),
    }

    icon, text = power_ups.get(power_up_type, ("✨", t("retro_powerup_default")))
    
    console.print()
    console.print(Panel(
        f"[bold yellow]{icon} {text} {icon}[/bold yellow]",
        border_style="yellow",
        box=box.DOUBLE
    ))
    console.print()

def show_loading_animation(text="Loading", duration=2):
    """Show retro loading animation"""
    frames = ["⠋", "⠙", "⠹", "⠸", "⠼", "⠴", "⠦", "⠧", "⠇", "⠏"]
    end_time = time.time() + duration
    
    i = 0
    while time.time() < end_time:
        frame = frames[i % len(frames)]
        console.print(f"\r{frame} {text}...", end="", style="bold cyan")
        time.sleep(0.1)
        i += 1
    
    console.print(f"\r✓ {text} complete!", style="bold green")

def show_error_screen(error_message):
    """Show error in retro style"""
    console.print()
    console.print(Panel(
        f"[bold red]{t('retro_error_title_text')}[/bold red]\n\n"
        f"[yellow]{error_message}[/yellow]\n\n"
        f"[dim]{t('retro_error_continue')}[/dim]",
        border_style="red",
        box=box.HEAVY,
        title=f"[bold red]{t('retro_error_system_alert')}[/bold red]"
    ))
    console.print()

def show_retro_header(level_name, xp, total_xp):
    """Show retro-style header with stats"""
    header = (
        f"[bold cyan]═══════════════════════════════════════════════════════════[/bold cyan]\n"
        f"[bold yellow]🎮 K8SQUEST[/bold yellow]  │  "
        f"[cyan]{t('retro_header_level')} {level_name}[/cyan]  │  "
        f"[green]XP: {total_xp}[/green]  │  "
        f"[yellow]⭐ {t('retro_header_reward')} +{xp}[/yellow]\n"
        f"[bold cyan]═══════════════════════════════════════════════════════════[/bold cyan]"
    )
    return header

def show_8bit_separator(char="═", length=60, style="cyan"):
    """Show retro separator line"""
    console.print(char * length, style=style)

def celebrate_milestone(milestone_type):
    """Celebrate achievements with retro animations"""
    celebrations = {
        "world_complete": (t("retro_milestone_world"), "bold green"),
        "halfway": (t("retro_milestone_halfway"), "bold yellow"),
        "final_boss": (t("retro_milestone_final"), "bold red"),
        "master": (t("retro_milestone_master"), "bold yellow"),
    }
    
    message, style = celebrations.get(milestone_type, ("🎉 ACHIEVEMENT!", "bold cyan"))
    
    console.print()
    flash_text(f"{'─' * 50}\n{' ' * 10}{message}\n{'─' * 50}", count=3, style=style)
    console.print()

# Konami Code Easter Egg
KONAMI_CODE = ["↑", "↑", "↓", "↓", "←", "→", "←", "→", "B", "A"]

def check_konami_code(input_sequence):
    """Check if player entered Konami code"""
    if input_sequence == KONAMI_CODE:
        console.print()
        console.print(t("retro_konami_activated"), style="bold yellow blink")
        console.print(t("retro_konami_xp"), style="bold green")
        console.print(t("retro_konami_hints"), style="bold cyan")
        console.print()
        return True
    return False
