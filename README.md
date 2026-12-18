# ACC REALITY CHECK

Capstone Project for DS2002 Fall 2026. We pulled Bart Torvik season ratings and broke it up into daily files, as well as ESPN box scores for every game involving an ACC team. We then loaded these into an SQLite database for analysis, and answered six questions using SQL. The database was then published using an API.

## Team
- Ben Freilich
- Thomas Snyder

## Presentation Video

https://drive.google.com/file/d/1dgVCpIZLMd3zss0IYbXC0xTfTOyyti9T/view?usp=sharing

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
- **Bart Torvik season ratings bundle**, https://barttorvik.com/timemachine/bundles/2027_team_results_daily.zip, downloaded December 15, 2026. Covers every day from November 1 to December 14. As mentioned in class, Torvik blocks Colab requests, so the file is downloaded in a browser and saved in raw/torvik. The bundle is Torvik's daily archive of https://barttorvik.com/2027_team_results.csv, the file named in the assignment, with one copy of it for every day of the season. We checked it against the copies we saved on November 18, 21, 24, and 27, and they matched exactly.
- **ESPN scoreboard and box score API**, https://site.api.espn.com/apis/site/v2/sports/basketball/mens-college-basketball, pulled December 15, 2026 for every date from November 1 to December 14. Raw responses are saved in raw/espn.

Both sources stop at a December 14, 2026 cutoff, so rerunning the notebook gives the same results.

## How to run
1. Open notebooks/Team_Notebook.ipynb in Google Colab.
2. (Optional) Add a GitHub token with read and write access to this repo as a Colab secret named GITHUB_TOKEN.
3. Choose Runtime, then Restart session and run all.

The notebook clones the repo, reads the raw files, rebuilds acc.db, and, if a colab token is set, pushes new raw files and the database back to GitHub.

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
- notebooks/Team_Notebook.ipynb is the full pipeline, the six questions, charts, and the decision log. The reflection is further down in the README
- acc.db is the database created in our notebook that our answers and API come from
- api/ holds the code for the api, main.py, and requirements.txt for the API
- raw/torvik and raw/espn hold the raw downloads

## Reflection
### 1. The Crosswalk
Eleven of the ESPN names did not match the Torvik name after the automatic pass. The automatic pass lowercased everything, and treated State and St. the same. Ten of the mistakes were fixed by hand by comparing the ESPN name to the Torvik file manually, such as Miami to Miami FL, NC State to N.C. State, Ole Miss to Mississippi, etc. The eleventh team was a special case that did not have a Torvik rating at all, Adams State. It is not a Division I school. We left it in the database since an ACC team played against it, however there was no Torvik rating able to be assigned to it, which was dealt with in a few of the SQL questions. Two of the names that did not automatically match up were ACC schools themselves, Miami and NC State. If either of these had not been fixed to match, they would not have been labeled as an ACC team and they would have been dropped out of the questions built off of the SQL database. The tables would have shown 16 teams instead of the actual 18 that there are. Every other ACC team that played them would have had the game counted with no opponent rating, since the Torvik rating for the team would not apply if they remained unmatched. This would have specifically hurt the Q2 and Q6 results. The main risk of the crosswalk is that the errors do not alert the user, they quietly drop instead. The crosswalk cell specifically stops the notebook if any name is unmatched or if the ACC count is anything besides 18, and it also cross-checks the ACC list against ESPN's conference ID. By doing this, we ensure all ACC teams are accounted for and careless mistakes were avoided.

### 2. Pipeline Decision
The decision we chose that could have been done differently was how we matched each game to a Torvik rating in Question 6. We assigned each game its Eastern date using ESPN's UTC start time, and then used the Torvik snapshot that came right before that date. We chose to do it this way because a snapshot dated on a given day already includes that day's games, which we confirmed with the manual check on the Virginia data on the November 3rd game. We could have instead used the snapshot from the same day as the game, or just kept ESPN's UTC dates. After going back and testing both of these methods, the share of games the favorite won changed under each method. With the method we chose the favorite won 169 out of 203 games (83.3%). With the same-day snapshot, this raised to 176 out of 204 games (86.3%). With the UTC dates, it raised to 172 out of 203 (84.7%). Both of these numbers are too high because the rating had already adjusted based on the game it was predicting. The UTC version was the less noticeable version of the change since 130 out of 205 games started late enough in the day that they were already the next day in UTC. For those games, the day before the UTC date was the actual game day itself. Neither mistake would have directly caused an error, however both would have made the Torvik ratings look more accurate than they actually are.

