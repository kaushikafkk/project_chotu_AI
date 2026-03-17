"""
DevMind Demo App — a simple Flask-like REST API
Use this to test DevMind's capabilities.

Try:
  devmind index examples/demo_app/
  devmind ask "add input validation to the create_user endpoint"
  devmind ask "write tests for the UserService class" -a tester
  devmind debug "AttributeError: 'NoneType' object has no attribute 'email'"
"""

from dataclasses import dataclass, field
from typing import Optional
import json
import time


# ── Models ─────────────────────────────────────────────────────────────────────

@dataclass
class User:
    id: int
    name: str
    email: str
    created_at: float = field(default_factory=time.time)
    active: bool = True

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "email": self.email,
            "created_at": self.created_at,
            "active": self.active,
        }


@dataclass
class Post:
    id: int
    title: str
    body: str
    author_id: int
    created_at: float = field(default_factory=time.time)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "title": self.title,
            "body": self.body,
            "author_id": self.author_id,
            "created_at": self.created_at,
        }


# ── Services ───────────────────────────────────────────────────────────────────

class UserService:
    def __init__(self):
        self._users: dict[int, User] = {}
        self._next_id = 1

    def create_user(self, name: str, email: str) -> User:
        user = User(id=self._next_id, name=name, email=email)
        self._users[self._next_id] = user
        self._next_id += 1
        return user

    def get_user(self, user_id: int) -> Optional[User]:
        return self._users.get(user_id)

    def list_users(self) -> list[User]:
        return list(self._users.values())

    def delete_user(self, user_id: int) -> bool:
        if user_id in self._users:
            del self._users[user_id]
            return True
        return False

    def update_user(self, user_id: int, **kwargs) -> Optional[User]:
        user = self._users.get(user_id)
        if not user:
            return None
        for k, v in kwargs.items():
            if hasattr(user, k):
                setattr(user, k, v)
        return user


class PostService:
    def __init__(self, user_service: UserService):
        self._posts: dict[int, Post] = {}
        self._next_id = 1
        self.user_service = user_service

    def create_post(self, title: str, body: str, author_id: int) -> Post:
        # Bug: no check if author exists
        post = Post(id=self._next_id, title=title, body=body, author_id=author_id)
        self._posts[self._next_id] = post
        self._next_id += 1
        return post

    def get_post(self, post_id: int) -> Optional[Post]:
        return self._posts.get(post_id)

    def list_posts(self, author_id: Optional[int] = None) -> list[Post]:
        posts = list(self._posts.values())
        if author_id:
            posts = [p for p in posts if p.author_id == author_id]
        return posts


# ── Simple router ──────────────────────────────────────────────────────────────

class SimpleAPI:
    def __init__(self):
        self.user_svc = UserService()
        self.post_svc = PostService(self.user_svc)
        self.routes: dict[str, callable] = {}
        self._register_routes()

    def _register_routes(self):
        self.routes = {
            "GET /users":         self._list_users,
            "POST /users":        self._create_user,
            "GET /posts":         self._list_posts,
            "POST /posts":        self._create_post,
        }

    def handle(self, method: str, path: str, body: dict = None) -> dict:
        key = f"{method} {path}"
        handler = self.routes.get(key)
        if not handler:
            return {"error": "Not found", "status": 404}
        try:
            return handler(body or {})
        except Exception as e:
            return {"error": str(e), "status": 500}

    def _list_users(self, _) -> dict:
        return {"users": [u.to_dict() for u in self.user_svc.list_users()], "status": 200}

    def _create_user(self, body: dict) -> dict:
        # Missing validation — DevMind can add it!
        name = body.get("name")
        email = body.get("email")
        user = self.user_svc.create_user(name, email)
        return {"user": user.to_dict(), "status": 201}

    def _list_posts(self, _) -> dict:
        return {"posts": [p.to_dict() for p in self.post_svc.list_posts()], "status": 200}

    def _create_post(self, body: dict) -> dict:
        post = self.post_svc.create_post(
            body.get("title", ""),
            body.get("body", ""),
            body.get("author_id", 0),
        )
        return {"post": post.to_dict(), "status": 201}


# ── Entry point ────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    api = SimpleAPI()

    # Demo
    print("Creating user...")
    r = api.handle("POST", "/users", {"name": "Kaushik", "email": "k@example.com"})
    print(json.dumps(r, indent=2))

    print("\nListing users...")
    r = api.handle("GET", "/users")
    print(json.dumps(r, indent=2))
