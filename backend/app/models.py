import hashlib
from datetime import datetime, timezone

from sqlalchemy import CheckConstraint, func, select
from sqlalchemy.orm import column_property, deferred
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


def set_avatar(user, avatar):
    """avatar is (bytes, mime) to set, or None to clear."""
    if avatar is None:
        user.avatar_data = user.avatar_mime = user.avatar_version = None
        return
    data, mime = avatar
    user.avatar_data, user.avatar_mime = data, mime
    user.avatar_version = hashlib.sha1(data).hexdigest()[:12]


class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(30), unique=True, nullable=False, index=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)
    display_name = db.Column(db.String(50))
    bio = db.Column(db.String(280))
    location = db.Column(db.String(60))
    # Avatar bytes live in the database (hosting disks are ephemeral). Deferred so list queries never load them.
    avatar_data = deferred(db.Column(db.LargeBinary))
    avatar_mime = db.Column(db.String(20))
    avatar_version = db.Column(db.String(16))  # short hash, used to bust browser caches

    posts = db.relationship("Post", back_populates="author", cascade="all, delete-orphan")
    recommendations = db.relationship("Recommendation", cascade="all, delete-orphan")

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def to_public_dict(self):
        """Minimal shape embedded in posts."""
        return {
            "id": self.id,
            "username": self.username,
            "display_name": self.display_name or self.username,
            "avatar_version": self.avatar_version,
        }

    def to_dict(self, private=False):
        data = self.to_public_dict()
        data.update({"bio": self.bio, "location": self.location, "created_at": iso(self.created_at)})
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
    recommendations = db.relationship("Recommendation", cascade="all, delete-orphan")

    def to_dict(self, full=False, recommended_by_me=False):
        data = {
            "id": self.id,
            "title": self.title,
            "excerpt": make_excerpt(self.content),
            "category": self.category,
            "category_label": CATEGORIES.get(self.category, self.category.title()),
            "recommend_count": self.recommend_count,
            "author": self.author.to_public_dict(),
            "reading_time": reading_time_minutes(self.content),
            "created_at": iso(self.created_at),
            "updated_at": iso(self.updated_at),
        }
        if full:
            data["content"] = self.content
            data["recommended_by_me"] = recommended_by_me
        return data


class Recommendation(db.Model):
    """A reader recommending someone else's post. One per (user, post)."""

    __tablename__ = "recommendations"

    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    post_id = db.Column(db.Integer, db.ForeignKey("posts.id", ondelete="CASCADE"), primary_key=True, index=True)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow, index=True)


Post.recommend_count = column_property(
    select(func.count(Recommendation.user_id))
    .where(Recommendation.post_id == Post.id)
    .correlate_except(Recommendation)
    .scalar_subquery()
)
