<!-- Written with Claude Code (Claude Opus 5.5) from my answers. -->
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
- **What it produced and what I used:** drafted the design document (glossary, tables, dependencies, BCNF), the schema, seed data, queries and documentation. My first design only had players. I added referees so Person could be a supertype with two subtypes, Player and Referee. I also chose to split the league into seasons, so teams and standings belong to a season instead of running forever. I reviewed everything Claude wrote against those decisions before using it.
- **Why, and what I learned:** to get it done faster, and because I was taking Professor Kousen's AI Integration course at the same time. I wanted to use what I was learning there, like Claude Code with MCP servers (Moodle and TickTick), on a real project of my own. From the design work I learned BCNF and closure: how to compute the closure of a set of attributes to show it's a candidate key, and how that tells you whether a table is in BCNF.
- **How I verified:** ran schema.sql, seed.sql and queries.sql on a fresh database myself and checked the results (e.g. standings, free courts); bad data is rejected by the constraints; worked through the closure of game's key {venue_id, court_number, scheduled_at} step by step with Claude's guidance.

## Application code, interface and MongoDB

Anthropic. (2026). Claude Code (Opus 5.5) [AI coding agent]. https://claude.com/claude-code

- **Area:** the Flask application (`app/`), its tests (`tests/`), `requirements.txt`, and the README and technical guide updates for the switch from Spring Boot to Flask
- **Tool and version:** Claude Code in the Claude desktop app, December 2026
- **Model:** Claude Opus 5.5
- **MCP or plugin tools:** Moodle MCP server (to read the project instructions); the app's built-in browser (to click through the pages)
- **Context provided:** the project instructions, my schema, seed data and design docs, and my decision to switch to Flask; log in `ai-logs/claude-code-app.md`
- **What it produced and what I used:** the application factory, the SQL repositories, the service layer (validation, the player transaction, delete rules, MongoDB sync), the page templates and stylesheet, and pytest tests. The design was first planned for Java and Spring Boot. When I switched to a new laptop, it didn't have Maven or Gradle set up, so I switched to Python and Flask. The schema, seed data and queries were plain SQL files, so none of them had to change. For the app itself, I mostly made the decisions (which deletes are blocked and which cascade, which reports to build, what each play-by-play event records) and Claude wrote the code.
- **Why, and what I learned:** the deadline was close, the app had to run on the grading machine with only Git, Python and Java installed, and I wanted to keep practicing the Claude Code workflow from the AI Integration course. From building it I learned how parameterized queries prevent SQL injection, how a transaction rolls back across four tables when one insert fails, when to use ON DELETE RESTRICT and when to use CASCADE, why a document store like MongoDB fits data where each event has different fields, and how to keep two stores in sync by linking them on game_id.
- **How I verified:** ran the test suite (77 tests, including the transaction rollback and the MongoDB sync on game delete) and tried every form in the browser with valid and invalid input. On Dec 7 I rehearsed the whole demo: I created a player, hit the jersey-number error, added plays and checked them in `mongosh`, entered a tied score, and watched the standings change. I ran queries in `sqlite3` to confirm what the app had saved, such as Jordan Ellis's rows and the roster, and ran EXPLAIN QUERY PLAN to see the index being used. Then I gave the live demo in class on Dec 8.
