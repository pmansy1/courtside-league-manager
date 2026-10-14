# AI Usage Documentation

One entry per tool for each area of the project. Saved conversations are in [ai-logs/](../ai-logs/).

## Design (ER diagram and proposal)

Anthropic. (2026). Claude (Opus 5.5) [Large language model]. https://claude.ai

- **Area:** domain choice, draft ER diagram (`design/er.puml`), README proposal
- **Tool and version:** Claude via the Claudian plugin for Obsidian, October 2026
- **Model:** Claude Opus 5.5
- **MCP or plugin tools:** none
- **Context provided:** the project requirements; prompts and replies in `ai-logs/claude-design.md`
- **What it produced and what I used:** it asked me questions that narrowed my domain to an adult rec basketball league, flagged design choices (a Person supertype, whether teams persist across seasons, whether players can be on more than one team, how referees are assigned), and pointed out that "one team only" conflicts with new teams each season. I made each decision; it wrote the PlantUML and the README draft, which I reviewed.
- **Why, and what I learned:** to work through the domain quickly; I learned that cardinality comes from the business rule ("one team per season"), not from what seems typical, and how a weak entity (Court) depends on its owner (Venue).
- **How I verified:** rendered the diagram and checked each requirement (8+ entities, weak entity, subtype, composite and plural attributes, M:N with attributes, min/max cardinality at both ends) against the assignment.
