"""Custom `flask` commands."""
import json
import os
import secrets
from datetime import timedelta
from pathlib import Path

import click

from .extensions import db
from .models import Post, Recommendation, User, utcnow

SEED_FILE = Path(__file__).resolve().parent.parent / "seed_data.json"


def register_cli(app):
    @app.cli.command("seed")
    @click.option("--force", is_flag=True, help="Seed even if posts already exist.")
    def seed(force):
        """Load sample users and posts (does nothing if posts already exist)."""
        if Post.query.first() and not force:
            click.echo("Posts already exist - skipping seed. Use --force to add the sample data anyway.")
            return

        data = json.loads(SEED_FILE.read_text(encoding="utf-8"))
        demo_password = os.environ.get("SEED_DEMO_PASSWORD", "demo12345")
        users = {}
        for entry in data["users"]:
            user = User.query.filter_by(username=entry["username"]).first()
            if user is None:
                user = User(
                    username=entry["username"],
                    email=entry["email"],
                    display_name=entry.get("display_name"),
                    bio=entry.get("bio"),
                    location=entry.get("location"),
                )
                # Only the "demo" account gets a known password; the rest are not loginable.
                user.set_password(demo_password if entry["username"] == "demo" else secrets.token_urlsafe(24))
                db.session.add(user)
            users[entry["username"]] = user

        now = utcnow()
        posts_by_title = {}
        for index, entry in enumerate(data["posts"]):
            created = now - timedelta(days=entry["days_ago"], hours=index)
            post = Post(
                title=entry["title"],
                content=entry["content"],
                category=entry["category"],
                author=users[entry["author"]],
                created_at=created,
                updated_at=created,
            )
            posts_by_title[entry["title"]] = post
            db.session.add(post)
        db.session.flush()
        for entry in data.get("recommendations", []):
            db.session.add(Recommendation(user_id=users[entry["user"]].id, post_id=posts_by_title[entry["post"]].id))
        db.session.commit()
        click.echo(f"Seeded {len(data['users'])} users, {len(data['posts'])} posts and {len(data.get('recommendations', []))} recommendations.")
