from datetime import datetime, timezone

from sqlalchemy import CheckConstraint
from werkzeug.security import check_password_hash, generate_password_hash

from .extensions import db
from .utils import make_excerpt, reading_time_minutes

# slug -> label shown in the UI
CATEGORIES = {
    "personal": "Personal Blogs",
    "travel": "Travel Reviews",
    "movies": "Movie Reviews",
    "books": "Book Reviews",
    "food": "Restaurant Reviews",
}


def utcnow():
    return datetime.now(timezone.utc)


def iso(dt):
    """ISO-8601 in UTC. SQLite returns naive datetimes, so treat those as UTC."""
    if dt is None:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(30), unique=True, nullable=False, index=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)

    posts = db.relationship("Post", back_populates="author", cascade="all, delete-orphan")

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def to_dict(self, private=False):
        data = {"id": self.id, "username": self.username, "created_at": iso(self.created_at)}
        if private:
            data["email"] = self.email
        return data


class Post(db.Model):
    __tablename__ = "posts"
    __table_args__ = (
        CheckConstraint(
            "category IN ('personal', 'travel', 'movies', 'books', 'food')",
            name="ck_posts_category",
        ),
    )

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(100), nullable=False)
    content = db.Column(db.Text, nullable=False)
    category = db.Column(db.String(20), nullable=False, index=True)
    author_id = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow, index=True)
    updated_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)

    author = db.relationship("User", back_populates="posts")

    def to_dict(self, full=False):
        data = {
            "id": self.id,
            "title": self.title,
            "excerpt": make_excerpt(self.content),
            "category": self.category,
            "category_label": CATEGORIES.get(self.category, self.category.title()),
            "author": {"id": self.author.id, "username": self.author.username},
            "reading_time": reading_time_minutes(self.content),
            "created_at": iso(self.created_at),
            "updated_at": iso(self.updated_at),
        }
        if full:
            data["content"] = self.content
        return data
