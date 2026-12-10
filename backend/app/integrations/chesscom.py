import logging
from typing import Any, Dict, List

import httpx

logger = logging.getLogger(__name__)


class ChessComIntegration:
    def __init__(self):
        self.base_url = "https://api.chess.com/pub"

    async def fetch_recent_games(self, username: str, max_games: int = 5) -> List[Dict[str, Any]]:
        """Fetch recent Chess.com games from the user's latest monthly archive."""
        clean_user = username.strip().lower()
        if not clean_user:
            return []

        headers = {"User-Agent": "CoachMateAI/1.0 (https://github.com/coachmate-ai)"}
        try:
            async with httpx.AsyncClient(follow_redirects=True) as client:
                arch_res = await client.get(
                    f"{self.base_url}/player/{clean_user}/games/archives",
                    headers=headers,
                    timeout=15.0,
                )
                if arch_res.status_code == 404:
                    raise ValueError(f"Chess.com user '{clean_user}' was not found.")
                arch_res.raise_for_status()
                archives = arch_res.json().get("archives", [])
                if not archives:
                    return []

                collected: List[Dict[str, Any]] = []
                # Walk backwards from newest monthly archive until we have max_games
                for archive_url in reversed(archives):
                    month_res = await client.get(archive_url, headers=headers, timeout=20.0)
                    month_res.raise_for_status()
                    month_games = month_res.json().get("games", [])
                    for g in reversed(month_games):
                        if g.get("pgn"):
                            collected.append(g)
                            if len(collected) >= max_games:
                                return collected
                return collected
        except ValueError:
            raise
        except Exception as exc:
            logger.error(f"Error fetching Chess.com games for {clean_user}: {exc}")
            raise ValueError(f"Could not fetch Chess.com games for '{clean_user}': {exc}")


chesscom_client = ChessComIntegration()
