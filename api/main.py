"""
ACC Reality Check API (DS2002 capstone)

This reads only the acc.db created in our jupyter notebook.

GET /teams                  This lists all 18 ACC teams with record, efficiency margin, schedule strength, and a label
GET /teams/{team}           Gives one team's summary and its last five games
GET /games?date=YYYY-MM-DD  Gives us every game in the database on that Eastern date
GET /matchup?a=...&b=...    Gives us two teams' current ratings and which one is favored
GET /leaders?stat=...       Gives ACC players ranked by points, rebounds, assists, steals, or blocks per game
"""
import sqlite3
from datetime import datetime
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query

DB_PATH = Path(__file__).parent / 'acc.db'

app = FastAPI(
    title='ACC Reality Check',
    description='DS2002 capstone. Records, Torvik ratings, and box scores for the 18 ACC teams.',
    version='1.0',
)

# Uses the newest torvik snapshot, cutoff on the 14th. This is needed for anything that uses ratings.
LATEST = '(SELECT MAX(snapshot_date) FROM ratings)'


def query(sql, params=()):
    """Run one query with ? placeholders and return a list of dicts."""
    conn = sqlite3.connect(f'file:{DB_PATH}?mode=ro', uri=True)
    conn.row_factory = sqlite3.Row
    try:
        return [dict(row) for row in conn.execute(sql, params).fetchall()]
    finally:
        conn.close()


def find_team(name, acc_only=False):
    """Looks up a team by its ESPN or Torvik name while ignoring capitalization. Returns a 404 if not found."""
    sql = '''
        SELECT team_id, espn_name, torvik_team, is_acc FROM teams
        WHERE (LOWER(espn_name) = LOWER(?) OR LOWER(torvik_team) = LOWER(?))
    '''
    if acc_only:
        sql += ' AND is_acc = 1'
    rows = query(sql, (name, name))
    if not rows:
        raise HTTPException(status_code=404, detail=f"Team '{name}' not found. Try a name from /teams.")
    return rows[0]


def team_table():
    """This gives us just one row per ACC team with record, efficiency margin, and the average opponent barthag."""
    rows = query(f'''
        WITH latest AS (
            SELECT * FROM ratings WHERE snapshot_date = {LATEST}
        ),
        opp AS (
            -- each game's opponent and that opponent's current barthag
            SELECT tg.team_id, lo.barthag AS opp_barthag
            FROM team_games tg
            JOIN teams o ON o.team_id = tg.opp_id
            LEFT JOIN latest lo ON lo.torvik_team = o.torvik_team
        )
        SELECT t.espn_name AS team,
               SUM(tg.win) AS wins,
               COUNT(*) - SUM(tg.win) AS losses,
               ROUND(AVG(tg.win), 3) AS win_pct,
               ROUND(l.eff_margin, 1) AS eff_margin,
               ROUND(l.barthag, 3) AS barthag,
               (SELECT ROUND(AVG(opp_barthag), 3) FROM opp WHERE opp.team_id = t.team_id) AS avg_opp_barthag
        FROM team_games tg
        JOIN teams t ON t.team_id = tg.team_id
        JOIN latest l ON l.torvik_team = t.torvik_team
        WHERE t.is_acc = 1
        GROUP BY t.team_id
    ''')

    # ranking by record and by margin, similar to what we did with Q1.
    for r in rows:
        r['record'] = f"{r['wins']}-{r['losses']}"
        # rank = 1 + number of teams strictly better, so ties share a rank
        r['record_rank'] = 1 + sum(o['win_pct'] > r['win_pct'] for o in rows)
        r['margin_rank'] = 1 + sum(o['eff_margin'] > r['eff_margin'] for o in rows)
        r['label'] = make_label(r)
    return sorted(rows, key=lambda r: (-r['win_pct'], -r['eff_margin']))


def make_label(r):
    """Our own short description of each team."""
    gap = r['margin_rank'] - r['record_rank']   # If this is positive, it means their record ranks higher than the margin
    if gap >= 5:
        return 'Team\'s record is better than their play'
    if gap <= -5:
        return 'Team\'s performance is better than their record'
    if r['avg_opp_barthag'] is not None and r['avg_opp_barthag'] < 0.5 and r['win_pct'] >= 0.75:
        return 'Team has a good record but a soft schedule'
    return 'Team\'s record matches their play'


@app.get('/')
def home():
    return {'message': 'ACC Reality Check API. See /docs for every route.',
            'ratings_snapshot': query(f'SELECT {LATEST} AS d')[0]['d']}


@app.get('/teams')
def teams():
    """All 18 ACC teams with record, efficiency margin, average opponent Barthag, and our label."""
    rows = team_table()
    keep = ['team', 'record', 'win_pct', 'eff_margin', 'avg_opp_barthag', 'record_rank', 'margin_rank', 'label']
    return {'count': len(rows), 'teams': [{k: r[k] for k in keep} for r in rows]}


