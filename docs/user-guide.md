<!-- Written with Claude Code (Claude Opus 5.5); see docs/ai-usage.md. -->
# User guide

This guide walks through Courtside as the league coordinator and the scorekeeper use it. It covers adding, viewing, editing and deleting each core record (seasons, teams, players and games), the roster links between players and teams, the play-by-play log stored in MongoDB, and the reports.

Set the app up first with the [setup guide](setup.md). The screenshots use the sample data that `flask --app app init-db` loads, so you can follow along step by step. To start over at any point, run that command again.

**Contents**

- [Getting around](#getting-around)
- [Seasons and divisions](#seasons-and-divisions)
- [Players](#players)
- [Teams and rosters](#teams-and-rosters)
- [Games](#games)
- [Play-by-play (MongoDB)](#play-by-play-mongodb)
- [Reports](#reports)
- [What deletes do](#what-deletes-do)

## Getting around

![Home page with league totals](images/home.png)

The menu at the top of every page leads to the four record types (**Seasons**, **Teams**, **Players**, **Games**) and to **Reports**. The home page shows league totals.

Every screen works the same way:

- **A list page** shows all records of one type, with a search box or filters at the top and a button on the right for adding a new one. Click a name to open its detail page.
- **A detail page** shows one record and what is linked to it, with **Edit** and **Delete** buttons on the right.
- **A form** marks required fields with `*`. If something is wrong, the form shows "Please fix the highlighted fields." at the top, puts a message under each field that needs fixing, and keeps everything you typed.
- After a save or a delete, a green message at the top confirms it, and a red one explains anything that was refused.
- Where a record points to another one (a team's division, a game's court), you pick it from a list instead of typing an ID.

## Seasons and divisions

A season (for example, Fall 2026) is split into divisions by skill level, and every team belongs to one division.

![Seasons list](images/seasons-list.png)

- **Find a season:** **Seasons** lists every season with its dates. Type part of a name in the search box and click **Filter**.
- **Add a season:** click **Add season** and fill in the name, start date, end date and team fee. The end date must come after the start date, and no two seasons can share a name. Click **Save season**. After saving, you land on the new season's page so you can add its divisions.
- **View a season:** click its name. The page shows its dates, fee and divisions, with how many teams each division has.
- **Edit a season:** click **Edit** on its page, change the fields and click **Save season**.
- **Delete a season:** click **Delete** and confirm. A season that still has divisions can't be deleted; the message tells you how many to remove first.

![Fall 2026 season with its divisions](images/season-detail.png)

**Divisions** are added and removed from the season's page. Under *Add a division*, enter a name and a skill tier and click **Add division**. Division names must be different within a season. Click **Remove** next to a division to delete it; a division that still has teams can't be removed.

## Players

A player is a person (name, email, birth date, phone numbers) with basketball details: skill rating, height and positions.

![Players list](images/players-list.png)

**Find a player:** **Players** lists everyone by last name. Type part of a first name, last name or email and click **Search**:

![Players filtered by "wal"](images/players-search.png)

**Add a player:** click **Add player** and fill in the form.

- First name, last name, email and date of birth are required. The email must be unique.
- Enter phone numbers one per line. A player can have several.
- Skill rating runs from 1 (beginner) to 10, and height from 48 to 96 inches.
- Tick one or more positions.

![Add player form, filled in](images/player-form.png)

If a field is wrong, the form says which one and keeps the rest of what you typed:

![Add player form with an invalid email](images/player-form-error.png)

Click **Save player**. The player's details are saved to four tables at once (person, player, phone numbers and positions) in one transaction, so if any part fails, nothing is saved.

**View a player:** after saving, or by clicking a name in the list, you see the player's page with every team they have played for:

![Player detail page](images/player-detail.png)

**Edit a player:** click **Edit**, change any field (including adding or removing phone numbers and positions) and click **Save player**.

**Delete a player:** click **Delete** and confirm. A player who is on a team's roster, or who has stats from a game, can't be deleted, and the page says why:

![A player who is on a roster can't be deleted](images/player-delete-blocked.png)

Take them off their team first (see [rosters](#teams-and-rosters)). Players with stats are kept so that game records stay complete.

## Teams and rosters

A team belongs to one division of one season. Players join a team through its **roster**, which also records their jersey number. This is the many-to-many link between players and teams: a player can be on teams in different seasons, and a team has many players.

![Teams list](images/teams-list.png)

- **Find a team:** **Teams** lists every team with its season and division. Search by name, pick a season, or both, and click **Filter**.
- **Add a team:** click **Add team**, enter a name, choose a division from the list (each choice shows its season), add an optional jersey color, and click **Save team**. Two teams in the same division can't share a name.
- **Edit a team:** click **Edit** on its page, change the fields and click **Save team**.
- **Delete a team:** click **Delete** and confirm. A team that has played or is scheduled for games can't be deleted. A team with no games can be, and its roster goes with it.

**Add a player to the roster:** open the team, and under *Add a player to the roster*, choose the player (the list only shows players who aren't already on a team that season, because a player can be on one team per season), type a jersey number (0–99) and click **Add to roster**.

Two players on a team can't share a number. If you pick a number that's taken, the form says so and keeps your choice so you only need to change the number:

![Jersey number already taken](images/roster-error.png)

**Remove a player from the roster:** click **Remove** next to their name. This only removes the link; the player's own record stays.

![Team page with the new player on the roster as number 23](images/team-detail.png)

## Games

A game has a home team, an away team, a court, a date and time, an optional referee, and a status: *scheduled*, *final* or *cancelled*.

![Games list](images/games-list.png)

**Find a game:** **Games** lists every game, newest first. Filter by season, status or both, then click **Filter**. Click a game's date to open it.

**Schedule a game:** click **Schedule game**. Choose the home and away teams, the court and the referee from their lists, pick the date and time, and click **Save game**. The form refuses:

- the same team on both sides, or two teams from different seasons;
- a court that already has a game at that time;
- a team or a referee that already has another game at that time.

**Enter a result:** open the game, click **Edit**, set the status to **Final**, type both scores and click **Save game**. Scores are only entered for final games (leave them blank otherwise), and a tie is rejected, because basketball games can't end in one:

![A tied final score is rejected](images/game-edit-error.png)

Once a game has plays or stat lines recorded, its teams can't be changed, because those plays name players from the two rosters.

**Delete a game:** click **Delete** on its page and confirm. Its stat lines and its whole play-by-play log are deleted with it.

## Play-by-play (MongoDB)

Each game has a play-by-play log, stored in MongoDB rather than SQLite because each kind of event has different fields. It is at the bottom of the game's page, under **Play-by-play (stored in MongoDB)**.

![Game page with two recorded plays](images/game-detail-plays.png)

**Record a play:** under *Record a play*, choose the event type, the half (1 or 2) and the game clock (for example, `18:42`). The fields below change with the event type:

| Event | What you enter |
|---|---|
| Shot | Shooter, points (1, 2 or 3), made or missed, distance in feet |
| Foul | The player who fouled, foul type |
| Substitution | Player coming in, player going out |
| Timeout | The team calling it |

Click **Add play**. Players are listed by team and jersey number. A player who isn't on the home or away team's roster is refused, because the app checks the roster in SQLite before saving to MongoDB.

**View the log:** plays are listed in the order they were entered, each described in one line.

**Remove a play:** click **Remove** next to it.

If MongoDB isn't running, the section says "The play-by-play log is unavailable right now (can't reach MongoDB)." The rest of the app keeps working. Start MongoDB as the [setup guide](setup.md#3-install-and-start-mongodb) shows, then reload the page.

## Reports

**Reports** in the menu lists four reports. Each runs one of the SQL queries from `db/queries.sql`, with filters at the top: change a filter and click **Show**.

![Reports page](images/reports-index.png)

**Division standings:** wins, losses and point differential for each team in a season, by division. Only final games count. After the result entered in the [games](#games) section (Pick and Rollers 58, Glass Cleaners 52), both teams are 3–1:

![Division standings for Fall 2026](images/report-standings.png)

**Scoring leaders:** each player's points per game in a season, for players with at least the minimum number of games.

![Scoring leaders](images/report-scoring-leaders.png)

**Referee workload:** how many final games each referee worked and what they were paid, for referees with at least the minimum number of games. Filter by season or show all seasons.

![Referee workload](images/report-referee-workload.png)

**Free courts:** which courts have no game at a chosen date and time. Cancelled games don't count as taking up a court.

![Free courts at a chosen time](images/report-free-courts.png)

## What deletes do

Courtside never deletes league history by accident. Where a delete would leave other records pointing at nothing, it is either **blocked** with a message saying what to do first, or it **cascades** on purpose to records that mean nothing on their own.

| Deleting | What happens |
|---|---|
| A season | Blocked while it has divisions |
| A division | Blocked while it has teams |
| A team | Blocked while it has games. Otherwise its roster rows are deleted with it. |
| A player | Blocked while on a roster or with game stats. A player who is also a referee keeps their referee record. |
| A game | Its stat lines and its play-by-play log in MongoDB are deleted with it |
| A roster entry or a play | Only that entry is removed |

Every delete asks you to confirm first. The reasons behind each rule are in the [technical guide](technical.md#delete-rules).
