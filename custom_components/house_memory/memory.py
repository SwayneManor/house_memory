"""House memory storage and summary helpers."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
import json
import re
from pathlib import Path
from typing import Any

MAX_ATTR_CHARS = 12000
MAX_RECENT_MEMORIES = 20

DEFAULT_ALLOWED_MEMORY_TYPES = [
    "communication preferences",
    "likes and dislikes",
    "food preferences",
    "TV and movie preferences",
    "music preferences",
    "hobbies and interests",
    "current projects",
    "home routines",
    "assistant behavior preferences",
    "safe household context",
]

DEFAULT_DO_NOT_STORE = [
    "medical details",
    "financial details",
    "legal details",
    "private relationship details",
    "secrets or credentials",
    "passwords",
    "PINs",
    "API keys",
    "precise addresses",
]


class HouseMemoryError(Exception):
    """Raised when house memory cannot be loaded or updated."""


def _clean_list(value: Any) -> list[str]:
    if not value:
        return []
    if isinstance(value, list):
        return [str(item).strip() for item in value if str(item).strip()]
    if isinstance(value, str):
        return [value.strip()] if value.strip() else []
    return []


def _add_list(lines: list[str], label: str, items: Any) -> None:
    cleaned = _clean_list(items)
    if cleaned:
        lines.append(f"{label}: " + "; ".join(cleaned))


def _normalize_memory_key(text: Any, subject: Any = None) -> tuple[str, str]:
    return (str(text or "").strip().casefold(), str(subject or "").strip().casefold())


def _parse_people(value: Any) -> list[str]:
    if not value:
        return []
    if isinstance(value, list):
        raw_people = value
    else:
        raw_people = str(value).split(",")
    return [str(person).strip() for person in raw_people if str(person).strip()]


def create_person_profile(name: str) -> dict[str, Any]:
    """Create a blank person profile with the expected memory shape."""
    return {
        "display_name": name,
        "known_names": [name],
        "personal_profile": {
            "general_description": [],
            "personality_notes": [],
            "likes": [],
            "dislikes": [],
            "food_preferences": {
                "likes": [],
                "dislikes": [],
                "favorite_meals": [],
                "restaurants_or_cuisines": [],
                "dietary_notes": [],
            },
            "tv_and_movies": {
                "likes": [],
                "dislikes": [],
                "favorite_shows": [],
                "favorite_movies": [],
                "genres": [],
            },
            "music": {
                "likes": [],
                "dislikes": [],
                "favorite_artists": [],
                "favorite_genres": [],
                "listening_contexts": [],
            },
            "hobbies_and_interests": [],
            "conversation_preferences": [],
        },
        "home_ai_context": {
            "relationship_to_house_ai": [],
            "current_projects": [],
            "household_context": [],
        },
        "assistant_should": [
            f"Use {name}'s preferences only when they are relevant.",
        ],
        "assistant_should_not": [
            "Do not invent preferences that are not stored.",
        ],
        "memory_policy": {
            "profile_owner_approved": False,
            "last_reviewed": "",
            "allowed_memory_types": DEFAULT_ALLOWED_MEMORY_TYPES.copy(),
            "do_not_store": DEFAULT_DO_NOT_STORE.copy(),
        },
    }


def create_default_memory_profile(
    house_name: str = "House",
    assistant_name: str = "House Assistant",
    people: Any = None,
) -> dict[str, Any]:
    """Create a starter memory file for new installations."""
    profile = {
        "schema_version": 1,
        "house": {
            "name": house_name,
            "assistant_name": assistant_name,
            "personality": [
                "Warm, concise, and practical.",
            ],
            "standing_rules": [
                "Use household context when it is relevant.",
                "Do not pretend memory is live Home Assistant state.",
                "Acknowledge uncertainty when memory is incomplete.",
            ],
        },
        "people": {},
        "shared_preferences": {
            "food": {
                "both_like": [],
                "shared_favorites": [],
                "avoid_for_shared_meals": [],
            },
            "tv_and_movies": {
                "both_like": [],
                "watch_together": [],
                "avoid_for_shared_watching": [],
            },
            "music": {
                "both_like": [],
                "house_background_music": [],
                "avoid_for_shared_spaces": [],
            },
            "activities": {
                "both_enjoy": [],
            },
        },
        "home": {
            "floors": {},
            "areas": {},
            "house_rules": {},
        },
        "memories": [],
    }

    for person in _parse_people(people):
        profile["people"][person] = create_person_profile(person)

    return profile


def _summarize_food(lines: list[str], food: Any) -> None:
    if not isinstance(food, dict):
        return
    _add_list(lines, "Food likes", food.get("likes"))
    _add_list(lines, "Food dislikes", food.get("dislikes"))
    _add_list(lines, "Favorite meals", food.get("favorite_meals"))
    _add_list(lines, "Restaurants or cuisines", food.get("restaurants_or_cuisines"))
    _add_list(lines, "Dietary notes", food.get("dietary_notes"))


def _summarize_tv_movies(lines: list[str], tv: Any) -> None:
    if not isinstance(tv, dict):
        return
    _add_list(lines, "TV/movie likes", tv.get("likes"))
    _add_list(lines, "TV/movie dislikes", tv.get("dislikes"))
    _add_list(lines, "Favorite shows", tv.get("favorite_shows"))
    _add_list(lines, "Favorite movies", tv.get("favorite_movies"))
    _add_list(lines, "Preferred genres", tv.get("genres"))


def _summarize_music(lines: list[str], music: Any) -> None:
    if not isinstance(music, dict):
        return
    _add_list(lines, "Music likes", music.get("likes"))
    _add_list(lines, "Music dislikes", music.get("dislikes"))
    _add_list(lines, "Favorite artists", music.get("favorite_artists"))
    _add_list(lines, "Favorite genres", music.get("favorite_genres"))
    _add_list(lines, "Music listening contexts", music.get("listening_contexts"))


def summarize_person(name: str, person: Any) -> str:
    """Build an Assist-friendly one-line profile summary for one person."""
    if not isinstance(person, dict):
        return ""

    lines = [f"{name} profile"]
    personal = person.get("personal_profile", {})
    home_ai = person.get("home_ai_context", {})

    if isinstance(personal, dict):
        _add_list(lines, "General description", personal.get("general_description"))
        _add_list(lines, "Personality notes", personal.get("personality_notes"))
        _add_list(lines, "Likes", personal.get("likes"))
        _add_list(lines, "Dislikes", personal.get("dislikes"))
        _summarize_food(lines, personal.get("food_preferences", {}))
        _summarize_tv_movies(lines, personal.get("tv_and_movies", {}))
        _summarize_music(lines, personal.get("music", {}))
        _add_list(lines, "Hobbies and interests", personal.get("hobbies_and_interests"))
        _add_list(lines, "Conversation preferences", personal.get("conversation_preferences"))

    if isinstance(home_ai, dict):
        _add_list(lines, "Relationship to house AI", home_ai.get("relationship_to_house_ai"))
        _add_list(lines, "Current projects", home_ai.get("current_projects"))
        _add_list(lines, "Household context", home_ai.get("household_context"))

    _add_list(lines, "Assistant should", person.get("assistant_should"))
    _add_list(lines, "Assistant should not", person.get("assistant_should_not"))

    return " | ".join(lines)[:MAX_ATTR_CHARS]


def summarize_house(house: Any) -> str:
    """Build a one-line summary of the house profile."""
    if not isinstance(house, dict):
        return ""

    lines: list[str] = []
    if house.get("name"):
        lines.append(f"House name: {house.get('name')}")
    if house.get("assistant_name"):
        lines.append(f"Assistant name: {house.get('assistant_name')}")

    _add_list(lines, "House personality", house.get("personality"))
    _add_list(lines, "Standing rules", house.get("standing_rules"))
    return " | ".join(lines)[:MAX_ATTR_CHARS]


def _add_person_lists(lines: list[str], section: dict[str, Any], suffix: str, label: str) -> None:
    """Add lists stored per person, such as "sam_solo" -> "Sam solo watching"."""
    for key, items in section.items():
        if isinstance(key, str) and key.endswith(suffix) and key != suffix:
            name = key[: -len(suffix)].replace("_", " ").title()
            _add_list(lines, f"{name} {label}", items)


def _add_contrasting_likes(lines: list[str], section: dict[str, Any]) -> None:
    """Add "sam_likes_alex_dislikes" lists as "Sam likes but Alex dislikes"."""
    for key, items in section.items():
        match = re.fullmatch(r"(.+)_likes_(.+)_dislikes", str(key))
        if match:
            liker, disliker = (part.replace("_", " ").title() for part in match.groups())
            _add_list(lines, f"{liker} likes but {disliker} dislikes", items)


def summarize_shared_preferences(shared: Any) -> str:
    """Build a one-line summary of shared household preferences."""
    if not isinstance(shared, dict):
        return ""

    lines = ["Shared preferences"]

    food = shared.get("food", {})
    if isinstance(food, dict):
        _add_list(lines, "Foods both like", food.get("both_like"))
        _add_list(lines, "Shared favorite meals", food.get("shared_favorites"))
        _add_list(lines, "Avoid for shared meals", food.get("avoid_for_shared_meals"))
        _add_contrasting_likes(lines, food)

    tv = shared.get("tv_and_movies", {})
    if isinstance(tv, dict):
        _add_list(lines, "TV/movies both like", tv.get("both_like"))
        _add_list(lines, "Watch together", tv.get("watch_together"))
        _add_person_lists(lines, tv, "_solo", "solo watching")
        _add_list(lines, "Avoid for shared watching", tv.get("avoid_for_shared_watching"))

    music = shared.get("music", {})
    if isinstance(music, dict):
        _add_list(lines, "Music both like", music.get("both_like"))
        _add_list(lines, "House background music", music.get("house_background_music"))
        _add_person_lists(lines, music, "_solo", "solo music")
        _add_list(lines, "Avoid for shared spaces", music.get("avoid_for_shared_spaces"))

    activities = shared.get("activities", {})
    if isinstance(activities, dict):
        _add_list(lines, "Activities both enjoy", activities.get("both_enjoy"))
        _add_person_lists(lines, activities, "_prefers", "prefers activities")

    return " | ".join(lines)[:MAX_ATTR_CHARS]


def summarize_recent_memories(memories: Any) -> str:
    """Build an Assist-friendly summary of recent append-only memory notes."""
    if not isinstance(memories, list):
        return ""

    lines: list[str] = []
    seen: set[tuple[str, str]] = set()
    for memory in reversed(memories):
        if not isinstance(memory, dict):
            continue
        text = str(memory.get("text", "")).strip()
        if not text:
            continue
        subject = str(memory.get("subject", "")).strip()
        key = _normalize_memory_key(text, subject)
        if key in seen:
            continue
        seen.add(key)
        if subject:
            lines.append(f"{subject}: {text}")
        else:
            lines.append(text)
        if len(lines) >= MAX_RECENT_MEMORIES:
            break

    return " | ".join(reversed(lines))[:MAX_ATTR_CHARS]


@dataclass
class HouseMemorySnapshot:
    """A loaded and summarized view of the memory file."""

    data: dict[str, Any]
    output: dict[str, Any]


class HouseMemoryStore:
    """Read and write the persistent house memory profile."""

    def __init__(self, memory_file: str) -> None:
        self.memory_file = Path(memory_file)

    def load(self) -> HouseMemorySnapshot:
        """Load memory from disk and return both raw and summarized forms."""
        try:
            data = json.loads(self.memory_file.read_text(encoding="utf-8"))
        except FileNotFoundError:
            data = create_default_memory_profile()
            self._write(data)
        except json.JSONDecodeError as err:
            raise HouseMemoryError(f"Memory file is not valid JSON: {err}") from err
        except OSError as err:
            raise HouseMemoryError(f"Unable to read memory file: {err}") from err

        if not isinstance(data, dict):
            raise HouseMemoryError("Memory file root must be a JSON object")

        return HouseMemorySnapshot(data=data, output=self._summarize(data))

    def initialize_profile(
        self,
        house_name: str | None = None,
        assistant_name: str | None = None,
        people: Any = None,
    ) -> dict[str, Any]:
        """Create or update the starter house profile."""
        snapshot = self.load()
        data = snapshot.data

        house = data.setdefault("house", {})
        if not isinstance(house, dict):
            raise HouseMemoryError("The top-level house field must be an object")
        clean_house_name = house_name.strip() if house_name else ""
        clean_assistant_name = assistant_name.strip() if assistant_name else ""
        if clean_house_name:
            house["name"] = clean_house_name
        if clean_assistant_name:
            house["assistant_name"] = clean_assistant_name

        profiles = data.setdefault("people", {})
        if not isinstance(profiles, dict):
            raise HouseMemoryError("The top-level people field must be an object")
        created_people = []
        for person in _parse_people(people):
            if person not in profiles:
                profiles[person] = create_person_profile(person)
                created_people.append(person)

        default_profile = create_default_memory_profile()
        data.setdefault("shared_preferences", default_profile["shared_preferences"])
        data.setdefault("home", default_profile["home"])
        data.setdefault("memories", [])
        self._write(data)
        return {
            "house": house,
            "created_people": created_people,
            "people": sorted(profiles.keys()),
        }

    def add_memory(
        self,
        text: str,
        category: str | None = None,
        subject: str | None = None,
        source: str | None = None,
        confidence: float | None = None,
    ) -> dict[str, Any]:
        """Append a durable memory item to the top-level memories list."""
        clean_text = text.strip()
        if not clean_text:
            raise HouseMemoryError("Memory text is required")
        if confidence is not None and not 0 <= confidence <= 1:
            raise HouseMemoryError("Memory confidence must be between 0 and 1")

        snapshot = self.load()
        data = snapshot.data
        memories = data.setdefault("memories", [])
        if not isinstance(memories, list):
            raise HouseMemoryError("The top-level memories field must be a list")

        clean_subject = subject.strip() if subject else None
        new_key = _normalize_memory_key(clean_text, clean_subject)
        for memory in memories:
            if not isinstance(memory, dict):
                continue
            if _normalize_memory_key(memory.get("text"), memory.get("subject")) == new_key:
                duplicate = dict(memory)
                duplicate["duplicate"] = True
                return duplicate

        entry = {
            "text": clean_text,
            "created": datetime.now().isoformat(timespec="seconds"),
        }
        if category:
            entry["category"] = category.strip()
        if clean_subject:
            entry["subject"] = clean_subject
        if source:
            entry["source"] = source.strip()
        if confidence is not None:
            entry["confidence"] = confidence

        memories.append(entry)
        self._write(data)
        return entry

    def _write(self, data: dict[str, Any]) -> None:
        try:
            self.memory_file.parent.mkdir(parents=True, exist_ok=True)
            self.memory_file.write_text(
                json.dumps(data, ensure_ascii=False, indent=2) + "\n",
                encoding="utf-8",
            )
        except OSError as err:
            raise HouseMemoryError(f"Unable to write memory file: {err}") from err

    def _summarize(self, data: dict[str, Any]) -> dict[str, Any]:
        people = data.get("people", {})
        person_summaries = {}
        if isinstance(people, dict):
            for name, person in people.items():
                summary = summarize_person(str(name), person)
                if summary:
                    person_summaries[str(name).lower()] = summary

        house = summarize_house(data.get("house", {}))
        shared = summarize_shared_preferences(data.get("shared_preferences", {}))
        recent_memories = summarize_recent_memories(data.get("memories", []))

        summary_parts = []
        if house:
            summary_parts.append(house)
        for name in person_summaries:
            summary_parts.append(f"{name.title()} profile is available.")
        if shared:
            summary_parts.append("Shared household preferences are available.")
        if recent_memories:
            summary_parts.append("Recent durable memory notes are available.")

        output: dict[str, Any] = {
            "status": "loaded",
            "summary": " | ".join(summary_parts),
            "house": house,
            "shared_preferences": shared,
            "recent_memories": recent_memories,
            "people": person_summaries,
            "updated": datetime.now().isoformat(timespec="seconds"),
        }
        output.update(person_summaries)
        return output
