# AI Usage Documentation

One entry per tool for each area of the project. Saved conversations are in [ai-logs/](../ai-logs/).

## Design (proposal and draft ER diagram)

Anthropic. (2026). Claude (Opus 5.5) [Large language model]. https://claude.ai

- **Area:** domain choice, draft ER diagram, README proposal
- **Tool and version:** Claude via the Claudian plugin for Obsidian, October 2026
- **Model:** Claude Opus 5.5
- **MCP or plugin tools:** none
- **Context provided:** the project requirements; log in `ai-logs/claude-design.md`
- **What it produced and what I used:** asked questions that helped me pick the domain and design choices; wrote the PlantUML and README draft from my decisions, which I reviewed.
- **Why, and what I learned:** to work through the domain quickly; cardinality comes from business rules, and a weak entity depends on its owner.
- **How I verified:** rendered the diagram and checked it against each design requirement.
