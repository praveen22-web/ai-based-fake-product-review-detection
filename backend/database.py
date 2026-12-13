from sqlalchemy import create_engine, Column, Integer, String, Float
from sqlalchemy.orm import declarative_base, sessionmaker
import os

# Use ephemeral /tmp storage on Vercel; use a local SQLite file otherwise.
if os.environ.get("VERCEL"):
    DATABASE_URL = "sqlite:////tmp/reviews.db"
else:
    DATABASE_URL = os.environ.get("DATABASE_URL", "sqlite:///./reviews.db")

engine = create_engine(
    DATABASE_URL, connect_args={"check_same_thread": False}
)

SessionLocal = sessionmaker(bind=engine)

Base = declarative_base()


class ReviewLog(Base):
    __tablename__ = "review_logs"

    id = Column(Integer, primary_key=True, index=True)
    review_text = Column(String)
    prediction = Column(String)
    fake_probability = Column(Float)
    category = Column(String, default="General")
    


# create tables automatically
Base.metadata.create_all(bind=engine)