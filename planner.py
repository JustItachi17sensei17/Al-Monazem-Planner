#!/usr/bin/env python3
"""
AL-MUNTAZAM - Islamic & Academic Terminal Planner
A comprehensive terminal-based planner with Islamic touch and academic tracking.

Features:
- Daily and Weekly planning with Islamic trackers
- Prayer tracking, Quran reading, Azkar
- Academic backlog tracking by subject
- Google Calendar integration (optional)
- Data persistence in JSON format
- Beautiful TUI using Rich library
- Interactive navigation with arrow keys

Author: AI Assistant
Version: 1.0.0
"""

import json
import os
import sys
import random
import datetime
import copy
import calendar
import hashlib
from pathlib import Path
from typing import Dict, List, Any, Optional

# Third-party imports
try:
    from rich.console import Console
    from rich.panel import Panel
    from rich.table import Table
    from rich.text import Text
    from rich import box
except ImportError as e:
    print(f"Error: Missing required library. Please install: {e}")
    print("Run: pip install rich pyfiglet inquirer readchar")
    sys.exit(1)

try:
    import pyfiglet
except ImportError:
    pyfiglet = None
    print("Warning: pyfiglet not installed. ASCII art will be limited.")

try:
    import readchar
except ImportError:
    readchar = None
    print("Warning: readchar not installed. Navigation will be limited.")

# ============================================================================
# CONFIGURATION & CONSTANTS
# ============================================================================

