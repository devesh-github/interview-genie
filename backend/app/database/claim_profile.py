"""Offline operator-only legacy profile assignment. Stop the server first."""
import argparse
from sqlalchemy import select
from app.database.session import SessionLocal
from app.models.auth import User
from app.models.profile import Profile
from app.database.migrate import migrate

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("profile_id", type=int)
    parser.add_argument("email")
    args = parser.parse_args()
    migrate()
    with SessionLocal() as db:
        user = db.scalar(select(User).where(User.email == args.email.strip().casefold()))
        profile = db.get(Profile, args.profile_id)
        if not user or not profile or profile.user_id is not None or db.scalar(select(Profile).where(Profile.user_id == user.id)):
            raise SystemExit("Cannot assign: check account, profile and existing ownership")
        if input(f"Assign profile {profile.id} ({profile.name}) to {user.email}? Type YES: ") != "YES": return
        profile.user_id = user.id
        db.commit()
        print("Profile assigned")

if __name__ == "__main__": main()