@app.get('/teams/{team}')
def one_team(team: str):
    """One ACC team's summary and its last five games. An unknown team returns 404."""
    t = find_team(team, acc_only=True)
    summary = next(r for r in team_table() if r['team'] == t['espn_name'])
    last5 = query('''
        SELECT tg.game_date AS date, o.espn_name AS opponent, tg.site,
               tg.pts_for, tg.pts_against, tg.margin,
               CASE WHEN tg.win = 1 THEN 'W' ELSE 'L' END AS result
        FROM team_games tg
        JOIN teams o ON o.team_id = tg.opp_id
        JOIN games g ON g.game_id = tg.game_id
        WHERE tg.team_id = ?
        ORDER BY tg.game_date DESC, g.start_utc DESC
        LIMIT 5
    ''', (t['team_id'],))
    return {'team': summary, 'last_five_games': last5}


@app.get('/games')
def games(date: str = Query(..., description='Eastern date, YYYY-MM-DD')):
    """Every game in the database on that Eastern date, given alongside both teams and the score of the game"""
    try:
        datetime.strptime(date, '%Y-%m-%d')
    except ValueError:
        raise HTTPException(status_code=400, detail='date must look like 2026-12-05')
    rows = query('''
        SELECT g.game_id, g.game_date AS date, g.start_et,
               a.espn_name AS away_team, g.away_pts,
               h.espn_name AS home_team, g.home_pts,
               g.neutral_site
        FROM games g
        JOIN teams h ON h.team_id = g.home_id
        JOIN teams a ON a.team_id = g.away_id
        WHERE g.game_date = ?
        ORDER BY g.start_utc
    ''', (date,))
    for r in rows:
        r['neutral_site'] = bool(r['neutral_site'])
    return {'date': date, 'count': len(rows), 'games': rows}


@app.get('/matchup')
def matchup(a: str = Query(..., description='first team, e.g. Virginia'),
            b: str = Query(..., description='second team, e.g. Duke')):
    """Both teams' current ratings, the favorite based on higher barthag, and the gap in efficiency margin."""
    ta, tb = find_team(a), find_team(b)
    if ta['team_id'] == tb['team_id']:
        raise HTTPException(status_code=400, detail='the request needs two different teams')

    sides = []
    for t in (ta, tb):
        rating = query(f'''
            SELECT snapshot_date, record, ROUND(adjoe, 1) AS adjoe, ROUND(adjde, 1) AS adjde,
                   ROUND(eff_margin, 1) AS eff_margin, ROUND(barthag, 3) AS barthag, barthag_rank
            FROM ratings WHERE torvik_team = ? AND snapshot_date = {LATEST}
        ''', (t['torvik_team'],))
        if not rating:
            raise HTTPException(status_code=404, detail=f"{t['espn_name']} has no Torvik rating")
        sides.append({'team': t['espn_name'], **rating[0]})

    fav, dog = sorted(sides, key=lambda s: -s['barthag'])
    return {
        'snapshot_date': sides[0]['snapshot_date'],
        'a': sides[0],
        'b': sides[1],
        'favorite': fav['team'],
        'barthag_gap': round(fav['barthag'] - dog['barthag'], 3),
        'eff_margin_gap': round(fav['eff_margin'] - dog['eff_margin'], 1),
    }


# allowed stats and the column each one reads. Column names cannot be ? placeholders,
# so the user's value is only ever used to look up this dict, it is never pasted into the SQL.
STATS = {'points': 'pts', 'rebounds': 'reb', 'assists': 'ast', 'steals': 'stl', 'blocks': 'blk'}


@app.get('/leaders')
def leaders(stat: str = Query(..., description='points, rebounds, assists, steals, or blocks'),
            limit: int = Query(10, ge=1, le=50),
            min_games: int = Query(5, ge=1)):
    """ACC players ranked by a stat per game. Any other stat returns 400."""
    if stat not in STATS:
        raise HTTPException(status_code=400,
                            detail=f"stat must be one of {', '.join(STATS)}")
    col = STATS[stat]
    rows = query(f'''
        SELECT p.player, t.espn_name AS team,
               COUNT(*) AS games,
               ROUND(1.0 * SUM(p.{col}) / COUNT(*), 1) AS per_game,
               SUM(p.{col}) AS total
        FROM player_games p
        JOIN teams t ON t.team_id = p.team_id
        WHERE t.is_acc = 1
        GROUP BY p.athlete_id
        HAVING COUNT(*) >= ?
        ORDER BY per_game DESC, total DESC
        LIMIT ?
    ''', (min_games, limit))
    return {'stat': stat, 'per_game': True, 'min_games': min_games, 'players': rows}