"""
Seeds a few starter achievements matching the codes checked in
services/gamification.py. Run once after create_tables:

    python -m app.seed_achievements

There's no admin UI for achievements yet -- they're closer to fixed
launch content than something you'd manage daily like tournaments or
skaters, so this script (or direct DB access) is the way to add more for
now. icon_url below are placeholder paths; upload real icon images to
match them (or edit the rows directly) before relying on them in the UI.
"""
from app.database import SessionLocal
from app.models import Achievement

STARTER_ACHIEVEMENTS = [
    {
        "code": "first_team",
        "name": "First Team",
        "description": "Selected your first tournament team.",
        "icon_url": "/static/achievements/first_team.png",
    },
    {
        "code": "500_points",
        "name": "500 Club",
        "description": "Reached 500 lifetime points.",
        "icon_url": "/static/achievements/500_points.png",
    },
]


def main() -> None:
    db = SessionLocal()
    try:
        added = 0
        for data in STARTER_ACHIEVEMENTS:
            exists = db.query(Achievement).filter_by(code=data["code"]).first()
            if exists is None:
                db.add(Achievement(**data))
                added += 1
        db.commit()
        print(f"Seeded {added} new achievement(s), skipped {len(STARTER_ACHIEVEMENTS) - added} already present.")
    finally:
        db.close()


if __name__ == "__main__":
    main()
