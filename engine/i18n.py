#!/usr/bin/env python3
"""
K8sQuest Internationalization (i18n) module
Supports English (en) and Russian (ru)
"""

_LANG = "en"


def set_lang(lang: str) -> None:
    global _LANG
    _LANG = lang if lang in ("en", "ru") else "en"


def get_lang() -> str:
    return _LANG


def t(key: str, **kwargs) -> str:
    """Get translated string by key. Falls back to English if key not found."""
    lang_strings = _STRINGS.get(_LANG, _STRINGS["en"])
    text = lang_strings.get(key)
    if text is None:
        text = _STRINGS["en"].get(key, key)
    if kwargs:
        return text.format(**kwargs)
    return text


_STRINGS = {
    "en": {
        # === system messages ===
        "retro_ui_unavailable": "ℹ️  Retro UI not available, using standard interface",
        "safety_module_missing": "⚠️  Warning: Safety guards module not found. Running without protection.",

        # === PaginatedDisplay navigation ===
        "nav_label": "Navigation:",
        "nav_next_word": "next",
        "nav_back_word": "back",
        "nav_start_word": "go to start",
        "nav_skip_word": "skip debrief",
        "nav_finish_word": "finishes",
        "nav_press_enter": "Press ENTER to continue",
        "page_indicator": "Page {page_num}/{total_pages}",

        # === Welcome screen stats ===
        "player_status_title": "⚡ PLAYER STATUS ⚡",
        "stat_player": "🎮 PLAYER",
        "stat_total_xp": "💎 TOTAL XP",
        "stat_levels_cleared": "⭐ LEVELS CLEARED",
        "stat_progress": "📊 PROGRESS",
        "stat_current_mission": "🎯 CURRENT MISSION",
        "stat_shields": "🛡️  SHIELDS",
        "shield_active": "🛡️  ACTIVE",
        "shield_disabled": "⚠️  DISABLED",
        "safety_panel_title": "🔰 SAFETY PROTOCOLS",
        "safety_panel_content": (
            "[green]🛡️  DEFENSE SYSTEMS ONLINE[/green]\n"
            "[dim]✓ Prevents cluster destruction\n"
            "✓ Namespace protection active\n"
            "✓ Safe mode engaged\n"
            "Type 'safety info' for shield details[/dim]"
        ),

        # === Mission briefing ===
        "mission_label": "Mission",
        "objective_label": "Objective",
        "xp_reward_label": "XP Reward",
        "level_label": "Level",

        # === Hints ===
        "no_hints": "[yellow]No hints available for this level[/yellow]",
        "hints_header": "💡 Hints (Unlocked: {unlocked}/{total})",
        "hint_label": "Hint {n}",
        "hint_locked": "Hint {n}: 🔒 Locked - try again to unlock",
        "hint_prev_unlocked": "Hint {n}: ✅ Previously unlocked (type 'hints' to see all)",
        "all_hints_unlocked": "\n[yellow]All hints have been unlocked![/yellow]",
        "type_hints_again": "[dim]Type 'hints' again to see all hints[/dim]",

        # === Debrief ===
        "no_debrief": "[yellow]No debrief available for this level[/yellow]",
        "debrief_title": "🎓 Mission Debrief - What You Learned",

        # === Solution ===
        "no_solution": "[yellow]No solution file available for this level[/yellow]",
        "solution_title": "📄 solution.yaml",
        "solution_tip": "[dim]💡 Tip: You can use this as a reference to fix the issue[/dim]",
        "solution_ref_tip": "[dim]💡 Use this as reference to fix the broken configuration[/dim]",
        "solution_ask": "[yellow]📄 Would you like to see the solution.yaml file?[/yellow]",
        "showing_solution": "\n[yellow]📄 Showing solution file...[/yellow]\n",

        # === Resource status ===
        "no_resources": "No resources found",
        "timeout": "Timeout",

        # === Terminal instructions ===
        "terminal_title": "⚠️  IMPORTANT",
        "terminal_content": (
            "[bold yellow]📟 OPEN A NEW TERMINAL WINDOW[/bold yellow]\n\n"
            "[cyan]While this game is running:[/cyan]\n"
            "1️⃣  Open a NEW terminal window/tab\n"
            "2️⃣  Use kubectl commands to fix the issue:\n"
            "    • [dim]kubectl edit, scale, patch, etc.[/dim]\n"
            "    • [dim]Or apply solution.yaml from level folder[/dim]\n"
            "3️⃣  Come back here and choose 'validate' or 'check'\n\n"
            "[dim]💡 Tip: Use Cmd+T (Mac) or Ctrl+Shift+T (Linux) to open a new tab[/dim]"
        ),

        # === Monitoring ===
        "monitoring": "\n[yellow]👀 Monitoring status for {duration} seconds...[/yellow]\n",
        "monitor_col_time": "Time",
        "monitor_col_status": "Status",

        # === Guide ===
        "guide_title": "📚 Beginner's Guide",
        "no_guide": "No guide available for this level.",

        # === Deployment ===
        "deploying": "\n[yellow]🚀 Deploying mission environment...[/yellow]",
        "deploy_task_namespace": "Setting up namespace...",
        "deploy_task_resources": "Deploying broken resources...",
        "deploy_task_ready": "✅ Environment ready!",
        "deploy_namespace_fail": "\n[red]⚠️  Failed to create namespace:[/red]",
        "deploy_context_hint": "[yellow]💡 Hint: Make sure your kubectl context is set correctly[/yellow]",
        "deploy_context_cmd": "[dim]Run: kubectl config use-context kind-k8squest[/dim]",
        "deploy_setup_script": "[yellow]Running level setup script...[/yellow]",
        "deploy_setup_failed": "[red]Setup failed:[/red]",
        "deploy_failed": "[red]Deployment failed:[/red]",
        "mission_deployed_title": "🔴 MISSION DEPLOYED WITH BUGS! 🔴",
        "mission_deployed_body": "Something is broken in the Kubernetes cluster.",
        "mission_deployed_goal": "Your mission: Find and fix the issue!",

        # === Mission deployment failure ===
        "deploy_mission_failed": "\n[red]⚠️  Mission deployment failed![/red]",
        "deploy_fail_reasons": "[yellow]This usually means:[/yellow]",
        "deploy_fail_1": "  1. kubectl context is not set to 'kind-k8squest'",
        "deploy_fail_2": "  2. Kind cluster is not running",
        "deploy_fail_3": "  3. Docker is not running",
        "deploy_skip_ask": "Would you like to skip this level?",

        # === Validation ===
        "validating": "\n[yellow]🔍 Validating your solution...[/yellow]\n",
        "validation_success": "✅ MISSION COMPLETE! ✅",
        "validation_fail": "❌ Not quite there yet...",

        # === Play level interactive loop ===
        "cmd_menu_title": "[bold cyan]🎮 What would you like to do?[/bold cyan]",
        "cmd_check_desc": "👁️  Monitor the resource status",
        "cmd_guide_desc": "📖 Step-by-step instructions",
        "cmd_hints_desc": "💡 Helpful kubectl commands",
        "cmd_solution_desc": "📄 View the solution.yaml file",
        "cmd_validate_desc": "✅ Test if you've fixed it",
        "cmd_skip_desc": "⏭️  Skip this level",
        "cmd_quit_desc": "🚪 Exit the game",
        "action_prompt": "⚔️  Choose your action",
        "attempt_label": "\n[dim]⚔️  ATTEMPT #{n}[/dim]",
        "xp_earned": "\n[bold yellow]🌟 +{xp} XP! Total: {total} XP[/bold yellow]",
        "cleared_in": "[dim]⚡ Cleared in {n} attempt(s)[/dim]\n",
        "encouragement_1": "Don't give up! You're learning! 💪",
        "encouragement_2": "Every mistake teaches you something! 🧠",
        "encouragement_3": "Try the 'guide' option for step-by-step help! 📚",
        "encouragement_4": "Use 'check' to see real-time status! 👀",
        "try_again": "Try again?",
        "press_enter_continue": "\n[dim]Press Enter to continue...[/dim]",
        "next_challenge": "Ready for the next challenge?",
        "skip_confirm": "Skip this level? (No XP will be awarded)",
        "quit_message": "\n[yellow]👋 Thanks for playing K8sQuest! Progress saved.[/yellow]\n",

        # === Level selection ===
        "select_level_title": "[bold cyan]Select a Level to Play[/bold cyan]",
        "level_select_prompt": "Enter level number or 'q' to quit",
        "choose_level": "Choose a level",
        "returning_to_menu": "\n[yellow]Returning to menu...[/yellow]\n",
        "invalid_level_num": "[red]Invalid level number[/red]",
        "invalid_number": "[red]Please enter a valid number[/red]",
        "after_level_title": "\n[cyan]What would you like to do?[/cyan]",
        "after_level_1": "  [1] Play another level",
        "after_level_2": "  [2] Continue from here",
        "after_level_q": "  [q] Quit",

        # === World ===
        "world_not_found": "[red]Error: World '{name}' not found[/red]",
        "world_complete_title": "🎉 WORLD COMPLETE! 🎉",
        "world_complete_xp": "Total XP: {xp}",

        # === Main menu ===
        "resume_title": "Continue Your Journey",
        "resume_detected": "[yellow]📍 Resume Point Detected[/yellow]",
        "resume_current_level": "Current Level: [cyan]{level}[/cyan]",
        "resume_completed": "Completed: [green]{n}[/green] levels",
        "resume_total_xp": "Total XP: [yellow]{xp}[/yellow]",
        "choose_option": "[cyan]Choose an option:[/cyan]",
        "option_continue": "  [1] Continue from where you left off",
        "option_specific": "  [2] Play a specific level",
        "option_restart": "  [3] Start from the beginning",
        "option_quit": "  [q] Quit",
        "your_choice": "Your choice",
        "see_you_later": "\n[yellow]See you later, Padawan![/yellow]\n",
        "ready_to_start": "Ready to start your training?",
        "game_interrupted": "\n\n[yellow]👋 Game interrupted. Progress saved![/yellow]\n",
        "welcome_name": "\n[green]✨ Welcome, {name}![/green]\n",

        # === player_name.py ===
        "name_continue_as": "Continue as [cyan]{name}[/cyan]?",
        "name_choose_identity": "\n[yellow]📝 Choose Your Identity:[/yellow]\n",
        "name_option_1": "  1. Enter a custom name",
        "name_option_2": "  2. Generate a random cool name",
        "name_option_3": "  3. Stay as 'Padawan' (default)",
        "name_prompt": "Your choice",
        "name_enter": "Enter your name",
        "name_default": "K8s Explorer",
        "name_generated": "\n[green]✨ Generated name: [bold]{name}[/bold][/green]",
        "name_use": "Use this name?",
        "name_padawan": "Padawan",

        # === retro_ui.py ===
        "retro_welcome_game": "🎮 KUBERNETES ADVENTURE GAME 🎮",
        "retro_loading": "🕹️  LOADING GAME...",
        "retro_press_start": "✨ PRESS START TO BEGIN ✨",
        "retro_go": "🚀 GO! GO! GO!",
        "retro_mission_briefing": "🎯 MISSION BRIEFING",
        "retro_level_label": "LEVEL {n}",
        "retro_xp_reward": "⭐ XP REWARD: {xp}",
        "retro_difficulty": "⚡ DIFFICULTY: {diff}",
        "retro_press_any_key": "⌨️  Press any key to start...",
        "retro_mission_complete": "🎊 MISSION COMPLETE! 🎊",
        "retro_xp_plus": "⭐ +{xp} XP ⭐",
        "retro_total_xp": "💎 TOTAL XP: {xp} 💎",
        "retro_kubernetes_master": "🏆🏆🏆 KUBERNETES MASTER! 🏆🏆🏆",
        "retro_conquered_all": "YOU'VE CONQUERED ALL 50 LEVELS!",
        "retro_perfect": "⎈⎈⎈ PERFECT! ⎈⎈⎈",
        "retro_lives": "LIVES:",
        "retro_game_commands": "🎮 GAME COMMANDS 🎮",
        "retro_actions_title": "⚔️ ACTIONS",
        "retro_cmd_check": "[yellow]check[/yellow]     - 👁️  Monitor resources",
        "retro_cmd_guide": "[yellow]guide[/yellow]     - 📖 Step-by-step solution",
        "retro_cmd_hints": "[yellow]hints[/yellow]     - 💡 Progressive hints",
        "retro_cmd_solution": "[yellow]solution[/yellow]  - 📄 View solution.yaml",
        "retro_cmd_validate": "[yellow]validate[/yellow]  - ✅ Test your fix",
        "retro_cmd_skip": "[yellow]skip[/yellow]      - ⏭️  Skip level",
        "retro_cmd_quit": "[yellow]quit[/yellow]      - 🚪 Save & exit",
        "retro_powerup_hint": "HINT UNLOCKED!",
        "retro_powerup_guide": "GUIDE ACTIVATED!",
        "retro_powerup_solution": "SOLUTION REVEALED!",
        "retro_powerup_skip": "LEVEL SKIP!",
        "retro_powerup_complete": "LEVEL CLEARED!",
        "retro_powerup_default": "POWER UP!",
        "retro_error_title_text": "❌ ERROR! ❌",
        "retro_error_system_alert": "⚠️  SYSTEM ALERT",
        "retro_error_continue": "Press any key to continue...",
        "retro_header_level": "Level:",
        "retro_header_reward": "Reward:",
        "retro_milestone_world": "🌍 WORLD CLEARED!",
        "retro_milestone_halfway": "🔥 HALFWAY THERE!",
        "retro_milestone_final": "👾 FINAL BOSS UNLOCKED!",
        "retro_milestone_master": "🏆 KUBERNETES MASTER!",
        "retro_konami_activated": "🎮 KONAMI CODE ACTIVATED! 🎮",
        "retro_konami_xp": "⭐ +1000 BONUS XP! ⭐",
        "retro_konami_hints": "💫 ALL HINTS UNLOCKED! 💫",
    },

    "ru": {
        # === system messages ===
        "retro_ui_unavailable": "ℹ️  Ретро-интерфейс недоступен, используется стандартный",
        "safety_module_missing": "⚠️  Предупреждение: Модуль защиты не найден. Работа без защиты.",

        # === PaginatedDisplay navigation ===
        "nav_label": "Навигация:",
        "nav_next_word": "далее",
        "nav_back_word": "назад",
        "nav_start_word": "в начало",
        "nav_skip_word": "пропустить",
        "nav_finish_word": "завершить",
        "nav_press_enter": "Нажмите ENTER для продолжения",
        "page_indicator": "Страница {page_num}/{total_pages}",

        # === Welcome screen stats ===
        "player_status_title": "⚡ СТАТУС ИГРОКА ⚡",
        "stat_player": "🎮 ИГРОК",
        "stat_total_xp": "💎 ВСЕГО XP",
        "stat_levels_cleared": "⭐ УРОВНЕЙ ПРОЙДЕНО",
        "stat_progress": "📊 ПРОГРЕСС",
        "stat_current_mission": "🎯 ТЕКУЩАЯ МИССИЯ",
        "stat_shields": "🛡️  ЩИТЫ",
        "shield_active": "🛡️  АКТИВНЫ",
        "shield_disabled": "⚠️  ОТКЛЮЧЕНЫ",
        "safety_panel_title": "🔰 ПРОТОКОЛЫ ЗАЩИТЫ",
        "safety_panel_content": (
            "[green]🛡️  СИСТЕМЫ ЗАЩИТЫ АКТИВНЫ[/green]\n"
            "[dim]✓ Предотвращает разрушение кластера\n"
            "✓ Защита пространств имён активна\n"
            "✓ Безопасный режим включён\n"
            "Введите 'safety info' для деталей[/dim]"
        ),

        # === Mission briefing ===
        "mission_label": "Миссия",
        "objective_label": "Цель",
        "xp_reward_label": "Награда XP",
        "level_label": "Уровень",

        # === Hints ===
        "no_hints": "[yellow]Подсказки для этого уровня отсутствуют[/yellow]",
        "hints_header": "💡 Подсказки (Открыто: {unlocked}/{total})",
        "hint_label": "Подсказка {n}",
        "hint_locked": "Подсказка {n}: 🔒 Заблокирована — попробуй ещё раз",
        "hint_prev_unlocked": "Подсказка {n}: ✅ Уже открыта (введи 'hints' для просмотра всех)",
        "all_hints_unlocked": "\n[yellow]Все подсказки открыты![/yellow]",
        "type_hints_again": "[dim]Введи 'hints' снова для просмотра всех[/dim]",

        # === Debrief ===
        "no_debrief": "[yellow]Дебриф для этого уровня отсутствует[/yellow]",
        "debrief_title": "🎓 Дебриф миссии — Чему ты научился",

        # === Solution ===
        "no_solution": "[yellow]Файл решения для этого уровня отсутствует[/yellow]",
        "solution_title": "📄 solution.yaml",
        "solution_tip": "[dim]💡 Совет: Используй это как ориентир для исправления проблемы[/dim]",
        "solution_ref_tip": "[dim]💡 Используй как ориентир для исправления конфигурации[/dim]",
        "solution_ask": "[yellow]📄 Хочешь посмотреть файл solution.yaml?[/yellow]",
        "showing_solution": "\n[yellow]📄 Показываю файл решения...[/yellow]\n",

        # === Resource status ===
        "no_resources": "Ресурсы не найдены",
        "timeout": "Таймаут",

        # === Terminal instructions ===
        "terminal_title": "⚠️  ВАЖНО",
        "terminal_content": (
            "[bold yellow]📟 ОТКРОЙ НОВОЕ ОКНО ТЕРМИНАЛА[/bold yellow]\n\n"
            "[cyan]Пока игра запущена:[/cyan]\n"
            "1️⃣  Открой НОВОЕ окно/вкладку терминала\n"
            "2️⃣  Используй kubectl для исправления проблемы:\n"
            "    • [dim]kubectl edit, scale, patch и т.д.[/dim]\n"
            "    • [dim]Или применить solution.yaml из папки уровня[/dim]\n"
            "3️⃣  Вернись сюда и выбери 'validate' или 'check'\n\n"
            "[dim]💡 Совет: Cmd+T (Mac) или Ctrl+Shift+T (Linux) — новая вкладка[/dim]"
        ),

        # === Monitoring ===
        "monitoring": "\n[yellow]👀 Мониторинг статуса в течение {duration} секунд...[/yellow]\n",
        "monitor_col_time": "Время",
        "monitor_col_status": "Статус",

        # === Guide ===
        "guide_title": "📚 Руководство для начинающих",
        "no_guide": "Руководство для этого уровня недоступно.",

        # === Deployment ===
        "deploying": "\n[yellow]🚀 Разворачиваю окружение миссии...[/yellow]",
        "deploy_task_namespace": "Настройка пространства имён...",
        "deploy_task_resources": "Разворачивание сломанных ресурсов...",
        "deploy_task_ready": "✅ Окружение готово!",
        "deploy_namespace_fail": "\n[red]⚠️  Не удалось создать пространство имён:[/red]",
        "deploy_context_hint": "[yellow]💡 Убедись, что kubectl context настроен правильно[/yellow]",
        "deploy_context_cmd": "[dim]Выполни: kubectl config use-context kind-k8squest[/dim]",
        "deploy_setup_script": "[yellow]Запускаю скрипт настройки уровня...[/yellow]",
        "deploy_setup_failed": "[red]Настройка не удалась:[/red]",
        "deploy_failed": "[red]Развёртывание не удалось:[/red]",
        "mission_deployed_title": "🔴 МИССИЯ РАЗВЁРНУТА С ОШИБКАМИ! 🔴",
        "mission_deployed_body": "Что-то сломано в кластере Kubernetes.",
        "mission_deployed_goal": "Твоя задача: найти и исправить проблему!",

        # === Mission deployment failure ===
        "deploy_mission_failed": "\n[red]⚠️  Развёртывание миссии не удалось![/red]",
        "deploy_fail_reasons": "[yellow]Обычно это означает:[/yellow]",
        "deploy_fail_1": "  1. kubectl context не настроен на 'kind-k8squest'",
        "deploy_fail_2": "  2. Kind кластер не запущен",
        "deploy_fail_3": "  3. Docker не запущен",
        "deploy_skip_ask": "Хочешь пропустить этот уровень?",

        # === Validation ===
        "validating": "\n[yellow]🔍 Проверяю твоё решение...[/yellow]\n",
        "validation_success": "✅ МИССИЯ ВЫПОЛНЕНА! ✅",
        "validation_fail": "❌ Пока не получилось...",

        # === Play level interactive loop ===
        "cmd_menu_title": "[bold cyan]🎮 Что ты хочешь сделать?[/bold cyan]",
        "cmd_check_desc": "👁️  Мониторинг статуса ресурсов",
        "cmd_guide_desc": "📖 Пошаговые инструкции",
        "cmd_hints_desc": "💡 Полезные команды kubectl",
        "cmd_solution_desc": "📄 Просмотреть файл solution.yaml",
        "cmd_validate_desc": "✅ Проверить своё решение",
        "cmd_skip_desc": "⏭️  Пропустить уровень",
        "cmd_quit_desc": "🚪 Выйти из игры",
        "action_prompt": "⚔️  Выбери действие",
        "attempt_label": "\n[dim]⚔️  ПОПЫТКА #{n}[/dim]",
        "xp_earned": "\n[bold yellow]🌟 +{xp} XP! Итого: {total} XP[/bold yellow]",
        "cleared_in": "[dim]⚡ Пройдено за {n} попыток(ки)[/dim]\n",
        "encouragement_1": "Не сдавайся! Ты учишься! 💪",
        "encouragement_2": "Каждая ошибка чему-то учит! 🧠",
        "encouragement_3": "Попробуй 'guide' для пошагового руководства! 📚",
        "encouragement_4": "Используй 'check' для просмотра статуса в реальном времени! 👀",
        "try_again": "Попробовать ещё раз?",
        "press_enter_continue": "\n[dim]Нажми Enter для продолжения...[/dim]",
        "next_challenge": "Готов к следующему испытанию?",
        "skip_confirm": "Пропустить уровень? (XP не будет начислено)",
        "quit_message": "\n[yellow]👋 Спасибо за игру в K8sQuest! Прогресс сохранён.[/yellow]\n",

        # === Level selection ===
        "select_level_title": "[bold cyan]Выбери уровень для игры[/bold cyan]",
        "level_select_prompt": "Введи номер уровня или 'q' для выхода",
        "choose_level": "Выбери уровень",
        "returning_to_menu": "\n[yellow]Возврат в меню...[/yellow]\n",
        "invalid_level_num": "[red]Неверный номер уровня[/red]",
        "invalid_number": "[red]Пожалуйста, введи корректный номер[/red]",
        "after_level_title": "\n[cyan]Что хочешь сделать?[/cyan]",
        "after_level_1": "  [1] Сыграть другой уровень",
        "after_level_2": "  [2] Продолжить отсюда",
        "after_level_q": "  [q] Выйти",

        # === World ===
        "world_not_found": "[red]Ошибка: Мир '{name}' не найден[/red]",
        "world_complete_title": "🎉 МИР ПРОЙДЕН! 🎉",
        "world_complete_xp": "Всего XP: {xp}",

        # === Main menu ===
        "resume_title": "Продолжи своё путешествие",
        "resume_detected": "[yellow]📍 Обнаружена точка сохранения[/yellow]",
        "resume_current_level": "Текущий уровень: [cyan]{level}[/cyan]",
        "resume_completed": "Пройдено: [green]{n}[/green] уровней",
        "resume_total_xp": "Всего XP: [yellow]{xp}[/yellow]",
        "choose_option": "[cyan]Выбери вариант:[/cyan]",
        "option_continue": "  [1] Продолжить с места остановки",
        "option_specific": "  [2] Сыграть конкретный уровень",
        "option_restart": "  [3] Начать сначала",
        "option_quit": "  [q] Выйти",
        "your_choice": "Твой выбор",
        "see_you_later": "\n[yellow]До встречи, Падаван![/yellow]\n",
        "ready_to_start": "Готов начать обучение?",
        "game_interrupted": "\n\n[yellow]👋 Игра прервана. Прогресс сохранён![/yellow]\n",
        "welcome_name": "\n[green]✨ Добро пожаловать, {name}![/green]\n",

        # === player_name.py ===
        "name_continue_as": "Продолжить как [cyan]{name}[/cyan]?",
        "name_choose_identity": "\n[yellow]📝 Выбери своё имя:[/yellow]\n",
        "name_option_1": "  1. Ввести своё имя",
        "name_option_2": "  2. Сгенерировать случайное крутое имя",
        "name_option_3": "  3. Остаться 'Падаван' (по умолчанию)",
        "name_prompt": "Твой выбор",
        "name_enter": "Введи своё имя",
        "name_default": "K8s Explorer",
        "name_generated": "\n[green]✨ Сгенерированное имя: [bold]{name}[/bold][/green]",
        "name_use": "Использовать это имя?",
        "name_padawan": "Падаван",

        # === retro_ui.py ===
        "retro_welcome_game": "🎮 ИГРА-ПРИКЛЮЧЕНИЕ KUBERNETES 🎮",
        "retro_loading": "🕹️  ЗАГРУЗКА ИГРЫ...",
        "retro_press_start": "✨ НАЖМИ СТАРТ ДЛЯ НАЧАЛА ✨",
        "retro_go": "🚀 ВПЕРЁД! ВПЕРЁД! ВПЕРЁД!",
        "retro_mission_briefing": "🎯 БРИФИНГ МИССИИ",
        "retro_level_label": "УРОВЕНЬ {n}",
        "retro_xp_reward": "⭐ НАГРАДА XP: {xp}",
        "retro_difficulty": "⚡ СЛОЖНОСТЬ: {diff}",
        "retro_press_any_key": "⌨️  Нажми любую клавишу для начала...",
        "retro_mission_complete": "🎊 МИССИЯ ВЫПОЛНЕНА! 🎊",
        "retro_xp_plus": "⭐ +{xp} XP ⭐",
        "retro_total_xp": "💎 ВСЕГО XP: {xp} 💎",
        "retro_kubernetes_master": "🏆🏆🏆 МАСТЕР KUBERNETES! 🏆🏆🏆",
        "retro_conquered_all": "ТЫ ПРОШЁЛ ВСЕ 50 УРОВНЕЙ!",
        "retro_perfect": "⎈⎈⎈ ПРЕВОСХОДНО! ⎈⎈⎈",
        "retro_lives": "ЖИЗНИ:",
        "retro_game_commands": "🎮 КОМАНДЫ ИГРЫ 🎮",
        "retro_actions_title": "⚔️ ДЕЙСТВИЯ",
        "retro_cmd_check": "[yellow]check[/yellow]     - 👁️  Мониторинг ресурсов",
        "retro_cmd_guide": "[yellow]guide[/yellow]     - 📖 Пошаговое решение",
        "retro_cmd_hints": "[yellow]hints[/yellow]     - 💡 Прогрессивные подсказки",
        "retro_cmd_solution": "[yellow]solution[/yellow]  - 📄 Просмотр solution.yaml",
        "retro_cmd_validate": "[yellow]validate[/yellow]  - ✅ Проверить исправление",
        "retro_cmd_skip": "[yellow]skip[/yellow]      - ⏭️  Пропустить уровень",
        "retro_cmd_quit": "[yellow]quit[/yellow]      - 🚪 Сохранить и выйти",
        "retro_powerup_hint": "ПОДСКАЗКА ОТКРЫТА!",
        "retro_powerup_guide": "РУКОВОДСТВО АКТИВИРОВАНО!",
        "retro_powerup_solution": "РЕШЕНИЕ ОТКРЫТО!",
        "retro_powerup_skip": "ПРОПУСК УРОВНЯ!",
        "retro_powerup_complete": "УРОВЕНЬ ПРОЙДЕН!",
        "retro_powerup_default": "POWER UP!",
        "retro_error_title_text": "❌ ОШИБКА! ❌",
        "retro_error_system_alert": "⚠️  СИСТЕМНОЕ ПРЕДУПРЕЖДЕНИЕ",
        "retro_error_continue": "Нажми любую клавишу для продолжения...",
        "retro_header_level": "Уровень:",
        "retro_header_reward": "Награда:",
        "retro_milestone_world": "🌍 МИР ПРОЙДЕН!",
        "retro_milestone_halfway": "🔥 ПОЛОВИНА ПУТИ!",
        "retro_milestone_final": "👾 ФИНАЛЬНЫЙ БОСС РАЗБЛОКИРОВАН!",
        "retro_milestone_master": "🏆 МАСТЕР KUBERNETES!",
        "retro_konami_activated": "🎮 КОД КОНАМИ АКТИВИРОВАН! 🎮",
        "retro_konami_xp": "⭐ +1000 БОНУСНЫХ XP! ⭐",
        "retro_konami_hints": "💫 ВСЕ ПОДСКАЗКИ ОТКРЫТЫ! 💫",
    },
}
