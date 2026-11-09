-- Written with Claude Code (Claude Opus 5.5) from questions I wanted the app to answer;
-- I checked each query's output against the seed data. - Patrick Manswell
--
-- Courtside queries (SQLite 3).
-- Run after schema.sql and seed.sql:  sqlite3 -header -column courtside.db < db/queries.sql
--
-- Which requirement each query covers:
--   4+ table joins ........ Q1, Q2, Q3
--   GROUP BY with HAVING .. Q4, Q7
--   non-trivial subquery .. Q5 (correlated), Q6 (NOT EXISTS), Q7 (computed value),
--                           Q8 (IN), Q10 (NOT IN)
--   set operation ......... Q8 (EXCEPT), Q9 (INTERSECT), Q3 (UNION ALL)

PRAGMA foreign_keys = ON;


-- Q1. What is the box score for game 20 (Pick and Rollers vs Backdoor Cutters on
--     Oct 29)? One line per player: team, jersey number, name and stats.
--     Joins stat_line, game, roster, team and person (5 tables). The roster join has to
--     match one of the two teams in the game, because a player has a roster row for
--     every season they played.
SELECT t.name                                 AS team,
       r.jersey_number                        AS no,
       p.first_name || ' ' || p.last_name     AS player,
       s.points, s.rebounds, s.assists, s.fouls
FROM stat_line s
JOIN game   g ON g.game_id = s.game_id
JOIN roster r ON r.player_id = s.player_id
             AND r.team_id IN (g.home_team_id, g.away_team_id)
JOIN team   t ON t.team_id = r.team_id
JOIN person p ON p.person_id = s.player_id
WHERE s.game_id = 20
ORDER BY t.team_id = g.away_team_id, s.points DESC;   -- home team first


-- Q2. What Fall 2026 games are still coming up, where are they, and who is the
--     referee? Joins game, team (twice), court, venue, division, season and person.
--     LEFT JOIN on the referee so games without one still show up.
SELECT g.scheduled_at,
       home.name                                         AS home,
       away.name                                         AS away,
       v.name || ', court ' || c.court_number            AS location,
       COALESCE(ref.first_name || ' ' || ref.last_name, '(needs a referee)') AS referee
FROM game g
JOIN team home     ON home.team_id = g.home_team_id
JOIN team away     ON away.team_id = g.away_team_id
JOIN court c       ON c.venue_id = g.venue_id AND c.court_number = g.court_number
JOIN venue v       ON v.venue_id = c.venue_id
JOIN division d    ON d.division_id = home.division_id
JOIN season se     ON se.season_id = d.season_id
LEFT JOIN person ref ON ref.person_id = g.referee_id
WHERE se.name = 'Fall 2026'
  AND g.status = 'scheduled'
ORDER BY g.scheduled_at, v.name, c.court_number;


-- Q3. What are the Fall 2026 standings in each division? Each final game counts once for the home team and
--     once for the away team, so the two sides are stacked with UNION ALL first, then
--     grouped by team. Joins the results with team, division and season.
SELECT d.name                                           AS division,
       t.name                                           AS team,
       SUM(res.won)                                     AS w,
       COUNT(*) - SUM(res.won)                          AS l,
       SUM(res.scored) - SUM(res.allowed)               AS point_diff
FROM (
    SELECT home_team_id AS team_id, home_score AS scored, away_score AS allowed,
           home_score > away_score AS won
    FROM game WHERE status = 'final'
    UNION ALL
    SELECT away_team_id, away_score, home_score,
           away_score > home_score
    FROM game WHERE status = 'final'
) AS res
JOIN team t      ON t.team_id = res.team_id
JOIN division d  ON d.division_id = t.division_id
JOIN season se   ON se.season_id = d.season_id
WHERE se.name = 'Fall 2026'
GROUP BY d.division_id, t.team_id
ORDER BY d.name, w DESC, point_diff DESC;


-- Q4. Which referees worked more than two games in 2026, and how much has the league
--     paid them? Only final games count, since the fee is paid after the game.
SELECT p.first_name || ' ' || p.last_name  AS referee,
       rf.certification_level              AS level,
       COUNT(*)                            AS games,
       COUNT(*) * rf.fee_per_game          AS total_paid
FROM game g
JOIN referee rf ON rf.person_id = g.referee_id
JOIN person p   ON p.person_id = rf.person_id
WHERE g.status = 'final'
  AND g.scheduled_at LIKE '2026-%'