DATA_FILE = str(Path(__file__).resolve().with_name("planner_data.json"))
DAYS_OF_WEEK = ["Saturday", "Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]
ISLAMIC_MONTHS = [
    "Muharram", "Safar", "Rabi' al-Awwal", "Rabi' al-Thani",
    "Jumada al-Awwal", "Jumada al-Thani", "Rajab", "Sha'ban",
    "Ramadan", "Shawwal", "Dhul-Qa'dah", "Dhul-Hijjah"
]

PRAYERS = ["Fajr", "Dhuhr", "Asr", "Maghrib", "Isha"]
SUBJECTS = ["Physics", "Chemistry", "Biology", "Geology", "Others"]
PYTHON_WEEKDAY_TO_PLANNER_DAY = [
    "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"
]

QUOTES = [
    "📖 'And We have certainly created for you a way of life.' (Quran 20:77)",
    "✨ 'Indeed, Allah loves those who are constantly repentant.' (Quran 2:222)",
    "🌙 'So remember Me; I will remember you.' (Quran 2:152)",
    "💪 'And do not lose hope in the mercy of Allah.' (Quran 12:87)",
    "🎯 'The best of deeds are those done consistently, even if small.'",
    "📚 'Seek knowledge from the cradle to the grave.'",
    "🌟 'Allah does not burden a soul beyond what it can bear.' (Quran 2:286)",
    "🕊️ 'Verily, in the remembrance of Allah do hearts find peace.' (Quran 13:28)",
    "🌱 'Whoever plants a tree, Allah will reward him for every fruit it bears.'",
    "⏰ 'Take advantage of five before five: your youth before old age...'",
    "💫 'Your Lord has promised you, so believe in His promise.'",
    "🔥 'Indeed, prayer prohibits immorality and wrongdoing.' (Quran 29:45)",
    "🌈 'After hardship comes ease.' (Quran 94:5)",
    "📿 'Glory be to Him who created all pairs.' (Quran 36:36)",
    "🎓 'Are those who know equal to those who do not know?' (Quran 39:9)",
]

AZKAR_MORNING = [
    "Ayat al-Kursi",
    "Surah Al-Falaq",
    "Surah An-Nas",
    "Surah Al-Ikhlas (3x)",
    "Morning Duaas",
]

AZKAR_EVENING = [
    "Ayat al-Kursi",
    "Surah Al-Falaq",
    "Surah An-Nas",
    "Surah Al-Ikhlas (3x)",
    "Evening Duaas",
]

INSPIRATIONAL_QUOTES = [
    "🩺 Future Doctor - Your ambition is noble. Keep striving!",
    "📚 Every page you read brings you closer to your dreams.",
    "🌟 Success is a journey, not a destination.",
    "💪 Your effort today is your success tomorrow.",
    "🎯 Focus on progress, not perfection.",
    "🔬 Science + Faith = Ultimate Truth",
    "📖 Knowledge is light. Spread it wherever you go.",
    "🌱 Small consistent steps lead to great achievements.",
]

# ============================================================================
# DATA MANAGEMENT CLASS
# ============================================================================


class DataManager:
    """Handles all data persistence operations for the planner."""

    def __init__(self, data_file: str = DATA_FILE):
        self.data_file = Path(data_file)
        self.data: Dict[str, Any] = self._load_data()

    def _load_data(self) -> Dict[str, Any]:
        """Load data from JSON file or create default structure."""
        if self.data_file.exists():
            try:
                with open(self.data_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    data = self._normalize_data(data)
                    self.data = data
                    self._save_data(data)
                    return data
            except (json.JSONDecodeError, IOError) as e:
                print(f"Warning: Could not load data file: {e}. Creating new.")
        
        # Default data structure
        now = datetime.datetime.now()
        default_data = {
            "user": {
                "name": "Muslim Student",
                "ambition": "Future Doctor 🩺",
                "created_at": now.isoformat(),
            },
            "current_week": {
                "week_number": 1,
                "year_week": now.isocalendar()[1],
                "month_week": 1,
                "start_date": now.strftime("%Y-%m-%d"),
                "status": "active",  # active, completed, archived
            },
            "weekly_planner": self._create_default_week(),
            "daily_planner": {},
            "archived_weeks": [],
            "settings": {
                "theme": "default",
                "notifications": True,
                "google_calendar_sync": False,
            },
            "statistics": {
                "total_prayers_completed": 0,
                "total_quran_sessions": 0,
                "total_days_planned": 0,
                "streak_days": 0,
            }
        }
        self._save_data(default_data)
        return default_data

    def _normalize_data(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Fill missing fields and migrate older/incomplete data files."""
        now = datetime.datetime.now()
        defaults = self._create_default_structure(now)

        def merge(base: Dict[str, Any], saved: Dict[str, Any]) -> Dict[str, Any]:
            result = copy.deepcopy(base)
            if not isinstance(saved, dict):
                return result
            for key, value in saved.items():
                if isinstance(result.get(key), dict) and isinstance(value, dict):
                    result[key] = merge(result[key], value)
                else:
                    result[key] = copy.deepcopy(value)
            return result

        return merge(defaults, data)

    def _create_default_structure(self, now: datetime.datetime) -> Dict[str, Any]:
        return {
            "user": {
                "name": "Muslim Student",
                "ambition": "Future Doctor 🩺",
                "created_at": now.isoformat(),
            },
            "current_week": {
                "week_number": 1,
                "year_week": now.isocalendar()[1],
                "month_week": 1,
                "start_date": now.strftime("%Y-%m-%d"),
                "status": "active",
            },
            "weekly_planner": self._create_default_week(),
            "daily_planner": {},
            "archived_weeks": [],
            "settings": {
                "theme": "default",
                "notifications": True,
                "google_calendar_sync": False,
            },
            "statistics": {
                "total_prayers_completed": 0,
                "total_quran_sessions": 0,
                "total_days_planned": 0,
                "streak_days": 0,
            },
        }

    def _create_default_week(self) -> Dict[str, Any]:
        """Create default weekly planner structure."""
        week = {
            "goals": "",
            "challenge": "",
            "notes": "",
            "days": {},
            "reflection": {
                "habit_keep": "",
                "habit_stop": "",
                "happy_things": [],
                "duaa": "",
                "sin_repent": "",
                "good_discovery": "",
                "quote": random.choice(QUOTES),
            },
            "backlog": {subject: [] for subject in SUBJECTS},
            "completed": False,
            "completion_date": None,
        }
        
        for day in DAYS_OF_WEEK:
            week["days"][day] = {
                "prayers": {prayer: False for prayer in PRAYERS},
                "quran_reading": {"done": False, "surah": "", "verses": ""},
                "completed": False,
            }
        
        return week

    def _save_data(self, data: Optional[Dict[str, Any]] = None) -> bool:
        """Save data to JSON file."""
        if data:
            self.data = data
        
        try:
            self.data_file.parent.mkdir(parents=True, exist_ok=True)
            with open(self.data_file, 'w', encoding='utf-8') as f:
                json.dump(self.data, f, indent=2, ensure_ascii=False)
                f.flush()
                os.fsync(f.fileno())
            return True
        except (IOError, OSError) as e:
            print(f"Error saving data: {e}")
            return False

    def save(self) -> bool:
        """Public method to save current data."""
        return self._save_data()

    def get_weekly_planner(self) -> Dict[str, Any]:
        """Get current weekly planner data."""
        return self.data.get("weekly_planner", self._create_default_week())

    def update_weekly_planner(self, week_data: Dict[str, Any]) -> None:
        """Update weekly planner data."""
        self.data["weekly_planner"] = week_data
        self.save()

    def get_daily_planner(self, date_str: str) -> Dict[str, Any]:
        """Get daily planner for specific date."""
        weekly_day = self.get_weekly_day_for_date(date_str)
        weekly_prayers = {}
        if weekly_day:
            weekly_prayers = self.get_weekly_planner().get("days", {}).get(
                weekly_day, {}
            ).get("prayers", {})
        default_day = {
            "date": date_str,
            "tasks": {"high": [], "medium": [], "low": []},
            "azkar": {"morning": {a: False for a in AZKAR_MORNING}, 
                     "evening": {a: False for a in AZKAR_EVENING}},
            "prayers": {
                prayer: weekly_prayers.get(prayer, False)
                for prayer in PRAYERS
            },
            "parental_check": False,
            "gratitude": "",
            "rating": None,  # "nageeb" or "hamada"
            "situation": "",
            "venting": "",
            "completed": False,
        }
        day_data = copy.deepcopy(self.data["daily_planner"].get(date_str, default_day))
        day_data.setdefault("date", date_str)
        day_data.setdefault("tasks", {"high": [], "medium": [], "low": []})
        for priority in ("high", "medium", "low"):
            day_data["tasks"].setdefault(priority, [])
            # Migrate string tasks to the structured representation.
            day_data["tasks"][priority] = [
                item if isinstance(item, dict) else {
                    "task": str(item),
                    "added": datetime.datetime.now().isoformat(),
                    "completed": False,
                }
                for item in day_data["tasks"][priority]
            ]
        day_data.setdefault("azkar", {
            "morning": {a: False for a in AZKAR_MORNING},
            "evening": {a: False for a in AZKAR_EVENING},
        })
        for time, names in (("morning", AZKAR_MORNING), ("evening", AZKAR_EVENING)):
            day_data["azkar"].setdefault(time, {})
            for name in names:
                day_data["azkar"][time].setdefault(name, False)
        day_data.setdefault("prayers", {})
        for prayer in PRAYERS:
            day_data["prayers"].setdefault(
                prayer, weekly_prayers.get(prayer, False)
            )
        day_data.setdefault("parental_check", False)
        day_data.setdefault("gratitude", "")
        day_data.setdefault("rating", None)
        day_data.setdefault("situation", "")
        day_data.setdefault("venting", "")
        day_data.setdefault("completed", False)
        return day_data

    def get_weekly_day_for_date(self, date_str: str) -> Optional[str]:
        """Return the weekday when a date belongs to the active planner week."""
        try:
            date = datetime.date.fromisoformat(date_str)
            week_start = datetime.date.fromisoformat(
                self.data["current_week"]["start_date"]
            )
        except (KeyError, TypeError, ValueError):
            return None
        if 0 <= (date - week_start).days < 7:
            return date.strftime("%A")
        return None

    def update_daily_planner(self, date_str: str, day_data: Dict[str, Any]) -> None:
        """Update daily planner data."""
        self.data["daily_planner"][date_str] = day_data
        self.save()

    def archive_week(self) -> None:
        """Archive current week and create new one."""
        # Add current week to archived
        archived = copy.deepcopy(self.data["weekly_planner"])
        archived["archive_date"] = datetime.datetime.now().isoformat()
        archived["week_number"] = self.data["current_week"]["week_number"]
        self.data["archived_weeks"].append(archived)
        
        # Increment week counters
        self.data["current_week"]["week_number"] += 1
        self.data["current_week"]["year_week"] = datetime.datetime.now().isocalendar()[1]
        self.data["current_week"]["start_date"] = datetime.datetime.now().strftime("%Y-%m-%d")
        self.data["current_week"]["status"] = "active"
        
        # Create new weekly planner
        self.data["weekly_planner"] = self._create_default_week()
        self.save()

    def get_statistics(self) -> Dict[str, Any]:
        """Get user statistics."""
        return self.data.get("statistics", {})

    def update_statistics(self, key: str, value: Any) -> None:
        """Update a specific statistic."""
        if "statistics" not in self.data:
            self.data["statistics"] = {}
        self.data["statistics"][key] = value
        self.save()


# ============================================================================
# UI RENDERER CLASS
# ============================================================================


class UIRenderer:
    """Handles all UI rendering operations using Rich library."""

    def __init__(self, console: Console):
        self.console = console

    def clear_screen(self) -> None:
        """Clear the terminal screen."""
        self.console.clear()

    def display_header(self, title: str = "AL-MUNTAZAM", subtitle: str = "") -> None:
        """Display beautiful header with ASCII art."""
        if pyfiglet:
            try:
                ascii_art = pyfiglet.figlet_format(title, font="slant")
                self.console.print(Panel(
                    Text(ascii_art, style="bold green"),
                    title="[bold blue]Islamic & Academic Planner[/bold blue]",
                    border_style="green",
                    box=box.DOUBLE,
                ))
            except Exception:
                self.console.print(Panel(
                    Text(f"  {title}  ", style="bold green"),
                    title="[bold blue]Islamic & Academic Planner[/bold blue]",
                    border_style="green",
                ))
        else:
            self.console.print(Panel(
                Text(f"  {title}  ", style="bold green"),
                title="[bold blue]Islamic & Academic Planner[/bold blue]",
                border_style="green",
            ))

        if subtitle:
            self.console.print(f"[italic yellow]{subtitle}[/italic yellow]")
        
        self.console.print()

    def display_menu(self, options: List[str], selected: int = 0) -> None:
        """Display interactive menu with selection highlight."""
        for i, option in enumerate(options):
            if i == selected:
                self.console.print(f"  [bold green]▶ {option}[/bold green]")
            else:
                self.console.print(f"   [dim]  {option}[/dim]")

    def create_progress_bar(self, current: int, total: int, label: str = "Progress") -> str:
        """Create a text-based progress bar."""
        if total == 0:
            percentage = 0
        else:
            percentage = (current / total) * 100
        
        filled = int(percentage / 5)
        bar = "█" * filled + "░" * (20 - filled)
        return f"{label}: [{bar}] {percentage:.1f}%"

    def display_panel(self, content: str, title: str = "", border_style: str = "white") -> None:
        """Display content in a panel."""
        self.console.print(Panel(
            content,
            title=title,
            border_style=border_style,
            box=box.ROUNDED,
        ))

    def display_table(self, headers: List[str], rows: List[List[str]], title: str = "") -> None:
        """Display a table with given headers and rows."""
        table = Table(title=title, box=box.ROUNDED, border_style="blue")
        
        for header in headers:
            table.add_column(header, style="cyan")
        
        for row in rows:
            table.add_row(*row)
        
        self.console.print(table)

    def display_prayer_tracker(self, prayers: Dict[str, bool], day: str) -> None:
        """Display prayer tracking for a day."""
        content = ""
        for prayer, completed in prayers.items():
            status = "[green]✓[/green]" if completed else "[red]○[/red]"
            content += f"  {status} {prayer}\n"
        
        self.console.print(Panel(content, title=f"🕌 Prayers - {day}", border_style="green"))

    def display_quote(self) -> str:
        """Get a random inspirational quote."""
        return random.choice(QUOTES)

    def display_inspiration(self, ambition: str) -> None:
        """Display user ambition and inspiration."""
        quote = random.choice(INSPIRATIONAL_QUOTES)
        content = Text(ambition, style="bold magenta")
        content.append("\n\n")
        content.append(quote, style="italic")
        self.console.print(Panel(
            content,
            title="💫 Your Journey",
            border_style="magenta",
            box=box.ROUNDED,
        ))


# ============================================================================
# NAVIGATION HELPER
# ============================================================================


class Navigator:
    """Handle keyboard navigation for menus."""

    @staticmethod
    def get_key() -> str:
        """Get a single key press."""
        if readchar:
            try:
                key = readchar.readkey()
                # Handle special keys
                if key == readchar.key.UP:
                    return "UP"
                elif key == readchar.key.DOWN:
                    return "DOWN"
                elif key == readchar.key.ENTER:
                    return "ENTER"
                elif key == readchar.key.BACKSPACE:
                    return "BACKSPACE"
                elif key == '\x1b[A':  # Alternative UP
                    return "UP"
                elif key == '\x1b[B':  # Alternative DOWN
                    return "DOWN"
                return key
            except Exception:
                pass
        
        # Fallback to input
        try:
            return input("> ").strip()
        except EOFError:
            return "q"

    @staticmethod
    def select_option(options: List[str], prompt: str = "Select an option:") -> int:
        """Interactive selection with arrow keys."""
        if not options:
            return -1

        selected = 0
        console = Console()
        
        if not readchar:
            console.print(prompt)
            for i, opt in enumerate(options, 1):
                console.print(f"  {i}. {opt}")
            try:
                choice = input("Enter number: ").strip()
                if choice.isdigit() and 1 <= int(choice) <= len(options):
                    return int(choice) - 1
                if isinstance(choice, str) and choice.lower() == "q":
                    return -1
                return 0
            except (ValueError, EOFError):
                return 0
        
        while True:
            console.clear()
            console.print(prompt)
            for i, opt in enumerate(options):
                option_text = Text(str(opt))
                if i == selected:
                    console.print(Text("  ▶ ", style="bold green") + option_text)
                else:
                    console.print(Text("    ") + option_text)
            console.print("\nUse ↑↓ to navigate, Enter to select, or Q to cancel")
            
            key = Navigator.get_key()
            if not isinstance(key, str):
                continue
            if key == "UP" and selected > 0:
                selected -= 1
            elif key == "DOWN" and selected < len(options) - 1:
                selected += 1
            elif key == "ENTER":
                return selected
            elif key.isdigit() and 1 <= int(key) <= len(options):
                return int(key) - 1
            elif key.lower() == "q":
                return -1


# ============================================================================
# WEEKLY PLANNER MODULE
# ============================================================================


class WeeklyPlanner:
    """Weekly planner functionality."""

    def __init__(self, data_manager: DataManager, renderer: UIRenderer):
        self.dm = data_manager
        self.ui = renderer

    def display_week_overview(self) -> None:
        """Display weekly planner overview."""
        week_data = self.dm.get_weekly_planner()
        current_week = self.dm.data["current_week"]
        
        self.ui.clear_screen()
        self.ui.display_header("WEEKLY PLANNER")
        
        # Week info panel
        week_info = (
            f"[bold]Week #{current_week['week_number']}[/bold]\n"
            f"Year Week: {current_week['year_week']}/52\n"
            f"Started: {current_week['start_date']}\n"
            f"Status: {'[green]Active[/green]' if current_week['status'] == 'active' else '[yellow]Completed[/yellow]'}"
        )
        self.ui.console.print(Panel(week_info, title="📅 Current Week", border_style="cyan"))
        self.ui.console.print()

        # Progress calculation
        total_prayers = 7 * 5  # 7 days × 5 prayers
        completed_prayers = sum(
            1 for day in week_data["days"].values() 
            for p in day["prayers"].values() if p
        )
        
        total_quran = 7
        completed_quran = sum(1 for day in week_data["days"].values() if day["quran_reading"]["done"])
        
        self.ui.console.print(f"[bold]Weekly Progress:[/bold]")
        self.ui.console.print(self.ui.create_progress_bar(completed_prayers, total_prayers, "Prayers"))
        self.ui.console.print(self.ui.create_progress_bar(completed_quran, total_quran, "Quran Reading"))
        self.ui.console.print()

        # Days checklist
        days_table = Table(title="📋 Days Checklist", box=box.ROUNDED)
        days_table.add_column("Day", style="cyan")
        days_table.add_column("Prayers", justify="center")
        days_table.add_column("Quran", justify="center")
        days_table.add_column("Status", justify="center")
        
        for day in DAYS_OF_WEEK:
            day_data = week_data["days"].get(day, {})
            prayers_done = sum(1 for p in day_data.get("prayers", {}).values() if p)
            quran_done = "✓" if day_data.get("quran_reading", {}).get("done") else "○"
            day_complete = "✓" if day_data.get("completed") else "○"
            
            days_table.add_row(
                day,
                f"{prayers_done}/5",
                quran_done,
                day_complete,
            )
        
        self.ui.console.print(days_table)
        self.ui.console.print()

        # Goals section
        if week_data.get("goals"):
            self.ui.console.print(Panel(Text(str(week_data["goals"])), title="🎯 Weekly Goals", border_style="yellow"))
        if week_data.get("challenge"):
            self.ui.console.print(Panel(Text(str(week_data["challenge"])), title="⚡ Weekly Challenge", border_style="red"))
        if week_data.get("notes"):
            self.ui.console.print(Panel(Text(str(week_data["notes"])), title="📝 Notes", border_style="blue"))

    def mark_prayer(self, day: str, prayer: str) -> None:
        """Toggle prayer completion status."""
        week_data = self.dm.get_weekly_planner()
        if day in week_data["days"]:
            current = week_data["days"][day]["prayers"].get(prayer, False)
            completed = not current
            week_data["days"][day]["prayers"][prayer] = completed
            self.dm.update_weekly_planner(week_data)

            try:
                week_start = datetime.date.fromisoformat(
                    self.dm.data["current_week"]["start_date"]
                )
                week_day_index = DAYS_OF_WEEK.index(day)
                start_day_index = DAYS_OF_WEEK.index(week_start.strftime("%A"))
                day_offset = (week_day_index - start_day_index) % len(DAYS_OF_WEEK)
                date_str = (week_start + datetime.timedelta(days=day_offset)).isoformat()
            except (ValueError, KeyError, TypeError):
                date_str = None
            if date_str and date_str in self.dm.data.get("daily_planner", {}):
                daily_data = self.dm.get_daily_planner(date_str)
                daily_data["prayers"][prayer] = completed
                self.dm.update_daily_planner(date_str, daily_data)
            
            # Update statistics
            stats = self.dm.get_statistics()
            if not current:
                stats["total_prayers_completed"] = stats.get("total_prayers_completed", 0) + 1
            else:
                stats["total_prayers_completed"] = max(0, stats.get("total_prayers_completed", 0) - 1)
            self.dm.update_statistics("total_prayers_completed", stats["total_prayers_completed"])

    def mark_quran(self, day: str, done: bool, surah: str = "", verses: str = "") -> None:
        """Update Quran reading status for a day."""
        week_data = self.dm.get_weekly_planner()
        if day in week_data["days"]:
            was_done = week_data["days"][day]["quran_reading"].get("done", False)
            week_data["days"][day]["quran_reading"] = {
                "done": done,
                "surah": surah,
                "verses": verses,
            }
            self.dm.update_weekly_planner(week_data)

            stats = self.dm.get_statistics()
            sessions = stats.get("total_quran_sessions", 0)
            if done and not was_done:
                sessions += 1
            elif not done and was_done:
                sessions = max(0, sessions - 1)
            self.dm.update_statistics("total_quran_sessions", sessions)

    def complete_week(self) -> bool:
        """Mark week as complete and trigger archiving."""
        week_data = self.dm.get_weekly_planner()
        week_data["completed"] = True
        week_data["completion_date"] = datetime.datetime.now().isoformat()
        self.dm.update_weekly_planner(week_data)
        return True

    def add_backlog_item(self, subject: str, item: str) -> None:
        """Add item to high school backlog."""
        item = item.strip()
        if not item:
            return
        week_data = self.dm.get_weekly_planner()
        if subject in week_data["backlog"]:
            week_data["backlog"][subject].append({
                "item": item,
                "added_date": datetime.datetime.now().isoformat(),
                "completed": False,
            })
            self.dm.update_weekly_planner(week_data)

    def toggle_backlog_item(self, subject: str, index: int) -> bool:
        """Toggle one backlog item's completion state."""
        week_data = self.dm.get_weekly_planner()
        items = week_data["backlog"].get(subject, [])
        if index < 1 or index > len(items):
            return False
        items[index - 1]["completed"] = not items[index - 1].get("completed", False)
        self.dm.update_weekly_planner(week_data)
        return True

    def remove_backlog_item(self, subject: str, index: int) -> bool:
        """Remove one backlog item."""
        week_data = self.dm.get_weekly_planner()
        items = week_data["backlog"].get(subject, [])
        if index < 1 or index > len(items):
            return False
        del items[index - 1]
        self.dm.update_weekly_planner(week_data)
        return True

    def update_reflection(self, reflection_data: Dict[str, Any]) -> None:
        """Update weekly reflection data."""
        week_data = self.dm.get_weekly_planner()
        week_data["reflection"].update(reflection_data)
        self.dm.update_weekly_planner(week_data)


# ============================================================================
# DAILY PLANNER MODULE
# ============================================================================


class DailyPlanner:
    """Daily planner functionality."""

    def __init__(self, data_manager: DataManager, renderer: UIRenderer):
        self.dm = data_manager
        self.ui = renderer

    def display_daily_view(self, date_str: Optional[str] = None) -> None:
        """Display daily planner view."""
        if not date_str:
            date_str = datetime.datetime.now().strftime("%Y-%m-%d")
        
        day_data = self.dm.get_daily_planner(date_str)
        date_obj = datetime.datetime.strptime(date_str, "%Y-%m-%d")
        day_name = date_obj.strftime("%A")
        
        self.ui.clear_screen()
        self.ui.display_header("DAILY PLANNER")
        
        # Date header
        self.ui.console.print(Panel(
            f"[bold]{day_name}[/bold], {date_str}",
            title="📅 Today",
            border_style="blue",
        ))
        self.ui.console.print()

        # Task prioritization matrix
        tasks = day_data.get("tasks", {"high": [], "medium": [], "low": []})
        
        tasks_content = Text()
        for priority in ["high", "medium", "low"]:
            emoji = {"high": "🔴", "medium": "🟡", "low": "🟢"}[priority]
            tasks_content.append(f"\n{emoji} {priority.upper()} Priority:\n", style="bold")
            for index, task in enumerate(tasks.get(priority, []), 1):
                task_name = task.get("task", str(task)) if isinstance(task, dict) else str(task)
                completed = isinstance(task, dict) and task.get("completed")
                tasks_content.append("  ✓ " if completed else "  [ ] ")
                tasks_content.append(f"{index}. {task_name}\n")
            if not tasks.get(priority):
                tasks_content.append("  (No tasks)\n", style="dim")
        
        self.ui.console.print(Panel(tasks_content, title="📋 Task Matrix", border_style="yellow"))
        self.ui.console.print()

        prayer_table = Table(title="🕌 Daily Prayers", box=box.ROUNDED)
        prayer_table.add_column("#", justify="right", style="dim")
        prayer_table.add_column("Prayer", style="cyan")
        prayer_table.add_column("Status", justify="center")
        for index, prayer in enumerate(PRAYERS, 1):
            completed = day_data.get("prayers", {}).get(prayer, False)
            prayer_table.add_row(
                str(index),
                Text(prayer),
                Text("[✓]" if completed else "[ ]", style="green" if completed else "dim"),
            )
        self.ui.console.print(prayer_table)
        self.ui.console.print()

        # Islamic touch - Azkar
        azkar = day_data.get("azkar", {})
        morning_done = sum(1 for v in azkar.get("morning", {}).values() if v)
        evening_done = sum(1 for v in azkar.get("evening", {}).values() if v)
        azkar_table = Table(title="📿 Daily Azkar", box=box.ROUNDED)
        azkar_table.add_column("#", justify="right", style="dim")
        azkar_table.add_column("Morning", style="cyan")
        azkar_table.add_column("Status", justify="center")
        azkar_table.add_column("Evening", style="cyan")
        azkar_table.add_column("Status", justify="center")
        for index in range(max(len(AZKAR_MORNING), len(AZKAR_EVENING))):
            morning = AZKAR_MORNING[index]
            evening = AZKAR_EVENING[index]
            morning_complete = azkar.get("morning", {}).get(morning, False)
            evening_complete = azkar.get("evening", {}).get(evening, False)
            azkar_table.add_row(
                str(index + 1),
                Text(morning),
                Text("[✓]" if morning_complete else "[ ]", style="green" if morning_complete else "dim"),
                Text(evening),
                Text("[✓]" if evening_complete else "[ ]", style="green" if evening_complete else "dim"),
            )
        self.ui.console.print(azkar_table)
        self.ui.console.print(
            f"Morning: {morning_done}/{len(AZKAR_MORNING)}   "
            f"Evening: {evening_done}/{len(AZKAR_EVENING)}"
        )
        self.ui.console.print()

        # Parental satisfaction
        parental_status = "[green]✓ Checked[/green]" if day_data.get("parental_check") else "[red]○ Not checked[/red]"
        self.ui.console.print(f"👨‍👩‍👧 Parental Satisfaction Check: {parental_status}")
        self.ui.console.print()

        # Gratitude
        if day_data.get("gratitude"):
            self.ui.console.print(Panel(
                Text(str(day_data["gratitude"])),
                title="🙏 Gratitude - Thank Allah for...",
                border_style="green",
            ))
        if day_data.get("situation"):
            self.ui.console.print(Panel(Text(str(day_data["situation"])), title="Situation", border_style="blue"))
        if day_data.get("venting"):
            self.ui.console.print(Panel(Text(str(day_data["venting"])), title="Journal", border_style="magenta"))
        
        # Daily rating
        rating = day_data.get("rating")
        if rating == "nageeb":
            rating_display = "[green]😊 Nageeb (Good day)[/green]"
        elif rating == "hamada":
            rating_display = "[red]😔 Hamada (Bad day)[/red]"
        else:
            rating_display = "[dim]Not rated yet[/dim]"
        self.ui.console.print(f"\n📊 Daily Rating: {rating_display}")

        # Quote of the day
        self.ui.console.print()
        self.ui.console.print(Panel(
            self.ui.display_quote(),
            title="💫 Quote of the Day",
            border_style="magenta",
        ))

    def add_task(self, date_str: str, task: str, priority: str) -> None:
        """Add task to daily planner."""
        task = task.strip()
        if not task:
            return
        day_data = self.dm.get_daily_planner(date_str)
        if priority in day_data["tasks"]:
            day_data["tasks"][priority].append({
                "task": task,
                "added": datetime.datetime.now().isoformat(),
                "completed": False,
            })
            self.dm.update_daily_planner(date_str, day_data)

    def toggle_task(self, date_str: str, priority: str, index: int) -> bool:
        """Toggle one task between complete and incomplete."""
        day_data = self.dm.get_daily_planner(date_str)
        tasks = day_data["tasks"].get(priority, [])
        if index < 1 or index > len(tasks):
            return False
        task = tasks[index - 1]
        if not isinstance(task, dict):
            task = {"task": str(task), "added": datetime.datetime.now().isoformat(), "completed": False}
            tasks[index - 1] = task
        task["completed"] = not task.get("completed", False)
        self.dm.update_daily_planner(date_str, day_data)
        return True

    def remove_task(self, date_str: str, priority: str, index: int) -> bool:
        """Remove one task."""
        day_data = self.dm.get_daily_planner(date_str)
        tasks = day_data["tasks"].get(priority, [])
        if index < 1 or index > len(tasks):
            return False
        del tasks[index - 1]
        self.dm.update_daily_planner(date_str, day_data)
        return True

    def toggle_azkar(self, date_str: str, time: str, azkar_name: str) -> None:
        """Toggle azkar completion."""
        names = AZKAR_MORNING if time == "morning" else AZKAR_EVENING if time == "evening" else []
        if azkar_name not in names:
            return
        self.toggle_azkar_items(date_str, time, [names.index(azkar_name) + 1])

    def toggle_azkar_items(
        self, date_str: str, time: str, indexes: Optional[List[int]]
    ) -> bool:
        """Toggle selected Azkar entries, or all entries when indexes is None."""
        names = AZKAR_MORNING if time == "morning" else AZKAR_EVENING if time == "evening" else []
        if not names or (
            indexes is not None
            and any(index < 1 or index > len(names) for index in indexes)
        ):
            return False
        day_data = self.dm.get_daily_planner(date_str)
        azkar = day_data["azkar"][time]
        if indexes is None:
            checked = all(azkar.get(name, False) for name in names)
            for name in names:
                azkar[name] = not checked
        else:
            for index in set(indexes):
                name = names[index - 1]
                azkar[name] = not azkar.get(name, False)
        self.dm.update_daily_planner(date_str, day_data)
        return True

    def toggle_prayers(self, date_str: str, prayers: Optional[List[str]]) -> bool:
        """Toggle selected daily prayers and mirror active-week entries."""
        if prayers is not None and any(prayer not in PRAYERS for prayer in prayers):
            return False
        day_data = self.dm.get_daily_planner(date_str)
        week_day = self.dm.get_weekly_day_for_date(date_str)
        week_data = self.dm.get_weekly_planner() if week_day else None
        weekly_prayers = (
            week_data["days"][week_day]["prayers"] if week_data and week_day else {}
        )

        selected = PRAYERS if prayers is None else list(dict.fromkeys(prayers))
        if not selected:
            return False
        toggle_all_to = None
        if prayers is None:
            toggle_all_to = not all(day_data["prayers"].get(prayer, False) for prayer in PRAYERS)

        stats = self.dm.get_statistics()
        total = stats.get("total_prayers_completed", 0)
        for prayer in selected:
            daily_current = day_data["prayers"].get(
                prayer, weekly_prayers.get(prayer, False)
            )
            completed = toggle_all_to if toggle_all_to is not None else not daily_current
            if week_data and week_day:
                weekly_current = weekly_prayers.get(prayer, False)
                if completed != weekly_current:
                    total += 1 if completed else -1
                weekly_prayers[prayer] = completed
            elif completed != daily_current:
                total += 1 if completed else -1
            day_data["prayers"][prayer] = completed

        stats["total_prayers_completed"] = max(0, total)
        if week_data and week_day:
            self.dm.update_weekly_planner(week_data)
        self.dm.update_daily_planner(date_str, day_data)
        self.dm.update_statistics("total_prayers_completed", stats["total_prayers_completed"])
        return True

    def set_parental_check(self, date_str: str, checked: bool) -> None:
        """Set parental satisfaction check."""
        day_data = self.dm.get_daily_planner(date_str)
        day_data["parental_check"] = checked
        self.dm.update_daily_planner(date_str, day_data)

    def set_gratitude(self, date_str: str, gratitude: str) -> None:
        """Set gratitude text."""
        day_data = self.dm.get_daily_planner(date_str)
        day_data["gratitude"] = gratitude
        self.dm.update_daily_planner(date_str, day_data)

    def set_rating(self, date_str: str, rating: str) -> None:
        """Set daily rating."""
        day_data = self.dm.get_daily_planner(date_str)
        day_data["rating"] = rating
        self.dm.update_daily_planner(date_str, day_data)

    def set_situation(self, date_str: str, situation: str) -> None:
        """Set situation description."""
        day_data = self.dm.get_daily_planner(date_str)
        day_data["situation"] = situation
        self.dm.update_daily_planner(date_str, day_data)

    def set_venting(self, date_str: str, venting: str) -> None:
        """Set venting text."""
        day_data = self.dm.get_daily_planner(date_str)
        day_data["venting"] = venting
        self.dm.update_daily_planner(date_str, day_data)

    def complete_day(self, date_str: str) -> bool:
        """Mark a day complete and update its planning statistics once."""
        day_data = self.dm.get_daily_planner(date_str)
        was_completed = day_data.get("completed", False)
        day_data["completed"] = True
        self.dm.update_daily_planner(date_str, day_data)
        if not was_completed:
            stats = self.dm.get_statistics()
            stats["total_days_planned"] = stats.get("total_days_planned", 0) + 1
            self.dm.update_statistics("total_days_planned", stats["total_days_planned"])
        return True


# ============================================================================
# ARTIST MODE - END OF WEEK RELAXATION
# ============================================================================


class ArtistMode:
    """Special relaxation mode at end of week."""

    def __init__(self, renderer: UIRenderer):
        self.ui = renderer
        self.canvas_size = (20, 60)  # rows, cols
        self.symbols = ["*", "~", "░", "✿", "•", "○", "△", "□"]
        self.colors = ["green", "cyan", "magenta", "yellow", "blue"]

    def zen_canvas(self) -> None:
        """Zen text canvas for drawing patterns."""
        self.ui.clear_screen()
        self.ui.console.print("[bold]🎨 ZEN CANVAS - Let out the artist inside you![/bold]")
        self.ui.console.print("Use WASD or Arrow keys to move. Press SPACE to place symbol. Press Q to exit.\n")
        
        # Initialize canvas
        canvas = [[" " for _ in range(self.canvas_size[1])] for _ in range(self.canvas_size[0])]
        cursor_x, cursor_y = self.canvas_size[1] // 2, self.canvas_size[0] // 2
        current_symbol = "✿"
        current_color = "green"
        
        if not readchar:
            self.ui.console.print("[red]Interactive mode requires 'readchar' library.[/red]")
            self.ui.console.print("Try: pip install readchar")
            input("Press Enter to continue...")
            return
        
        try:
            self.ui.console.file.write("\033[?25l")
            self.ui.console.file.flush()
            
            while True:
                self.ui.console.clear()
                
                for row_idx, row in enumerate(canvas):
                    line = Text()
                    for col_idx, cell in enumerate(row):
                        symbol = cell[0] if isinstance(cell, tuple) else cell
                        if row_idx == cursor_y and col_idx == cursor_x:
                            line.append(symbol if symbol != " " else "█", style="bold red on white")
                        elif isinstance(cell, tuple):
                            line.append(symbol, style=cell[1])
                        else:
                            line.append(" ")
                    self.ui.console.print(line)
                
                self.ui.console.print(f"\nSymbol: {current_symbol} | Color: {current_color}")
                self.ui.console.print("WASD/Arrows: Move | SPACE: Place | 1-5: Change color | C: Change symbol | Q: Quit")
                
                key = Navigator.get_key()
                if not isinstance(key, str):
                    continue
                
                if key.lower() == "q":
                    break
                elif key.lower() == "w" or key == "UP":
                    cursor_y = max(0, cursor_y - 1)
                elif key.lower() == "s" or key == "DOWN":
                    cursor_y = min(self.canvas_size[0] - 1, cursor_y + 1)
                elif key.lower() == "a" or key == "LEFT":
                    cursor_x = max(0, cursor_x - 1)
                elif key.lower() == "d" or key == "RIGHT":
                    cursor_x = min(self.canvas_size[1] - 1, cursor_x + 1)
                elif key == " ":
                    canvas[cursor_y][cursor_x] = (current_symbol, current_color)
                elif key in "12345":
                    idx = int(key) - 1
                    current_color = self.colors[idx % len(self.colors)]
                elif key.lower() == "c":
                    idx = self.symbols.index(current_symbol) if current_symbol in self.symbols else 0
                    current_symbol = self.symbols[(idx + 1) % len(self.symbols)]
                    
        except KeyboardInterrupt:
            pass
        finally:
            self.ui.console.file.write("\033[?25h")
            self.ui.console.file.flush()
            self.ui.console.print("\n🎨 Art saved in your heart! Press Enter to continue...")
            try:
                input()
            except EOFError:
                pass

    def blind_venting(self) -> None:
        """Blind venting - text disappears after typing."""
        self.ui.clear_screen()
        self.ui.console.print("[bold]🌑 BLIND VENTING - Release negative energy[/bold]")
        self.ui.console.print("Type freely. Text will fade and NOT be saved.\n")
        self.ui.console.print("[dim]This is a safe space. Let it all out.[/dim]\n")
        
        if not readchar:
            self.ui.console.print("[red]Interactive mode requires 'readchar' library.[/red]")
            input("Press Enter to continue...")
            return
        
        try:
            self.ui.console.file.write("\033[?25l")
            self.ui.console.file.flush()
            buffer = ""
            
            while True:
                self.ui.console.clear()
                self.ui.console.print("[bold]🌑 BLIND VENTING[/bold]\n")
                self.ui.console.print("Type your thoughts. They will disappear...\n")
                self.ui.console.print("-" * 50)
                
                # Show only last few chars fading
                if buffer:
                    display = buffer[-40:] if len(buffer) > 40 else buffer
                    if len(display) > 20:
                        self.ui.console.print(Text(display[:-20]) + Text(display[-20:], style="dim"))
                    else:
                        self.ui.console.print(display)
                
                self.ui.console.print("-" * 50)
                self.ui.console.print("\nPress ESC to finish\n")
                
                key = Navigator.get_key()
                if not isinstance(key, str):
                    continue
                if key == "\x1b" or key.lower() == "done":
                    break
                elif key == "\b" or key == "\x7f":  # Backspace
                    buffer = buffer[:-1]
                elif len(key) == 1 and key.isprintable():
                    buffer += key
                    
        except KeyboardInterrupt:
            pass
        finally:
            self.ui.console.file.write("\033[?25h")
            self.ui.console.file.flush()
            self.ui.console.print("\n🌟 Negative energy released. Press Enter to continue...")
            try:
                input()
            except EOFError:
                pass


# ============================================================================
# GOOGLE CALENDAR INTEGRATION
# ============================================================================


class GoogleCalendarSync:
    """Google Calendar integration module."""

    def __init__(self, data_manager: DataManager, renderer: UIRenderer):
        self.dm = data_manager
        self.ui = renderer
        self.service = None
        self.enabled = False
        self.last_sync_count = 0
        self.last_sync_existing_count = 0

    def setup_credentials(self) -> bool:
        """Setup Google API credentials."""
        try:
            from google.oauth2.credentials import Credentials
            from google_auth_oauthlib.flow import InstalledAppFlow
            from google.auth.transport.requests import Request
            from googleapiclient.discovery import build
            
            SCOPES = ['https://www.googleapis.com/auth/calendar']
            app_dir = Path(__file__).resolve().parent
            CREDENTIALS_FILE = str(app_dir / 'google_credentials.json')
            TOKEN_FILE = str(app_dir / 'token.json')
            
            creds = None
            
            if os.path.exists(TOKEN_FILE):
                creds = Credentials.from_authorized_user_file(TOKEN_FILE, SCOPES)
            
            if not creds or not creds.valid:
                if creds and creds.expired and creds.refresh_token:
                    creds.refresh(Request())
                else:
                    if not os.path.exists(CREDENTIALS_FILE):
                        self.ui.console.print(Panel(
                            "[yellow]Google credentials file not found.[/yellow]\n\n"
                            "To enable Google Calendar sync:\n"
                            "1. Go to Google Cloud Console\n"
                            "2. Create OAuth 2.0 credentials\n"
                            "3. Download as 'google_credentials.json'\n"
                            "4. Place in the app directory\n\n"
                            "Continuing in offline mode...",
                            title="⚠️ Google Calendar Setup",
                            border_style="yellow",
                        ))
                        return False
                    
                    flow = InstalledAppFlow.from_client_secrets_file(CREDENTIALS_FILE, SCOPES)
                    creds = flow.run_local_server(port=0)
                
                with open(TOKEN_FILE, 'w') as token:
                    token.write(creds.to_json())
            
            self.service = build('calendar', 'v3', credentials=creds)
            self.enabled = True
            return True
            
        except ImportError:
            self.ui.console.print("[red]Google API libraries not installed.[/red]")
            self.ui.console.print("Run: pip install google-auth-oauthlib google-api-python-client")
            return False
        except Exception as e:
            self.ui.console.print(f"[red]Error setting up Google Calendar: {e}[/red]")
            return False

    def sync_events(self, events: List[Dict[str, Any]]) -> bool:
        """Sync events to Google Calendar."""
        self.last_sync_count = 0
        self.last_sync_existing_count = 0
        if not self.enabled or not self.service:
            return False

        succeeded = True
        for event in events:
            try:
                start = datetime.datetime.fromisoformat(event["start_time"])
                end = datetime.datetime.fromisoformat(event["end_time"])
                if (start.utcoffset() is None or end.utcoffset() is None
                        or end <= start):
                    raise ValueError("Event start/end must be timezone-aware and end after start")

                event_body = {
                    'summary': event.get('title') or 'Planner Event',
                    'description': event.get('description', ''),
                    'start': {'dateTime': start.isoformat()},
                    'end': {'dateTime': end.isoformat()},
                }
                if event.get("id"):
                    event_body["id"] = event["id"]
                self.service.events().insert(calendarId='primary', body=event_body).execute()
                self.last_sync_count += 1
            except Exception as e:
                if getattr(getattr(e, "resp", None), "status", None) == 409 and event.get("id"):
                    self.last_sync_existing_count += 1
                    continue
                self.ui.console.print(f"[red]Error syncing event '{event.get('title', 'Planner Event')}': {e}[/red]")
                succeeded = False
        return succeeded

    def display_status(self) -> None:
        """Display Google Calendar sync status."""
        status = "[green]Connected[/green]" if self.enabled else "[red]Disconnected[/red]"
        self.ui.console.print(Panel(
            f"Google Calendar Sync: {status}\n\n"
            "Events from your planner can be synced to Google Calendar.\n"
            "Requires OAuth 2.0 credentials setup.",
            title="📅 Google Calendar Integration",
            border_style="blue",
        ))


# ============================================================================
# MONTH/YEAR OVERVIEW MODULE
# ============================================================================


class MonthYearOverview:
    """Month and Year overview functionality."""

    def __init__(self, data_manager: DataManager, renderer: UIRenderer):
        self.dm = data_manager
        self.ui = renderer

    def display_month_view(self, year: int, month: int) -> None:
        """Display month calendar view."""
        self.ui.clear_screen()
        self.ui.display_header("MONTH OVERVIEW")
        
        month_name = ISLAMIC_MONTHS[(month - 1) % 12] if month <= 12 else f"Month {month}"
        
        # Simple calendar grid
        cal = calendar.month(year, month)
        
        self.ui.console.print(Panel(
            f"[bold]{calendar.month_name[month]} {year}[/bold]\n\n{cal}",
            title=f"📅 {month_name}",
            border_style="cyan",
        ))
        
        # Statistics for the month
        stats = self.dm.get_statistics()
        self.ui.console.print()
        self.ui.console.print(Panel(
            f"Total Prayers Completed: [green]{stats.get('total_prayers_completed', 0)}[/green]\n"
            f"Total Quran Sessions: [green]{stats.get('total_quran_sessions', 0)}[/green]\n"
            f"Days Planned: [green]{stats.get('total_days_planned', 0)}[/green]\n"
            f"Current Streak: [yellow]{stats.get('streak_days', 0)} days[/yellow]",
            title="📊 Monthly Statistics",
            border_style="yellow",
        ))

    def display_year_overview(self, year: int) -> None:
        """Display year overview with archived weeks."""
        self.ui.clear_screen()
        self.ui.display_header("YEAR OVERVIEW")
        
        archived = self.dm.data.get("archived_weeks", [])
        year_archived = [w for w in archived if w.get("archive_date", "").startswith(str(year))]
        
        self.ui.console.print(Panel(
            f"[bold]Year {year}[/bold]\n\n"
            f"Weeks Archived: [green]{len(year_archived)}[/green]\n"
            f"Current Week: [cyan]{self.dm.data['current_week']['week_number']}[/cyan]",
            title="📅 Year Summary",
            border_style="blue",
        ))
        
        if year_archived:
            self.ui.console.print("\n[bold]Archived Weeks:[/bold]")
            for week in year_archived[-5:]:  # Last 5 weeks
                date = week.get("archive_date", "Unknown")[:10]
                self.ui.console.print(f"  • Week {week.get('week_number', '?')} - Archived: {date}")


# ============================================================================
# MAIN APPLICATION CLASS
# ============================================================================


class PlannerApp:
    """Main application controller."""

    def __init__(self):
        self.console = Console()
        self.ui = UIRenderer(self.console)
        self.dm = DataManager()
        self.navigator = Navigator()
        
        self.weekly_planner = WeeklyPlanner(self.dm, self.ui)
        self.daily_planner = DailyPlanner(self.dm, self.ui)
        self.artist_mode = ArtistMode(self.ui)
        self.google_sync = GoogleCalendarSync(self.dm, self.ui)
        self.month_overview = MonthYearOverview(self.dm, self.ui)
        
        self.running = True

    def _checklist_selection(
        self, title: str, names: List[str], statuses: Dict[str, bool]
    ) -> Optional[List[int]]:
        """Read a numeric checklist selection; None means toggle all, [] cancels."""
        self.ui.console.print(f"\n[bold]{title}[/bold]")
        for index, name in enumerate(names, 1):
            checked = statuses.get(name, False)
            marker = Text("[✓]" if checked else "[ ]", style="green" if checked else "dim")
            self.ui.console.print(Text(f"{index}. ") + marker + Text(f" {name}"))
        self.ui.console.print("Enter numbers separated by commas, A to toggle all, or 0 to cancel.")
        selection = input("Selection: ").strip().lower()
        if selection == "a":
            return None
        if selection in ("", "0"):
            return []
        try:
            indexes = [int(value.strip()) for value in selection.split(",")]
        except ValueError:
            self.ui.console.print("[yellow]Enter numbers separated by commas, A, or 0.[/yellow]")
            return []
        if any(index < 1 or index > len(names) for index in indexes):
            self.ui.console.print("[yellow]One or more checklist numbers are out of range.[/yellow]")
            return []
        return list(dict.fromkeys(indexes))

    def _toggle_azkar_checklist(self, date_str: str, period: str) -> None:
        day_data = self.dm.get_daily_planner(date_str)
        names = AZKAR_MORNING if period == "morning" else AZKAR_EVENING
        indexes = self._checklist_selection(
            f"{period.title()} Azkar",
            names,
            day_data["azkar"].get(period, {}),
        )
        if indexes is None or indexes:
            self.daily_planner.toggle_azkar_items(date_str, period, indexes)

    def _toggle_prayer_checklist(self, date_str: str) -> None:
        day_data = self.dm.get_daily_planner(date_str)
        indexes = self._checklist_selection(
            "Daily Prayers", PRAYERS, day_data.get("prayers", {})
        )
        if indexes is None:
            self.daily_planner.toggle_prayers(date_str, None)
        elif indexes:
            self.daily_planner.toggle_prayers(
                date_str, [PRAYERS[index - 1] for index in indexes]
            )

    def display_main_menu(self) -> None:
        """Display main menu."""
        self.ui.clear_screen()
        self.ui.display_header("AL-MUNTAZAM", "The Organized Muslim Student")
        
        # Display user ambition
        ambition = self.dm.data.get("user", {}).get("ambition", "Future Doctor 🩺")
        self.ui.display_inspiration(ambition)
        
        self.ui.console.print("\n[bold]Main Menu:[/bold]\n")
        
        menu_options = [
            "[1] Daily Planner",
            "[2] Weekly Planner",
            "[3] Month / Year Overview",
            "[4] Sync Google Calendar",
            "[5] Exit",
        ]
        
        self.ui.display_menu(menu_options)
        self.ui.console.print("\n[dim]Use a number or shortcut letter (D/W/M/G/Q)[/dim]")

    def run_daily_planner(self) -> None:
        """Run daily planner module."""
        today = datetime.datetime.now().strftime("%Y-%m-%d")
        
        while True:
            self.daily_planner.display_daily_view(today)
            
            self.ui.console.print("\n[bold]Actions:[/bold]")
            self.ui.console.print("  [1] Add Task")
            self.ui.console.print("  [2] Toggle Morning Azkar")
            self.ui.console.print("  [3] Toggle Evening Azkar")
            self.ui.console.print("  [4] Parental Check")
            self.ui.console.print("  [5] Set Gratitude")
            self.ui.console.print("  [6] Rate Day (Nageeb/Hamada)")
            self.ui.console.print("  [7] Journal Situation")
            self.ui.console.print("  [8] Vent Thoughts")
            self.ui.console.print("  [9] Toggle/Complete Task")
            self.ui.console.print("  [10] Remove Task")
            self.ui.console.print("  [11] Complete Day")
            self.ui.console.print("  [12] Daily Prayers Checklist")
            self.ui.console.print("  [0] Back to Menu")
            
            try:
                choice = input("\nChoice: ").strip()
                
                if choice == "0":
                    break
                elif choice == "1":
                    task = input("Task: ").strip()
                    priority = input("Priority (high/medium/low): ").strip().lower()
                    if priority not in ["high", "medium", "low"]:
                        priority = "medium"
                    self.daily_planner.add_task(today, task, priority)
                elif choice == "2":
                    self._toggle_azkar_checklist(today, "morning")
                elif choice == "3":
                    self._toggle_azkar_checklist(today, "evening")
                elif choice == "4":
                    self.daily_planner.set_parental_check(today, True)
                    self.ui.console.print("[green]✓ Parental check marked[/green]")
                elif choice == "5":
                    gratitude = input("Thank Allah for...: ").strip()
                    self.daily_planner.set_gratitude(today, gratitude)
                elif choice == "6":
                    rating = input("Rate day (nageeb/hamada): ").strip().lower()
                    if rating in ["nageeb", "hamada"]:
                        self.daily_planner.set_rating(today, rating)
                elif choice == "7":
                    situation = input("Describe a situation today: ").strip()
                    self.daily_planner.set_situation(today, situation)
                elif choice == "8":
                    self.ui.console.print("[dim]Type your thoughts (type 'END' on new line to finish):[/dim]")
                    lines = []
                    while True:
                        line = input()
                        if line.strip().upper() == "END":
                            break
                        lines.append(line)
                    self.daily_planner.set_venting(today, "\n".join(lines))
                elif choice == "9":
                    priority = input("Priority (high/medium/low): ").strip().lower()
                    index = input("Task number: ").strip()
                    if priority in ["high", "medium", "low"] and index.isdigit():
                        if not self.daily_planner.toggle_task(today, priority, int(index)):
                            self.ui.console.print("[yellow]Task number not found.[/yellow]")
                elif choice == "10":
                    priority = input("Priority (high/medium/low): ").strip().lower()
                    index = input("Task number: ").strip()
                    if priority in ["high", "medium", "low"] and index.isdigit():
                        if not self.daily_planner.remove_task(today, priority, int(index)):
                            self.ui.console.print("[yellow]Task number not found.[/yellow]")
                elif choice == "11":
                    self.daily_planner.complete_day(today)
                    self.ui.console.print("[green]✓ Day marked complete[/green]")
                elif choice == "12":
                    self._toggle_prayer_checklist(today)
                    
            except (EOFError, KeyboardInterrupt):
                break

    def run_weekly_planner(self) -> None:
        """Run weekly planner module."""
        while True:
            self.weekly_planner.display_week_overview()
            
            self.ui.console.print("\n[bold]Actions:[/bold]")
            self.ui.console.print("  [1] Mark Prayer")
            self.ui.console.print("  [2] Mark Quran Reading")
            self.ui.console.print("  [3] Set Weekly Goals")
            self.ui.console.print("  [4] Set Weekly Challenge")
            self.ui.console.print("  [5] Add Notes")
            self.ui.console.print("  [6] Update Reflection")
            self.ui.console.print("  [7] Add Backlog Item")
            self.ui.console.print("  [9] Toggle Backlog Item")
            self.ui.console.print("  [10] Remove Backlog Item")
            self.ui.console.print("  [8] Complete Week & Archive")
            self.ui.console.print("  [0] Back to Menu")
            
            try:
                choice = input("\nChoice: ").strip()
                
                if choice == "0":
                    break
                elif choice == "1":
                    print(f"Days: {', '.join(DAYS_OF_WEEK)}")
                    day = input("Day: ").strip().capitalize()
                    if day not in DAYS_OF_WEEK:
                        day = PYTHON_WEEKDAY_TO_PLANNER_DAY[datetime.datetime.now().weekday()]
                    print(f"Prayers: {', '.join(PRAYERS)}")
                    prayer = input("Prayer: ").strip().capitalize()
                    if prayer in PRAYERS:
                        self.weekly_planner.mark_prayer(day, prayer)
                elif choice == "2":
                    print(f"Days: {', '.join(DAYS_OF_WEEK)}")
                    day = input("Day: ").strip().capitalize()
                    if day not in DAYS_OF_WEEK:
                        day = PYTHON_WEEKDAY_TO_PLANNER_DAY[datetime.datetime.now().weekday()]
                    done = input("Done? (y/n): ").strip().lower() == "y"
                    surah = input("Surah (optional): ").strip()
                    verses = input("Verses (optional): ").strip()
                    self.weekly_planner.mark_quran(day, done, surah, verses)
                elif choice == "3":
                    goals = input("Weekly Goals: ").strip()
                    week_data = self.dm.get_weekly_planner()
                    week_data["goals"] = goals
                    self.dm.update_weekly_planner(week_data)
                elif choice == "4":
                    challenge = input("Weekly Challenge: ").strip()
                    week_data = self.dm.get_weekly_planner()
                    week_data["challenge"] = challenge
                    self.dm.update_weekly_planner(week_data)
                elif choice == "5":
                    notes = input("Notes: ").strip()
                    week_data = self.dm.get_weekly_planner()
                    week_data["notes"] = notes
                    self.dm.update_weekly_planner(week_data)
                elif choice == "6":
                    self.ui.console.print("Reflection Form:")
                    habit_keep = input("Habit to keep: ").strip()
                    habit_stop = input("Habit to stop: ").strip()
                    happy = input("3 happy things (comma-separated): ").strip()
                    duaa = input("Week's Duaa: ").strip()
                    sin_repent = input("Sin to repent: ").strip()
                    discovery = input("Good discovery about yourself: ").strip()
                    
                    reflection = {
                        "habit_keep": habit_keep,
                        "habit_stop": habit_stop,
                        "happy_things": [h.strip() for h in happy.split(",") if h.strip()],
                        "duaa": duaa,
                        "sin_repent": sin_repent,
                        "good_discovery": discovery,
                        "quote": random.choice(QUOTES),
                    }
                    self.weekly_planner.update_reflection(reflection)
                elif choice == "7":
                    print(f"Subjects: {', '.join(SUBJECTS)}")
                    subject = input("Subject: ").strip()
                    if subject not in SUBJECTS:
                        subject = "Others"
                    item = input("Backlog item: ").strip()
                    self.weekly_planner.add_backlog_item(subject, item)
                elif choice == "9":
                    subject = input(f"Subject ({', '.join(SUBJECTS)}): ").strip()
                    if subject not in SUBJECTS:
                        subject = "Others"
                    index = input("Item number: ").strip()
                    if index.isdigit() and not self.weekly_planner.toggle_backlog_item(subject, int(index)):
                        self.ui.console.print("[yellow]Item number not found.[/yellow]")
                elif choice == "10":
                    subject = input(f"Subject ({', '.join(SUBJECTS)}): ").strip()
                    if subject not in SUBJECTS:
                        subject = "Others"
                    index = input("Item number: ").strip()
                    if index.isdigit() and not self.weekly_planner.remove_backlog_item(subject, int(index)):
                        self.ui.console.print("[yellow]Item number not found.[/yellow]")
                elif choice == "8":
                    if self.weekly_planner.complete_week():
                        self.ui.console.print("\n[bold green]✓ Week completed![/bold green]")
                        self.ui.console.print("\n🎨 Time to let out the artist inside you!\n")
                        
                        # Artist mode selection
                        self.ui.console.print("Choose relaxation mode:")
                        self.ui.console.print("  [1] Zen Canvas (Draw patterns)")
                        self.ui.console.print("  [2] Blind Venting (Release negativity)")
                        
                        art_choice = input("Choice: ").strip()
                        if art_choice == "1":
                            self.artist_mode.zen_canvas()
                        elif art_choice == "2":
                            self.artist_mode.blind_venting()
                        
                        # Archive week
                        self.dm.archive_week()
                        self.ui.console.print("\n[bold green]✓ Week archived! New week started.[/bold green]")
                        input("Press Enter to continue...")
                    
            except (EOFError, KeyboardInterrupt):
                break

    def run_month_year_overview(self) -> None:
        """Run month/year overview module."""
        while True:
            self.ui.clear_screen()
            self.ui.display_header("OVERVIEW")
            
            self.ui.console.print("\n[bold]Select View:[/bold]")
            self.ui.console.print("  [1] Month Overview")
            self.ui.console.print("  [2] Year Overview")
            self.ui.console.print("  [0] Back to Menu")
            
            try:
                choice = input("\nChoice: ").strip()
                
                if choice == "0":
                    break
                elif choice == "1":
                    now = datetime.datetime.now()
                    self.month_overview.display_month_view(now.year, now.month)
                    input("\nPress Enter to continue...")
                elif choice == "2":
                    now = datetime.datetime.now()
                    self.month_overview.display_year_overview(now.year)
                    input("\nPress Enter to continue...")
                    
            except (EOFError, KeyboardInterrupt):
                break

    def collect_planner_events(self) -> List[Dict[str, Any]]:
        """Build timezone-aware calendar events from upcoming incomplete planner items."""
        today = datetime.date.today()
        scheduled: Dict[datetime.date, List[Dict[str, str]]] = {}
        daily_data = self.dm.data.get("daily_planner", {})

        if isinstance(daily_data, dict):
            for date_key, day_data in sorted(daily_data.items()):
                try:
                    event_date = datetime.date.fromisoformat(date_key)
                except (TypeError, ValueError):
                    self.ui.console.print(f"[yellow]Skipping planner entries with invalid date: {date_key}[/yellow]")
                    continue
                if event_date < today or not isinstance(day_data, dict):
                    continue
                tasks = day_data.get("tasks", {})
                if not isinstance(tasks, dict):
                    continue
                for priority in ("high", "medium", "low"):
                    for index, task in enumerate(tasks.get(priority, []), 1):
                        if isinstance(task, dict):
                            if task.get("completed"):
                                continue
                            title = str(task.get("task", "")).strip()
                        else:
                            title = str(task).strip()
                        if not title:
                            continue
                        scheduled.setdefault(event_date, []).append({
                            "title": title,
                            "description": f"Daily planner task ({priority} priority).",
                            "key": f"daily:{date_key}:{priority}:{index}:{title}",
                        })

        weekly_data = self.dm.get_weekly_planner()
        backlog = weekly_data.get("backlog", {})
        backlog_date = today + datetime.timedelta(days=1)
        if isinstance(backlog, dict):
            for subject, items in backlog.items():
                for index, item in enumerate(items if isinstance(items, list) else [], 1):
                    if isinstance(item, dict):
                        if item.get("completed"):
                            continue
                        title = str(item.get("item", "")).strip()
                    else:
                        title = str(item).strip()
                    if not title:
                        continue
                    scheduled.setdefault(backlog_date, []).append({
                        "title": title,
                        "description": f"Weekly backlog item ({subject}).",
                        "key": f"weekly:{subject}:{index}:{title}",
                    })

        now = datetime.datetime.now().astimezone()
        events = []
        for event_date, items in sorted(scheduled.items()):
            start = datetime.datetime.combine(event_date, datetime.time(9)).astimezone()
            if event_date == today and start <= now:
                minute = ((now.minute // 30) + 1) * 30
                start = now.replace(hour=now.hour, minute=0, second=0, microsecond=0)
                start += datetime.timedelta(minutes=minute)
            for item in items:
                end = start + datetime.timedelta(minutes=30)
                item_id = hashlib.sha1(item["key"].encode("utf-8")).hexdigest()
                events.append({
                    "id": item_id,
                    "title": item["title"],
                    "description": item["description"],
                    "start_time": start.isoformat(),
                    "end_time": end.isoformat(),
                })
                start = end
        return events

    def run_google_calendar(self) -> None:
        """Run Google Calendar sync module."""
        self.ui.clear_screen()
        self.ui.display_header("GOOGLE CALENDAR")
        
        self.google_sync.display_status()
        
        self.ui.console.print("\n[bold]Options:[/bold]")
        self.ui.console.print("  [1] Setup Credentials")
        self.ui.console.print("  [2] Test Connection")
        self.ui.console.print("  [3] Sync Planner Events")
        self.ui.console.print("  [0] Back to Menu")
        
        try:
            choice = input("\nChoice: ").strip()
            
            if choice == "1":
                self.google_sync.setup_credentials()
            elif choice == "2":
                if self.google_sync.enabled:
                    self.ui.console.print("[green]✓ Connection successful![/green]")
                else:
                    self.ui.console.print("[red]✗ Not connected[/red]")
            elif choice == "3":
                if not self.google_sync.enabled and not self.google_sync.setup_credentials():
                    self.ui.console.print("[red]Calendar sync could not be started.[/red]")
                    return

                events = self.collect_planner_events()
                success = self.google_sync.sync_events(events)
                self.dm.data.setdefault("settings", {})["google_calendar_sync"] = success
                if not self.dm.save():
                    self.ui.console.print("[red]Sync status could not be saved to planner_data.json.[/red]")
                if success:
                    self.ui.console.print(
                        f"[green]✓ Synced {self.google_sync.last_sync_count} planner event(s).[/green]"
                    )
                else:
                    self.ui.console.print(
                        f"[red]Synced {self.google_sync.last_sync_count} planner event(s); "
                        "some events could not be synced.[/red]"
                    )
                if self.google_sync.last_sync_existing_count:
                    self.ui.console.print(
                        f"[dim]{self.google_sync.last_sync_existing_count} event(s) were already in the calendar.[/dim]"
                    )
            
        except (EOFError, KeyboardInterrupt):
            pass

    def run(self) -> None:
        """Main application loop."""
        self.ui.console.print("\n[bold green]Welcome to AL-MUNTAZAM![/bold green]")
        self.ui.console.print("Your Islamic & Academic Companion\n")
        
        try:
            while self.running:
                self.display_main_menu()
                
                # Get user choice
                try:
                    choice = input("\nChoice: ").strip()
                except (EOFError, KeyboardInterrupt):
                    break
                
                if choice == "1" or choice.lower() == "d":
                    self.run_daily_planner()
                elif choice == "2" or choice.lower() == "w":
                    self.run_weekly_planner()
                elif choice == "3" or choice.lower() == "m":
                    self.run_month_year_overview()
                elif choice == "4" or choice.lower() == "g":
                    self.run_google_calendar()
                elif choice == "5" or choice.lower() == "e" or choice.lower() == "q":
                    self.ui.console.print("\n[bold]May Allah bless your efforts! 🤲[/bold]")
                    self.ui.console.print("[dim]Data saved automatically.[/dim]")
                    self.running = False
                else:
                    self.ui.console.print("[red]Invalid choice. Please try again.[/red]")
                    
        except KeyboardInterrupt:
            self.ui.console.print("\n\n[dim]Application interrupted. Data saved.[/dim]")
        finally:
            self.dm.save()


# ============================================================================
# ENTRY POINT
# ============================================================================


if __name__ == "__main__":
    try:
        for stream in (sys.stdin, sys.stdout, sys.stderr):
            reconfigure = getattr(stream, "reconfigure", None)
            if reconfigure:
                reconfigure(encoding="utf-8")
        app = PlannerApp()
        app.run()
    except Exception as e:
        Console().print(f"\n[red]Fatal error: {e}[/red]")
        print("Please check that all dependencies are installed:")
        print("  pip install rich pyfiglet inquirer readchar google-auth-oauthlib google-api-python-client")
        sys.exit(1)
