import os
from datetime import datetime
from datatypes import Boardgame
from db import SqlConnection

def insert_reservation(
    user_id: int,
    boardgame_id: int,
    start: datetime,
    end: datetime
) -> None:
    conn = SqlConnection(os.getenv("DATABASE_NAME"))
    game_owner = conn.read("""
        SELECT user_games, reserved_user_games, user_id, boardgame_id
        FROM users_boardgames
        WHERE user_games - reserved_user_games > 0
          AND boardgame_id = ?
        ORDER BY user_id ASC
        LIMIT 1;
    """, (boardgame_id,))

    if not game_owner:
        return

    conn.write("""
        UPDATE users_boardgames
        SET user_games = ? - 1, reserved_user_games = ? + 1
        WHERE user_id = ?
              AND boardgame_id = ?
    """, game_owner[0])

    conn.write("""
        INSERT INTO reservation 
            (start_time, end_time, reserver, game_owner, boardgame_id) 
        VALUES
            (?,?,?,?,?);
    """, (start, end, user_id, game_owner[0][2], boardgame_id))

def has_user_reserved_boardgame(user_id: int, boardgame_id: int) -> bool:
    conn = SqlConnection(os.getenv("DATABASE_NAME"))
    date = datetime.today()
    reserved = conn.read("""
        SELECT 1
        FROM reservation
        WHERE reserver = ?
            AND boardgame_id = ?
            AND ? BETWEEN start_time AND end_time
    """, (user_id, boardgame_id, date))

    if reserved:
        return True
    return False

def can_be_reserved(boardgame_id: int, start: datetime, end: datetime) -> bool:
    conn = SqlConnection(os.getenv("DATABASE_NAME"))
    can_reserved = conn.read("""
        SELECT NOT EXISTS (
            SELECT 1
            FROM reservation
            WHERE boardgame_id = ?
            AND NOT (
                end_time <= ?
                OR start_time >= ?
            )
        );
    """, (boardgame_id, start, end))
    return bool(can_reserved[0][0])

def get_boardgame_names_with_user_has_active_reservation(
    user_id: int,
    page_num: int
) -> list[str] | None:
    conn = SqlConnection(os.getenv("DATABASE_NAME"))
    date = datetime.today()
    reservations = conn.read("""
        SELECT b.name
        FROM reservation r
        LEFT JOIN boardgames b ON b.id = r.boardgame_id
        WHERE ? BETWEEN r.start_time AND r.end_time
            AND r.reserver = ?
        LIMIT ?
        OFFSET ?;
    """,
    (
        date,
        user_id,
        int(os.getenv("PAGE_SIZE")),
        page_num * int(os.getenv("PAGE_SIZE"))
    ))

    if len(reservations) == 0:
        return None
    return [name[0] for name in reservations]

def set_boardgame_returned(boardgame: Boardgame, user_id: int) -> None:
    conn = SqlConnection(os.getenv("DATABASE_NAME"))
    date = datetime.today()
    conn.write("""
        UPDATE reservation
        SET end_time = ?
        WHERE id = (
            SELECT id
            FROM reservation
            WHERE boardgame_id = ?
            AND reserver = ?
            ORDER BY id DESC
            LIMIT 1
        )
    """, (date, boardgame.id, user_id))

    conn.write("""
        UPDATE users_boardgames
        SET reserved_user_games = reserved_user_games - 1,
            user_games = user_games + 1
        WHERE boardgame_id = ?
              AND user_id = (SELECT game_owner
                             FROM reservation
                             WHERE boardgame_id = ?
                                   AND reserver = ?)
    """, (boardgame.id, boardgame.id, user_id))

def get_number_of_user_reservations(user_id: int) -> int:
    conn = SqlConnection(os.getenv("DATABASE_NAME"))
    date = datetime.today()
    n = conn.read("""
        SELECT COUNT(*)
        FROM reservation
        WHERE reserver = ?
          AND ? BETWEEN start_time AND end_time
    """, (user_id, date))
    return n[0][0]
