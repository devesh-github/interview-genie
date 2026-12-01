from sqlalchemy import inspect, text
from app.database.session import Base, engine
from app.models import auth, profile, question, answer, evaluation

def migrate():
    with engine.begin() as conn:
        Base.metadata.create_all(conn)
        if "user_id" not in {c["name"] for c in inspect(conn).get_columns("profiles")}:
            conn.execute(text("ALTER TABLE profiles ADD COLUMN user_id INTEGER REFERENCES users(id)"))
        conn.execute(text("CREATE UNIQUE INDEX IF NOT EXISTS ux_profiles_user_id ON profiles(user_id)"))

if __name__ == "__main__":
    migrate()
