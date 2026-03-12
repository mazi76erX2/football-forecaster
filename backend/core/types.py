"""Shared type definitions."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from typing import TypeAlias


class MatchStatus(StrEnum):
    SCHEDULED = "scheduled"
    LIVE = "live"
    FINISHED = "finished"
    POSTPONED = "postponed"
    CANCELLED = "cancelled"


class PredictionOutcome(StrEnum):
    HOME_WIN = "home_win"
    DRAW = "draw"
    AWAY_WIN = "away_win"


@dataclass(frozen=True, slots=True)
class ScoreData:
    home: int
    away: int


@dataclass(frozen=True, slots=True)
class MatchFixture:
    external_id: int
    home_team_external_id: int
    away_team_external_id: int
    kickoff: datetime
    venue: str
    status: MatchStatus
    score: ScoreData | None = None


@dataclass(frozen=True, slots=True)
class TeamData:
    external_id: int
    name: str
    short_name: str
    logo_url: str
    venue: str


@dataclass(frozen=True, slots=True)
class PlayerData:
    external_id: int
    name: str
    team_external_id: int
    position: str
    photo_url: str
    nationality: str


@dataclass(frozen=True, slots=True)
class StandingRow:
    team_external_id: int
    played: int
    won: int
    drawn: int
    lost: int
    goals_for: int
    goals_against: int
    points: int
    form: str


JsonDict: TypeAlias = dict[str, object]
