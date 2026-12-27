#!/usr/bin/env python3
import json
import re
from pathlib import Path
from datetime import datetime

from memory import create_default_memory_profile

MEMORY_FILE = Path("/config/house_memory/house_memory.json")
MAX_ATTR_CHARS = 12000
MAX_RECENT_MEMORIES = 20


def clean_list(value):
    if not value:
        return []
    if isinstance(value, list):
        return [str(item).strip() for item in value if str(item).strip()]
    if isinstance(value, str):
        return [value.strip()] if value.strip() else []
    return []


def add_list(lines, label, items):
    items = clean_list(items)
    if items:
        lines.append(f"{label}: " + "; ".join(items))


def normalize_memory_key(text, subject=None):
    return (str(text or "").strip().casefold(), str(subject or "").strip().casefold())


def summarize_food(lines, food):
    if not isinstance(food, dict):
        return
    add_list(lines, "Food likes", food.get("likes"))
    add_list(lines, "Food dislikes", food.get("dislikes"))
    add_list(lines, "Favorite meals", food.get("favorite_meals"))
    add_list(lines, "Restaurants or cuisines", food.get("restaurants_or_cuisines"))
    add_list(lines, "Dietary notes", food.get("dietary_notes"))


def summarize_tv_movies(lines, tv):
    if not isinstance(tv, dict):
        return
    add_list(lines, "TV/movie likes", tv.get("likes"))
    add_list(lines, "TV/movie dislikes", tv.get("dislikes"))
    add_list(lines, "Favorite shows", tv.get("favorite_shows"))
    add_list(lines, "Favorite movies", tv.get("favorite_movies"))
    add_list(lines, "Preferred genres", tv.get("genres"))


def summarize_music(lines, music):
    if not isinstance(music, dict):
        return
    add_list(lines, "Music likes", music.get("likes"))
    add_list(lines, "Music dislikes", music.get("dislikes"))
    add_list(lines, "Favorite artists", music.get("favorite_artists"))
    add_list(lines, "Favorite genres", music.get("favorite_genres"))
    add_list(lines, "Music listening contexts", music.get("listening_contexts"))


def summarize_person(name, person):
    lines = [f"{name} profile"]

    personal = person.get("personal_profile", {})
    home_ai = person.get("home_ai_context", {})

    add_list(lines, "General description", personal.get("general_description"))
    add_list(lines, "Personality notes", personal.get("personality_notes"))
    add_list(lines, "Likes", personal.get("likes"))
    add_list(lines, "Dislikes", personal.get("dislikes"))

    summarize_food(lines, personal.get("food_preferences", {}))
    summarize_tv_movies(lines, personal.get("tv_and_movies", {}))
    summarize_music(lines, personal.get("music", {}))

    add_list(lines, "Hobbies and interests", personal.get("hobbies_and_interests"))
    add_list(lines, "Conversation preferences", personal.get("conversation_preferences"))

    add_list(lines, "Relationship to house AI", home_ai.get("relationship_to_house_ai"))
    add_list(lines, "Current projects", home_ai.get("current_projects"))
    add_list(lines, "Household context", home_ai.get("household_context"))

    add_list(lines, "Assistant should", person.get("assistant_should"))
    add_list(lines, "Assistant should not", person.get("assistant_should_not"))

    return " | ".join(lines)[:MAX_ATTR_CHARS]


def summarize_house(house):
    lines = []

    if not isinstance(house, dict):
        return ""

    if house.get("name"):
        lines.append(f"House name: {house.get('name')}")

    if house.get("assistant_name"):
        lines.append(f"Assistant name: {house.get('assistant_name')}")

    add_list(lines, "House personality", house.get("personality"))
    add_list(lines, "Standing rules", house.get("standing_rules"))

    return " | ".join(lines)[:MAX_ATTR_CHARS]


def add_person_lists(lines, section, suffix, label):
    """Add lists stored per person, such as "sam_solo" -> "Sam solo watching"."""
    for key, items in section.items():
        if isinstance(key, str) and key.endswith(suffix) and key != suffix:
            name = key[: -len(suffix)].replace("_", " ").title()
            add_list(lines, f"{name} {label}", items)


def add_contrasting_likes(lines, section):
    """Add "sam_likes_alex_dislikes" lists as "Sam likes but Alex dislikes"."""
    for key, items in section.items():
        match = re.fullmatch(r"(.+)_likes_(.+)_dislikes", str(key))
        if match:
            liker, disliker = (part.replace("_", " ").title() for part in match.groups())
            add_list(lines, f"{liker} likes but {disliker} dislikes", items)


def summarize_shared_preferences(shared):
    if not isinstance(shared, dict):
        return ""

    lines = ["Shared preferences"]

    food = shared.get("food", {})
    if isinstance(food, dict):
        add_list(lines, "Foods both like", food.get("both_like"))
        add_list(lines, "Shared favorite meals", food.get("shared_favorites"))
        add_list(lines, "Avoid for shared meals", food.get("avoid_for_shared_meals"))
        add_contrasting_likes(lines, food)

    tv = shared.get("tv_and_movies", {})
    if isinstance(tv, dict):
        add_list(lines, "TV/movies both like", tv.get("both_like"))
        add_list(lines, "Watch together", tv.get("watch_together"))
        add_person_lists(lines, tv, "_solo", "solo watching")
        add_list(lines, "Avoid for shared watching", tv.get("avoid_for_shared_watching"))

    music = shared.get("music", {})
    if isinstance(music, dict):
        add_list(lines, "Music both like", music.get("both_like"))
        add_list(lines, "House background music", music.get("house_background_music"))
        add_person_lists(lines, music, "_solo", "solo music")
        add_list(lines, "Avoid for shared spaces", music.get("avoid_for_shared_spaces"))

    activities = shared.get("activities", {})
    if isinstance(activities, dict):
        add_list(lines, "Activities both enjoy", activities.get("both_enjoy"))
        add_person_lists(lines, activities, "_prefers", "prefers activities")

    return " | ".join(lines)[:MAX_ATTR_CHARS]


def summarize_recent_memories(memories):
    if not isinstance(memories, list):
        return ""

    lines = []
    seen = set()
    for memory in reversed(memories):
        if not isinstance(memory, dict):
            continue
        text = str(memory.get("text", "")).strip()
        if not text:
            continue
        subject = str(memory.get("subject", "")).strip()
        key = normalize_memory_key(text, subject)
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


def main():
    try:
        data = json.loads(MEMORY_FILE.read_text(encoding="utf-8"))
    except FileNotFoundError:
        data = create_default_memory_profile()
        MEMORY_FILE.parent.mkdir(parents=True, exist_ok=True)
        MEMORY_FILE.write_text(
            json.dumps(data, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )

    people = data.get("people", {})
    person_summaries = {}
    if isinstance(people, dict):
        for name, person in people.items():
            if isinstance(person, dict):
                person_summaries[str(name).lower()] = summarize_person(str(name), person)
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

    output = {
        # One attribute per person, for example "sam"; the fixed keys below win.
        **person_summaries,
        "status": "loaded",
        "summary": " | ".join(summary_parts),
        "house": house,
        "shared_preferences": shared,
        "recent_memories": recent_memories,
        "updated": datetime.now().isoformat(timespec="seconds")
    }

    print(json.dumps(output, ensure_ascii=False))


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(json.dumps({
            "status": "error",
            "summary": f"House memory unavailable: {e}",
            "house": "",
            "shared_preferences": "",
            "recent_memories": "",
            "updated": datetime.now().isoformat(timespec="seconds")
        }))
