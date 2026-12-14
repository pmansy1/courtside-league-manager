# AI Usage Documentation

One entry per tool for each area of the project. Saved conversations are in [ai-logs/](../ai-logs/).

## Design (proposal and draft ER diagram)

Anthropic. (2026). Claude (Opus 5.5) [Large language model]. https://claude.ai

- **Area:** domain choice, draft ER diagram, README proposal
- **Tool and version:** Claude via the Claudian plugin for Obsidian, October 2026
- **Model:** Claude Opus 5.5
- **MCP or plugin tools:** none
- **Context provided:** the project requirements; the log was not saved (see [ai-logs/README.md](../ai-logs/README.md))
- **What it produced and what I used:** asked questions that helped me pick the domain and design choices; wrote the PlantUML and README draft from my decisions, which I reviewed.
- **Why, and what I learned:** to work through the domain quickly; cardinality comes from business rules, and a weak entity depends on its owner.
- **How I verified:** rendered the diagram and checked it against each design requirement.

## Final design, SQL and documentation

Anthropic. (2026). Claude Code (Opus 5.5) [AI coding agent]. https://claude.com/claude-code

- **Area:** final ER diagram, `docs/design.md`, `db/*.sql`, README, `docs/technical.md`
- **Tool and version:** Claude Code (terminal), November 2026
- **Model:** Claude Opus 5.5
- **MCP or plugin tools:** Moodle and TickTick MCP servers (to read the assignment and my task list)
- **Context provided:** the assignment and my repository; the log was not saved (see [ai-logs/README.md](../ai-logs/README.md))
- **What it produced and what I used:** drafted the design document (glossary, tables, dependencies, BCNF), the schema, seed data, queries and documentation. TODO: what I changed.
- **Why, and what I learned:** TODO
- **How I verified:** ran schema.sql, seed.sql and queries.sql on a fresh database myself and checked the results (e.g. standings, free courts); bad data is rejected by the constraints; worked through the closure of game's key {venue_id, court_number, scheduled_at} step by step with Claude's guidance.

## Application code, interface and MongoDB

Anthropic. (2026). Claude Code (Opus 5.5) [AI coding agent]. https://claude.com/claude-code

- **Area:** the Flask application (`app/`), its tests (`tests/`), `requirements.txt`, and the README and technical guide updates for the switch from Spring Boot to Flask
- **Tool and version:** Claude Code in the Claude desktop app, December 2026
- **Model:** Claude Opus 5.5
- **MCP or plugin tools:** Moodle MCP server (to read the project instructions); the app's built-in browser (to click through the pages)
- **Context provided:** the project instructions, my schema, seed data and design docs, and my decision to switch to Flask; log in `ai-logs/claude-code-app.md`
- **What it produced and what I used:** the application factory, the SQL repositories, the service layer (validation, the player transaction, delete rules, MongoDB sync), the page templates and stylesheet, and pytest tests. TODO: what I changed.
- **Why, and what I learned:** TODO
- **How I verified:** ran the test suite (32 tests, including the transaction rollback and the MongoDB sync on game delete) and used every form in the browser with valid and invalid input. TODO: add what I checked myself.
