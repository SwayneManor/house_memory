# Decisions

This file records architectural decisions so future work with ChatGPT, Codex,
and human contributors has durable context.

## 0001. Package House Memory as an Integration

Date: 2026-06-02

Status: Accepted

Decision:

House Memory will be developed first as a Home Assistant custom integration
under `custom_components/house_memory`, not as an App/Add-on.

Reasoning:

- The primary surfaces are Home Assistant-native: config entries, services,
  sensors, and future Assist/conversation context.
- The feature needs to be callable from automations and conversation agents
  inside Home Assistant.
- A separate supervised container would add operational complexity before there
  is a separate runtime to supervise.
- HACS expects custom integration repositories to keep integration files under
  `custom_components/<domain>`.

Consequences:

- Mutable memory data must live outside `custom_components` so updates do not
  overwrite it.
- The integration should avoid unnecessary third-party dependencies.
- A future Add-on can still exist if the project grows a separate memory service,
  vector database, or web UI.

## 0002. Keep Runtime Memory Outside the Integration Directory

Date: 2026-06-02

Status: Accepted

Decision:

The default memory file is `/config/house_memory/house_memory.json`.

Reasoning:

- HACS and manual updates may replace files under `custom_components`.
- Household memory is user data, not integration code.
- Keeping the file in `/config/house_memory` makes backups and human inspection
  straightforward.

Consequences:

- The integration needs a configurable memory path.
- The repository should include an example memory file, not a real household
  profile.
- `.gitignore` should exclude `house_memory.json`.

## 0003. Start With JSON Before Adding a Database

Date: 2026-06-02

Status: Accepted

Decision:

House Memory will use a JSON file for the first usable versions.

Reasoning:

- Users can inspect, edit, back up, and understand JSON.
- The current memory profile is structured and small.
- A database would add migration and corruption-handling concerns before the
  data model has stabilized.

Consequences:

- Writes should be simple and conservative.
- Schema versioning should be added before public release.
- Search and retrieval may eventually require an index, but not yet.

## 0004. Add Memory Through a Service First

Date: 2026-06-02

Status: Accepted

Decision:

The first write path is `house_memory.add_memory`, which appends a note to the
top-level `memories` list.

Reasoning:

- Assist agents and automations can call services.
- Appending notes is safer than letting AI rewrite structured profiles directly.
- The service can capture source, subject, category, and confidence for later
  review.

Consequences:

- Structured profile editing remains a future feature.
- A review/promotion workflow is needed before the system automatically folds
  notes into person or house profiles.

## 0005. Prefer Replaceable Prompt Context

Date: 2026-06-02

Status: Accepted

Decision:

Conversation-agent prompt enrichment should use a replaceable memory/context
block per turn rather than appending memory text repeatedly to an existing
prompt.

Reasoning:

- Append-only prompt enrichment can silently accumulate stale or duplicated
  identity and memory context.
- A replaceable block makes debugging easier.
- Per-turn context selection supports relevance and privacy.

Consequences:

- Future Assist helper code should own the memory block boundaries.
- Conversation agents should request current memory context rather than mutating
  their base prompt permanently.

## 0006. Allow Direct AI Memory Writes During Monitored Local Use

Date: 2026-06-03

Status: Accepted

Decision:

For the current private/local phase, the AI may call `house_memory.add_memory`
without a separate review step when it identifies durable household context
worth keeping.

Reasoning:

- The memory file is human-readable JSON and will be monitored manually.
- Direct service writes make the integration useful immediately.
- The first write path only appends notes to `memories`; it does not let the AI
  rewrite structured people, house, or preference profiles.
- Review and promotion controls remain desirable, but they are not required for
  the initial household testing phase.

Consequences:

- The AI prompt and helper context must define clear rules for what should and
  should not be stored.
- The AI should store concise durable facts, not raw conversation transcripts.
- Sensitive information such as secrets, credentials, PINs, alarm codes,
  medical details, financial details, and legal details must not be stored.
- Future work should add a proposed-memory review workflow before broader or
  less-supervised use.

Testing:

- A manual Home Assistant service call to `house_memory.add_memory` successfully
  appended a memory entry to the JSON memory file.
- Repeated tests showed exact duplicate memory notes can accumulate if the AI or
  user retries the same memory.
- The integration now exposes appended memories through a summarized
  `recent_memories` field and ignores exact duplicate text and subject pairs on
  new writes.

## 0007. Use Home Assistant Helpers for Compact AI Memory Policy

Date: 2026-06-03

Status: Accepted

Decision:

Because the AI prompt field has a 255 character limit, the prompt should act as
a short pointer to Home Assistant helper text. The detailed behavior policy will
be split across existing helpers:

- `House context`
- `House personality`
- `House security definition`

Reasoning:

- The helpers are editable in Home Assistant and already fit the 255 character
  limit.
- Splitting the policy keeps the base prompt short while still giving the AI
  durable instructions about purpose, behavior, and safety boundaries.
- The security helper provides a clear denylist for memory writes.

Consequences:

- The AI context assembly must include these helper values when available.
- The short prompt should instruct the AI to follow House Memory and the helper
  policy before using `house_memory.add_memory`.
- Updates to memory policy can be made in Home Assistant without changing the
  integration code.

Current helper text:

- House context: House Memory stores durable household context for future
  conversations: stable preferences, routines, rules, projects, people, rooms,
  devices, and assistant behavior guidance.
- House personality: Be practical, concise, warm, and honest. Use remembered
  context only when relevant. Do not claim memory is live Home Assistant state.
  Ask when unsure.
- House security definition: Never store secrets, credentials, PINs,
  lock/alarm codes, API keys, medical, financial, legal, highly sensitive
  details, one-off requests, guesses, or raw transcripts.

## 0008. Use Standard HACS Repository Layout

Date: 2026-06-03

Status: Accepted

Decision:

The repository will use the standard HACS custom integration layout with all
runtime integration files under `custom_components/house_memory/`.

Reasoning:

- HACS expects integration repositories to contain one integration directory
  under `custom_components/`.
- All files required for the integration to run should live inside
  `custom_components/house_memory/`.
- The standard layout is clearer than relying on a root-content compatibility
  flag in `hacs.json`.

Consequences:

- Root-level files should be limited to repository documentation, examples,
  HACS metadata, and project metadata.
- Manual install instructions should copy `custom_components/house_memory` into
  `/config/custom_components/house_memory`.
- The manifest version was bumped to `0.2.0` for the HACS packaging change.

## 0009. Create Starter Memory Files for New Installs

Date: 2026-06-03

Status: Accepted

Decision:

House Memory will create a starter `/config/house_memory/house_memory.json`
file automatically when the configured memory file does not exist. It will also
provide a `house_memory.initialize` service for setting house name, assistant
name, and starter people profiles.

Reasoning:

- New HACS installs should not require users to manually copy or author JSON
  before the integration can load.
- The integration must be able to register services before users can add house
  and people information through Home Assistant.
- A starter profile keeps the file human-readable and editable while avoiding a
  first-run setup failure.

Consequences:

- Missing memory files are created with a safe blank schema.
- Invalid JSON still raises an error instead of being overwritten silently.
- People added through `house_memory.initialize` receive blank starter profiles
  with conservative memory policy defaults.
- The manifest version was bumped to `0.2.1` for the new-install setup flow.
