# Al-Monazem-Planner
A terminal-based Islamic and academic planner inspired by Mohammad Salah's 30-day plan.

## Features

- Daily task matrix with priorities and task completion
- Morning and evening Azkar tracking
- Gratitude, situation, venting, and daily rating fields
- Weekly prayer and Quran tracking
- Weekly goals, reflections, notes, and subject backlog
- End-of-week archiving and artist relaxation modes
- Month and year overviews
- Optional Google Calendar OAuth integration
- Local JSON persistence with automatic schema migration

## Run

```powers
py -3 -m pip install -r requirements.txt
py -3 planner.py
```

Data is stored in `planner_data.json` beside `planner.py`.
