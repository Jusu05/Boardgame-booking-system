import os
from db import SqlConnection

def get_users_game_count_by_boardgame_id(
        boardgame_id: int,
        user_id: int,
    ) -> list[int] | None:
    conn = SqlConnection(os.getenv("DATABASE_NAME"))
    result = conn.read("""
        SELECT user_games, reserved_user_games
        FROM users_boardgames
        WHERE boardgame_id = ?
              AND user_id = ?;
    """, (boardgame_id, user_id))

    if len(result) > 0:
        return result[0]
    return (1, 0)

def set_negative_user_boardgames_to_zero(user_id: int) -> None:
    conn = SqlConnection(os.getenv("DATABASE_NAME"))
    conn.write("""
        UPDATE users_boardgames
        SET user_games = 0
        WHERE user_id = ?
              AND user_games < 0;
    """, (user_id,))

def delete_users_boardgames_by_boardgame_id(
    user_id: int,
    boardgame_id: int
) -> None:
    conn = SqlConnection(os.getenv("DATABASE_NAME"))
    conn.write(
        "DELETE FROM users_boardgames WHERE boardgame_id = ? AND user_id ?;",
        (boardgame_id, user_id)
    )

def get_user_boardgame_ids(
    user_id: int
) -> set[int]:
    conn = SqlConnection(os.getenv("DATABASE_NAME"))
    result = conn.read(
        "SELECT boardgame_id FROM users_boardgames WHERE user_id = ?;",
        (user_id,)
    )

    if len(result) > 0:
        return {value[0] for value in result}
    return set()