GROUP BY rf.person_id
HAVING COUNT(*) > 2
ORDER BY total_paid DESC;


-- Q5. Who was the high scorer in each final Fall 2026 game? (Ties all show.)
--     Correlated subquery: for each stat line, the inner query finds the top score in
--     that same game, so the answer changes row by row.
SELECT s.game_id,
       g.scheduled_at,
       p.first_name || ' ' || p.last_name  AS player,
       s.points
FROM stat_line s
JOIN game g   ON g.game_id = s.game_id
JOIN person p ON p.person_id = s.player_id
WHERE g.scheduled_at >= (SELECT start_date FROM season WHERE name = 'Fall 2026')
  AND s.points = (SELECT MAX(s2.points)
                  FROM stat_line s2
                  WHERE s2.game_id = s.game_id)
ORDER BY s.game_id;


-- Q6. Which courts are free on Thursday, Nov 12 at 8 PM? This is the question the
--     coordinator used to answer by scrolling a spreadsheet. NOT EXISTS checks the game
--     table for a booking on each court at that time.
SELECT v.name AS venue, c.court_number, c.surface
FROM court c
JOIN venue v ON v.venue_id = c.venue_id
WHERE NOT EXISTS (
    SELECT 1
    FROM game g
    WHERE g.venue_id = c.venue_id
      AND g.court_number = c.court_number
      AND g.scheduled_at = '2026-11-12 20:00'
      AND g.status <> 'cancelled'
)
ORDER BY v.name, c.court_number;


-- Q7. Which Fall 2026 players are scoring above the league average? Compares each
--     player's points per game to the average points per stat line over the whole
--     season (a computed value), and only counts players with at least 2 games.
SELECT p.first_name || ' ' || p.last_name  AS player,
       COUNT(*)                            AS games,
       ROUND(AVG(s.points), 1)             AS ppg
FROM stat_line s
JOIN game g   ON g.game_id = s.game_id
JOIN person p ON p.person_id = s.player_id
WHERE g.scheduled_at >= (SELECT start_date FROM season WHERE name = 'Fall 2026')
GROUP BY s.player_id
HAVING COUNT(*) >= 2
   AND AVG(s.points) > (SELECT AVG(s2.points)
                        FROM stat_line s2
                        JOIN game g2 ON g2.game_id = s2.game_id
                        WHERE g2.scheduled_at >= (SELECT start_date FROM season
                                                  WHERE name = 'Fall 2026'))
ORDER BY ppg DESC;


-- Q8. Which Spring 2026 players didn't come back for Fall 2026? Useful for sending a
--     "we miss you" email. EXCEPT removes everyone on a Fall roster from the Spring list.
SELECT p.person_id, p.first_name, p.last_name, p.email
FROM person p
WHERE p.person_id IN (
    SELECT r.player_id
    FROM roster r
    JOIN team t     ON t.team_id = r.team_id
    JOIN division d ON d.division_id = t.division_id
    JOIN season se  ON se.season_id = d.season_id
    WHERE se.name = 'Spring 2026'
    EXCEPT
    SELECT r.player_id
    FROM roster r
    JOIN team t     ON t.team_id = r.team_id
    JOIN division d ON d.division_id = t.division_id
    JOIN season se  ON se.season_id = d.season_id
    WHERE se.name = 'Fall 2026'
)
ORDER BY p.last_name;


-- Q9. Who is both a player and a referee? The coordinator needs to know so they never
--     assign someone to referee a game their own team is playing in.
SELECT p.person_id, p.first_name, p.last_name
FROM person p
WHERE p.person_id IN (
    SELECT person_id FROM player
    INTERSECT
    SELECT person_id FROM referee
);


-- Q10. Which registered players are not on any Fall 2026 team? These are the people
--      the coordinator still has to place. NOT IN over the Fall rosters.
SELECT p.person_id, p.first_name, p.last_name, pl.skill_rating
FROM player pl
JOIN person p ON p.person_id = pl.person_id
WHERE pl.person_id NOT IN (
    SELECT r.player_id
    FROM roster r
    JOIN team t     ON t.team_id = r.team_id
    JOIN division d ON d.division_id = t.division_id
    JOIN season se  ON se.season_id = d.season_id
    WHERE se.name = 'Fall 2026'
)
ORDER BY p.last_name;
