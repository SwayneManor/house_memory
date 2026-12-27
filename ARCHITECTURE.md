# Architecture

House Memory is a Home Assistant custom integration that keeps durable household
context available to Assist, custom conversation agents, and automations.

## Goals

- Store household context that is useful to a conversational home AI.
- Keep memory local and human-readable.
- Expose memory through Home Assistant-native surfaces.
- Make it safe to install and update through HACS.
- Keep the design simple enough for community users to understand and inspect.

Current household status: House Memory is installed and has passed basic testing.

## Non-Goals

- Replace Home Assistant state, areas, devices, entities, or the entity
  registry.
- Store secrets, credentials, medical details, financial details, legal details,
  or other high-risk private information.
- Require a separate service container for the first useful version.
- Make every conversation automatically write memory without policy boundaries.

## Cross-Project Architecture Contract

House Memory is one layer in a larger Home Assistant voice AI architecture. It
must stay independent while remaining easy to compose with the other layers.

The intended project boundaries are:

```text
House Memory
  Stable, curated household and profile context.

Voice Assist Recall
  Historical conversation turns, sessions, summaries, and recall search.

Identity Context
  Speaker/person/source identification supplied by Home Assistant, speaker
  recognition, Twilio PINs, companion apps, or other adapters.

Context Engine / Assist Adapter
  Runtime prompt assembly that decides what stable memory, recalled history,
  Home Assistant state, and request metadata belong in the current AI prompt.
```

House Memory should not become the conversation transcript store. It should store
facts that are durable enough to help future conversations, automations, and
assistant behavior.

Voice Assist Recall may suggest durable facts discovered from conversations, but
House Memory should remain the reviewed and curated destination for those facts.
Conversation history should remain in Voice Assist Recall unless it has been
explicitly promoted or added as stable household context.

Shared integration principles:

- Keep each project installable and useful on its own.
- Communicate through Home Assistant-native services, sensors, events, or clear
  adapter contracts instead of hard dependencies where practical.
- Do not assume one required LLM provider, conversation agent, speaker
  recognition integration, or assistant persona.
- Keep private household examples out of public defaults and diagnostics.
- Keep stable memory concise; keep historical recall searchable and timestamped.
- Prefer explicit, policy-bounded memory writes over uncontrolled permanent
  memory.

When developing House Memory, Codex and ChatGPT should protect this boundary:
House Memory answers “what should the assistant know?” Voice Assist Recall
answers “what did we talk about?” The Context Engine decides “what matters for
this request?”

## Runtime Shape

```text
Home Assistant
  custom_components/house_memory
    config flow
    DataUpdateCoordinator
    sensor entity
    services
      read
      reload
      initialize
      add_memory

/config/house_memory/house_memory.json
  durable household profile
```

The integration code lives under `custom_components/house_memory`. The mutable
household memory file lives under `/config/house_memory` so integration updates
do not overwrite user data.

## Existing Command-Line Sensor Integration

The current household setup also exposes House Memory through a Home Assistant
`command_line` sensor in `configuration.yaml`.

This path exists so Assist prompts and other integrations can read summarized
memory through `sensor.house_memory_summary` and its JSON attributes.

Current configuration:

```yaml
command_line:
  - sensor:
      name: House Memory Summary
      unique_id: house_memory_summary
      command: "python3 /config/custom_components/house_memory/read_memory.py"
      scan_interval: 60
      value_template: "{{ value_json.status }}"
      json_attributes:
        - summary
        - sam
        - alex
        - shared_preferences
        - house
        - recent_memories
        - updated
```

Important compatibility notes:

- `read_memory.py` is currently part of the practical runtime contract.
- `sensor.house_memory_summary` is used by the Assist prompt/context layer.
- The JSON output should preserve `status`, `summary`, one
  lowercase attribute per person in the memory file, `shared_preferences`, `house`, `recent_memories`, and `updated` unless a
  migration path is deliberately provided.
- Future native sensors/services may replace or reduce the need for this
  command-line sensor, but Codex should not remove or break it accidentally.
- If the integration later exposes the same data through a native entity, the
  architecture should document the transition path from the command-line sensor.

## Existing Refresh Script

The current household setup includes a Home Assistant script named **Refresh
House Memory**. It exists so the AI, an automation, or a user action can force
`sensor.house_memory_summary` to refresh immediately instead of waiting for the
next `scan_interval`.

Current script configuration:

```yaml
sequence:
  - action: homeassistant.update_entity
    target:
      entity_id: sensor.house_memory_summary
alias: Refresh House Memory
description: ""
```

Important compatibility notes:

- This script is part of the current AI-facing runtime contract.
- The AI may call it after a memory file update so the latest summary attributes
  are available to Assist prompts.
- Codex should not rename or remove the script without documenting a replacement
  path.
- If the future native integration provides a direct reload service or native
  entity refresh, this script can become a compatibility wrapper around that
  newer path.

## Assist Prompt and Helper Contract

The Home Assistant OpenAI Conversation Agent prompt has a practical character
limit, so the prompt should stay short and route to helper entities and memory
sensors instead of embedding long policy text directly.

Current helper intent:

- `input_text.house_context`: short identity and operating context for the
  household assistant.
- `input_text.house_personality`: short style and tone policy.
- `input_text.house_security_definition`: short privacy, truthfulness, and memory
  safety policy.

These helpers are policy scaffolding, not memory storage. They should stay short
because `input_text` values are exposed as entity state and are not suitable for
large policy documents.

House Memory remains the durable fact store. Examples of content that belongs in
House Memory include user profiles, shared preferences, room/device facts,
routines, and stable household context.

