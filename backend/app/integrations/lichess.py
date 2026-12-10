import json
import logging
from typing import Any, Dict, List

import httpx

logger = logging.getLogger(__name__)


class LichessIntegration:
    def __init__(self):
        self.base_url = "https://lichess.org/api"

    async def fetch_recent_games(self, username: str, max_games: int = 5) -> List[Dict[str, Any]]:
        """Fetch recent Lichess games including [%clk] timestamps and opening tags."""
        clean_user = username.strip()
        if not clean_user:
            return []

        headers = {
            "Accept": "application/x-ndjson",
            "User-Agent": "CoachMateAI/1.0",
        }
        url = (
            f"{self.base_url}/games/user/{clean_user}"
            f"?max={max(1, min(20, max_games))}&pgnInJson=true&clocks=true&opening=true"
        )
        try:
            async with httpx.AsyncClient(follow_redirects=True) as client:
                response = await client.get(url, headers=headers, timeout=20.0)
                if response.status_code == 404:
                    raise ValueError(f"Lichess user '{clean_user}' was not found.")
                response.raise_for_status()
                games: List[Dict[str, Any]] = []
                for line in response.text.strip().splitlines():
                    if line.strip():
                        games.append(json.loads(line))
                return games
        except ValueError:
            raise
        except Exception as exc:
            logger.error(f"Error fetching from Lichess for {clean_user}: {exc}")
            raise ValueError(f"Could not fetch Lichess games for '{clean_user}': {exc}")


lichess_client = LichessIntegration()
