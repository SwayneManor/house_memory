# House Memory

House Memory is a Home Assistant custom integration that gives Assist and other
house AI workflows a durable household profile. It stores context that does not
belong in native Home Assistant entities: people, preferences, routines,
assistant behavior guidance, household rules, shared likes and dislikes, and
long-lived memory notes.

The project is inspired by ChatGPT's memory feature, but scoped to the home. The
goal is for a Home Assistant voice assistant to use this memory when it is
helpful, and to add new memories when a conversation reveals durable context
worth keeping.

## Current Status

This is an early private integration. It currently provides:

- A config-flow based custom integration.
- A `sensor.house_memory_summary` style entity with summarized memory
  attributes.
- A `house_memory.read` service that returns the current summarized payload.
- A `house_memory.reload` service to refresh the memory file.
- A `house_memory.initialize` service to create or update starter house and
  people profile information.
- A `house_memory.add_memory` service to append durable memory notes.
- A `recent_memories` summary field so appended notes can be recalled through
  normal Home Assistant context surfaces.
- A JSON-backed memory store at `/config/house_memory/house_memory.json`.

## Integration, Not Add-on

House Memory is intentionally structured as a Home Assistant integration rather
than an App/Add-on.

Use an integration when the feature needs to live inside Home Assistant as
entities, services, config entries, and Assist-facing context. Use an Add-on
when the feature is a separately supervised service or container with its own
runtime.

House Memory's first useful surfaces are HA-native: services, sensors,
configuration, and future Assist/conversation hooks. If a future version needs a
separate vector database, web UI, or model service, that can become an optional
companion Add-on without changing the core integration decision.

## Installation

### Manual Install

1. Copy the integration directory from this repository into your Home Assistant
   config directory:

   ```text
   custom_components/house_memory -> /config/custom_components/house_memory
   ```

2. Restart Home Assistant.

3. Add the integration from:

   ```text
   Settings -> Devices & services -> Add integration -> House Memory
   ```

4. Keep the default memory path unless you have moved the file:

   ```text
   /config/house_memory/house_memory.json
   ```

The integration creates a starter memory file automatically if it does not
exist. You can then call `house_memory.initialize` to set the house name,
assistant name, and starter people profiles.

### HACS Custom Repository

This repository uses the standard HACS custom integration layout:

```text
custom_components/house_memory/
README.md
hacs.json
```

To install with HACS as a custom repository:

1. In HACS, open the menu and choose custom repositories.
2. Add this repository URL.
3. Select repository type `Integration`.
4. Install House Memory.
5. Restart Home Assistant.
6. Add the integration from Home Assistant settings.

## Services

### `house_memory.read`

Returns the current summarized memory payload. This is useful for debugging and
for AI tooling that can call Home Assistant services with responses.

### `house_memory.reload`

Reloads the JSON memory file and refreshes the summary sensor.

### `house_memory.initialize`

Creates or updates the starter house profile. This is useful for new installs
where `/config/house_memory/house_memory.json` does not exist yet or only has
the default blank profile.

Example service data:

```yaml
house_name: Example House
assistant_name: Elspeth
people: Sam, Alex
```

### `house_memory.add_memory`

Appends a memory item to the top-level `memories` list. Exact duplicate text and
subject pairs are ignored so repeated AI/tool retries do not keep adding the
same durable note.

Example service data:

```yaml
text: Alex prefers concise answers before detailed explanation.
category: communication_preference
subject: Alex
source: assist_conversation
confidence: 0.9
```

## Memory File

The default memory file path is:

```text
/config/house_memory/house_memory.json
```

The file is deliberately outside `custom_components` so HACS upgrades do not
overwrite household data.

Top-level sections currently used:

- `house`: house name, assistant name, personality, and standing rules.
- `people`: named profiles and assistant guidance for each person.
- `shared_preferences`: shared or contrasting household preferences.
- `home`: durable household context that is not already a Home Assistant entity.
- `memories`: appended memory notes from Assist or other automations.

The summarized output includes a `recent_memories` field built from the latest
append-only memory notes. If you use the command-line sensor compatibility path,
include `recent_memories` in `json_attributes`:

```yaml
json_attributes:
  - summary
  - sam
  - alex
  - shared_preferences
  - house
  - recent_memories
  - updated
```

## Example Assist Usage

An Assist-facing conversation agent can call `house_memory.read`, then inject
the relevant summary into its system prompt. A future version of this
integration should provide a first-class prompt/context helper so every
conversation agent does not need to solve this separately.

Recommended prompt behavior:

- Use memory only when relevant to the request.
- Do not pretend memory is Home Assistant state.
- Do not store sensitive details unless explicitly approved.
- Prefer user/person identity from Home Assistant context first, then speaker
  recognition or other signals.

## Development Roadmap

- Add tests for memory parsing, summarization, and service writes.
- Add config options for memory path and summary detail level.
- Add a service to update structured profile fields safely.
- Add an Assist context helper or conversation-agent integration point.
- Add privacy review tooling for newly proposed memories.
- Add release automation and HACS validation.
- Prepare public-safe documentation and screenshots before community release.

## Privacy

House Memory can contain sensitive household context. Review memory entries
before sharing logs, diagnostics, screenshots, or repository contents.

The local `house_memory.json` file is ignored by git in this repository. Use the
example file for documentation and testing.
