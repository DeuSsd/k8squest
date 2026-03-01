#!/usr/bin/env python3
"""
Player name generator for K8sQuest
Generates cool DevOps/SRE themed usernames
"""

import random

from i18n import t

ADJECTIVES = [
    "Swift", "Clever", "Bold", "Wise", "Brave", "Sharp", "Quick", "Stellar",
    "Cloud", "Quantum", "Digital", "Cyber", "Ninja", "Master", "Elite", "Pro",
    "Turbo", "Super", "Mega", "Ultra", "Alpha", "Beta", "Prime", "Core",
    "Peak", "Apex", "Vertex", "Summit", "Zenith", "Phoenix"
]

NOUNS = [
    "DevOps", "SRE", "Engineer", "Ops", "Admin", "Architect", "Wizard", "Guru",
    "Ninja", "Samurai", "Knight", "Guardian", "Sentinel", "Warden", "Keeper",
    "Deployer", "Debugger", "Builder", "Coder", "Hacker", "Crafter", "Maker",
    "Cluster", "Pod", "Node", "Helm", "Kubectl", "Docker", "Kube", "Operator"
]

def generate_random_name():
    """Generate a random cool DevOps name"""
    adjective = random.choice(ADJECTIVES)
    noun = random.choice(NOUNS)
    number = random.randint(1, 99)
    
    # Randomly choose format
    formats = [
        f"{adjective}{noun}",
        f"{adjective}{noun}{number}",
        f"{noun}{adjective}",
        f"{adjective}-{noun}",
    ]
    
    return random.choice(formats)

def get_player_name(console, current_name=None):
    """Get player name - either ask user or generate random"""
    from rich.prompt import Prompt, Confirm

    if current_name and current_name not in ("Padawan", "Падаван"):
        # Already have a name
        if Confirm.ask(t("name_continue_as", name=current_name), default=True):
            return current_name

    # Offer choices
    console.print(t("name_choose_identity"))
    console.print(t("name_option_1"))
    console.print(t("name_option_2"))
    console.print(t("name_option_3"))
    console.print()

    choice = Prompt.ask(t("name_prompt"), choices=["1", "2", "3"], default="2")

    if choice == "1":
        name = Prompt.ask(t("name_enter"), default=t("name_default"))
        return name.strip()
    elif choice == "2":
        generated = generate_random_name()
        console.print(t("name_generated", name=generated))
        if Confirm.ask(t("name_use"), default=True):
            return generated
        else:
            # Try again or enter custom
            return get_player_name(console, current_name)
    else:
        return t("name_padawan")

if __name__ == "__main__":
    # Test the generator
    print("Sample random names:")
    for _ in range(10):
        print(f"  • {generate_random_name()}")