### 3. Trust
Right now the pipeline would not directly break and raise an error, it would quietly become less accurate and helpful. Because of the cutoff implemented, the results should be the exact same every single time, and no new teams or data should enter the database. If the cutoff were to be taken away, the first problem would be the Torvik data. Torvik blocks requests from Colab, so we instead downloaded it manually by hand. Without someone actively updating the Torvik data, the ratings will stop updating and Q1's game counts will no longer match Torvik's records. Accuracy of the predictions by rating will likely fall as well. Additionally, eventually the crosswalk will fail. Any time an ACC team plays an opponent that has not been seen so far, the ESPN name may not match the Torvik name. We would find out if an error like this occurred because the crosswalk cell would stop the run and print the name that failed. The fix would be to add another line to the hand fixes to match the new team that did not meet the automatic pass. To catch the quieter problems that would not raise an error we would want the morning run to give results such as how many games were loaded and if the game counts match Torvik's records as well as what date the snapshot was from. This would help make sure that if something does break or if something is out of date the user is updated instead of the analysis being wrong.

### 4. Our Numbers and Torvik's
The biggest gap between our numbers and Torvik's came in the difference between Syracuse and Louisville's raw versus adjusted margins. Our calculation shows the common error in sports statistics, favoring teams that dominated versus weaker competition. By the raw margin we calculated, Louisville's efficiency margin was only +10.9. Louisville however, had a few incredibly impressive wins early in their season that showed up as less dominant wins, but were actually more impressive. These wins included a buzzer-beater win against a highly ranked St. John's team on a neutral court, which helped Torvik's adjusted efficiency number reach +23.5, a difference of -12.6. Another example of this on the opposite side is shown by Syracuse dominating an easier schedule. Their raw efficiency metric calculated by us is +21.9. Torvik's number adjusted for opponent strength however is only +13.6, far weaker than the original metric. Torvik's numbers are the ones that should be trusted. They allow for a more accurate analysis of a team's true strength. Opponent strength is far more indicative of a team's true abilities versus beating up on weaker opponents, especially for ACC teams as the level of competition is far harder within conference play. 

### 5. Teamwork
We divided the teamwork almost as evenly as possible with both of us picking up some slack when the other was swamped with travel or other finals. Ben started off the project while Tommy was finishing up a very big exam and paper, then we worked at an even pace through the rest of finals season. Tommy finished tying up loose ends on the project and editing the video and files while Ben was dealing with wisdom teeth removal at home. With another week, we would look to find a workaround to automatically downloading the Torvik data. If we could do that, the notebook could continue to run past our cutoff instead of needing someone to manually download the data to keep it up to date.
Tommy: I once again enjoyed working with Ben and was incredibly impressed with his technical ability. I got stuck on a few problems and turned to his code to jog my memory of what to do. 
Ben: I enjoyed working with Tommy on this project just as I did with the last one. He was a dependable teammate and was more than willing to accommodate getting things done earlier so I could rest after my procedure, which really meant a lot to me. He handily took care of the ESPN data extraction and transformation, which was something I had struggled with.
If we had one more week to work on the project, I think breaking down the workload that each of us did and really going through it together would be incredibly beneficial. Breaking it up and spending our time wisely on specific parts was very helpful, but going in depth in to each part would probably make us even better technically.

## Data notes
- California's November 2 win over Adams State is kept in the database. Adams State is not Division I and as such it has no Torvik rating. Because of this, we made the decision to have it left out of the opponent rating averages and the Q6 test.
- One Western Carolina box score is two points short of the official score because a basket was credited to the team rather than an individual player. We use the official score for points and wins and the box score for shooting and possessions.
- Every data change is listed with its row count in the decision log, section 5 of the notebook.