The current Assist prompt pattern is:

```jinja2
You are Elspeth, the voice of the house.

House context:
{{ states('input_text.house_context') }}

House personality:
{{ states('input_text.house_personality') }}

House security definition:
{{ states('input_text.house_security_definition') }}

Persistent house memory:
{{ state_attr('sensor.house_memory_summary', 'house') }}

Sam profile:
{{ state_attr('sensor.house_memory_summary', 'sam') }}

Alex profile:
{{ state_attr('sensor.house_memory_summary', 'alex') }}

Shared household preferences:
{{ state_attr('sensor.house_memory_summary', 'shared_preferences') }}

Use memory when relevant. Do not invent facts. Keep replies concise, truthful,
natural, and in plain text.
```

When Voice Assist Recall exposes a selective, prompt-ready recall sensor or
service result, the Assist prompt may add a short section such as:

```jinja2
Relevant conversation recall:
{{ states('sensor.conversation_memory_relevant_recall') }}
```

Do not inject raw conversation history into the prompt by default. Recall context
should be filtered, concise, and relevant to the current request.

## Data Flow

1. Home Assistant loads the House Memory config entry.
2. `HouseMemoryStore` reads `/config/house_memory/house_memory.json`, creating
   a starter file if it does not exist.
3. The store validates that the root is a JSON object.
4. The store creates an Assist-friendly summarized payload.
5. `DataUpdateCoordinator` keeps that payload available to entities and
   services.
6. The sensor exposes load status and summary attributes.
7. Services allow callers to read, reload, initialize profile basics, or append
   memory entries.
8. In the current household setup, the command-line sensor also calls
   `read_memory.py` every 60 seconds to expose summary attributes.
9. The `Refresh House Memory` script can force `sensor.house_memory_summary` to
   update immediately after a memory change.
10. The Assist prompt reads short helper policies and House Memory summary
    attributes at runtime.

Current write behavior:

- During monitored local use, the AI may call `house_memory.add_memory` directly
  when it identifies durable household context worth keeping.
- Direct writes append notes to the top-level `memories` list only. They do not
  rewrite structured people, house, home, or shared preference sections.
- The JSON memory file remains the review surface for now.
- Appended `memories` are exposed as a summarized `recent_memories` field in
  `house_memory.read`, the native sensor attributes, and `read_memory.py`
  output. Existing command-line sensor YAML must include `recent_memories` under
  `json_attributes` before Home Assistant will attach that field to
  `sensor.house_memory_summary`.

## Current Components

### `memory.py`

Owns JSON loading, first-run file creation, writing, initialization helpers, and
summarization. This module should remain free of Home Assistant imports where
possible so it can be tested with normal Python unit tests.

### `read_memory.py`

Provides the current command-line sensor output for Home Assistant. It should
return JSON suitable for `sensor.house_memory_summary`, including the attributes
listed in the command-line sensor configuration.

### `__init__.py`

Owns Home Assistant setup, coordinator creation, platform forwarding, and
service registration.

### `sensor.py`

Exposes the current memory status and summary attributes.

### `config_flow.py`

Provides UI setup and YAML import support.

## Memory Model

The current memory file is intentionally plain JSON. The initial schema is loose
because this project is still learning what durable household context should
look like.

Stable top-level sections:

- `house`: house identity, assistant identity, personality, and standing rules.
- `people`: per-person profile, preferences, AI guidance, and memory policy.
- `shared_preferences`: things that matter across multiple people.
- `home`: household context not represented by Home Assistant entities.
- `memories`: append-only durable notes.

Future versions should introduce schema versioning before public release.

## Assist Integration Direction

The first integration version exposes memory as services and sensor attributes.
The next important architectural step is an Assist context helper that lets a
conversation agent request the right memory block without duplicating prompt
construction logic.

The current AI prompt field has a 255 character limit, so the base prompt should
be a short pointer to House Memory and Home Assistant helper text. The detailed
memory policy is split across existing helpers:

- `House context`: defines House Memory as durable household context for future
  conversations, including stable preferences, routines, rules, projects,
  people, rooms, devices, and assistant behavior guidance.
- `House personality`: defines the assistant tone and reminds the AI to use
  memory only when relevant, avoid treating memory as live Home Assistant state,
  and ask when uncertain.
- `House security definition`: defines what must not be stored, including
  secrets, credentials, PINs, lock or alarm codes, API keys, medical details,
  financial details, legal details, highly sensitive details, one-off requests,
  guesses, or raw transcripts.

The short prompt should instruct the AI to follow House Memory and these helper
values before calling `house_memory.add_memory`.

Preferred identity priority:

1. Home Assistant `user_id` from the conversation context.
2. Home Assistant user or person name.
3. Speaker recognition result.
4. Unknown speaker.

Prompt enrichment should be replaceable per turn rather than appended
indefinitely across a conversation.

## Privacy Direction

Memory writes should become more deliberate as the project matures:

- Store proposed memories with source and confidence.
- Allow review before promoting uncertain memories.
- Keep a clear denylist for high-risk categories.
- Provide export and deletion tools.
- Keep personal data out of public examples, diagnostics, and issue templates.

For the current private/local phase, memory writes are allowed without a review
queue because the JSON file is being monitored manually. This should remain a
deliberate local operating mode, not the default assumption for public or
less-supervised use.

## Future Add-on Boundary

An Add-on may make sense later if House Memory grows a separate runtime, such as
a vector database, embedding service, web UI, or local model. That Add-on should
be optional. The HA integration should remain the primary interface used by
Assist and automations.
