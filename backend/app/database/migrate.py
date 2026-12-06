from sqlalchemy import inspect, text
from app.database.session import Base, engine
from app.models import auth, profile, question, answer, evaluation, schedule, mock_interview

def migrate():
    with engine.begin() as conn:
        Base.metadata.create_all(conn)
        conn.execute(text("CREATE TABLE IF NOT EXISTS ai_usage (id INTEGER PRIMARY KEY, day TEXT NOT NULL, user_id INTEGER NOT NULL)"))
        conn.execute(text("CREATE INDEX IF NOT EXISTS ix_ai_usage_day ON ai_usage(day,user_id)"))
        conn.execute(text("CREATE UNIQUE INDEX IF NOT EXISTS ux_mock_user_request ON mock_interviews(user_id, request_id)"))
        if "user_id" not in {c["name"] for c in inspect(conn).get_columns("profiles")}:
            conn.execute(text("ALTER TABLE profiles ADD COLUMN user_id INTEGER REFERENCES users(id)"))
        conn.execute(text("CREATE UNIQUE INDEX IF NOT EXISTS ux_profiles_user_id ON profiles(user_id)"))

if __name__ == "__main__":
    migrate()
