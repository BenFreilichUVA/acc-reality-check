# ACC REALITY CHECK

Capstone Project for DS2002 Fall 2026. We pulled Bart Torvik season ratings and broke it up into daily files, as well as ESPN box scores for every game involving an ACC team. We then loaded these into an SQLite database for analysis, and answered six questions using SQL. The database was then published using an API.

## Team
-Ben Freilich
-Thomas Snyder

## Presentation Video

(Link Pasted here)

## API

https://ds2002benf.pythonanywhere.com (interactive docs are available at /docs)

| Route | What it returns |
|---|---|
| /teams | All 18 ACC teams with record, efficiency margin, average opponent Barthag, and our label |
| /teams/{team} | One team's summary and its last five games |
| /games?date=YYYY-MM-DD | Every game in the database on that Eastern date |
| /matchup?a=...&b=... | Both teams' current ratings, the favorite, and the gap between them |
| /leaders?stat=... | ACC players ranked per game by points, rebounds, assists, steals, or blocks |


The API only reads the acc database, the code for the API is main.py in the API folder

## Sources
- **Bart Torvik season ratings bundle**, https://barttorvik.com/timemachine/bundles/2027_team_results_daily.zip, downloaded December 15, 2026. Covers every day from November 1 to December 14. As mentioned in class, Torvik blocks Colab requests, so the file is downloaded in a browser and saved in raw/torvik.
- **ESPN scoreboard and box score API**, https://site.api.espn.com/apis/site/v2/sports/basketball/mens-college-basketball, pulled December 15, 2026 for every date from November 1 to December 14. Raw responses are saved in raw/espn.

Both sources stop at a December 14, 2026 cutoff, so rerunning the notebook gives the same results.

## How to run
1. Open notebooks/Team_Notebook.ipynb in Google Colab.
2. Add a GitHub token with read and write access to this repo as a Colab secret named GITHUB_TOKEN.
3. Choose Runtime, then Restart session and run all.

The notebook clones the repo, reads the raw files, rebuilds acc.db, and pushes new raw files and the database back to GitHub.

## Database tables (acc.db)
| Table | Rows | One row per | Primary key |
|---|---|---|---|
| teams | 167 | team (18 ACC plus every opponent) | team_id |
| team_crosswalk | 333 | team name as it appears in one source | source, source_name |
| ratings | 16,060 | team per Torvik snapshot date | snapshot_date, torvik_team |
| games | 205 | finished game involving an ACC team | game_id |
| team_games | 410 | team per game, with its box score totals | game_id, team_id |
| player_games | 4,460 | player per game | game_id, athlete_id |

## Repo layout
- notebooks/Team_Notebook.ipynb is the full pipeline, the six questions, charts, decision log, and reflection
- acc.db is the database created in our notebook that our answers and API come from
- api/ holds the code for the api, main.py, and requirements.txt for the API
- raw/torvik and raw/espn hold the raw downloads

## Reflection


## Data notes
- California's November 2 win over Adams State is kept in the database. Adams State is not Division I and as such it has no Torvik rating. Because of this, we made the decision to have it left out of the opponent rating averages and the Q6 test.
- One Western Carolina box score is two points short of the official score because a basket was credited to the team rather than a player. We use the official score for points and wins and the box score for shooting and possessions.  One Western Carolina box score is two points short of the official score because a basket was credited to the team rather than an individual player. We use the official score for points and wins and the box score for shooting and possessions.
- Every data change is listed with its row count in the decision log, section 5 of the notebook.
