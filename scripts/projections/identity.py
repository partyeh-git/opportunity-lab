"""Link nflverse player ids (gsis) to Sleeper ids, and read each player's current NFL team from Sleeper.

Sleeper's directory often leaves gsis_id blank (most 2025-26 rookies and some veterans), so a gsis-only
link silently dropped those players from the site. Links, most trusted first:
  1. a link already in our snapshot;
  2. Sleeper's own gsis_id;
  3. same normalized name + position + birth date (nflverse players.csv vs Sleeper);
  4. same normalized name + position + current team, only when exactly one candidate matches.
A Sleeper id is never given to two players.
"""
from __future__ import annotations

import re
import unicodedata
from pathlib import Path

import pandas as pd

TEAM_FIX = {'LAR': 'LA', 'JAC': 'JAX', 'WSH': 'WAS'}
SUFFIX = re.compile(r'\b(jr|sr|ii|iii|iv|v)\b')


def norm_name(name: str | None) -> str:
    s = unicodedata.normalize('NFKD', name or '').encode('ascii', 'ignore').decode().lower()
    s = SUFFIX.sub('', re.sub(r"[.'\-]", '', s))
    return ' '.join(s.split())


def norm_team(team: str | None) -> str | None:
    return TEAM_FIX.get(team, team) if team else None


def link_sleeper(players: list[dict], sleeper: dict, players_csv: Path | None = None,
                 known: dict[str, str] | None = None) -> dict[str, str]:
    """players: dicts with id (gsis), name, position, team. Returns {gsis id: sleeper id}."""
    links = {k: v for k, v in (known or {}).items() if v}
    taken = set(links.values())
    by_gsis = {v['gsis_id'].strip(): k for k, v in sleeper.items() if (v.get('gsis_id') or '').strip()}
    births = {}
    if players_csv and Path(players_csv).exists():
        pc = pd.read_csv(players_csv, usecols=['gsis_id', 'birth_date'], dtype=str)
        births = dict(zip(pc.gsis_id, pc.birth_date))
    by_name = {}
    for sid, v in sleeper.items():
        if v.get('position') in ('QB', 'RB', 'WR', 'TE') and v.get('full_name'):
            by_name.setdefault((norm_name(v['full_name']), v['position']), []).append(sid)

    def give(pid, sid):
        links[pid] = sid
        taken.add(sid)

    pending = [p for p in players if p['id'] not in links]
    for p in pending:
        sid = by_gsis.get(p['id'])
        if sid and sid not in taken:
            give(p['id'], sid)
    for p in pending:
        if p['id'] in links:
            continue
        cands = [s for s in by_name.get((norm_name(p['name']), p['position']), []) if s not in taken]
        born = births.get(p['id'])
        dated = [s for s in cands if born and sleeper[s].get('birth_date') == born]
        if len(dated) == 1:
            give(p['id'], dated[0])
            continue
        same_team = [s for s in cands if norm_team(sleeper[s].get('team')) == p.get('team')
                     and not (born and sleeper[s].get('birth_date') and sleeper[s]['birth_date'] != born)]
        if len(same_team) == 1:
            give(p['id'], same_team[0])
    return links


def team_change(player_team: str, sleeper_entry: dict | None) -> dict | None:
    """None if Sleeper agrees he is on his last game's team (or Sleeper has no entry); otherwise
    {'team': his current team, or None if he is on no NFL roster}."""
    if not sleeper_entry:
        return None
    now = norm_team(sleeper_entry.get('team'))
    return None if now == player_team else {'team': now}
