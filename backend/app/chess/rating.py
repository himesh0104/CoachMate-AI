def calculate_elo(player_rating: int, opponent_rating: int, result: float, k_factor: int = 32) -> int:
    """
    Calculates the new Elo rating for a player.
    result: 1 for win, 0 for loss, 0.5 for draw
    """
    expected_score = 1 / (1 + 10 ** ((opponent_rating - player_rating) / 400))
    rating_change = k_factor * (result - expected_score)
    return int(player_rating + rating_change)
