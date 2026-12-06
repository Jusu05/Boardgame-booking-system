import os
import sqlite3
from datatypes import Boardgame, DatabaseError
from db import SqlConnection

def insert_boardgame(boardgame_name: str, user_id: int) -> None:
    conn = SqlConnection(os.getenv("DATABASE_NAME"))
    if len(boardgame_name) > 100:
        raise ValueError("Boardgame's name is longer than 100 character")
    try:
        conn.write(
            "INSERT INTO boardgames (name) VALUES (?);",
             (boardgame_name,)
        )
        conn.write("""
            INSERT INTO users_boardgames (user_id, boardgame_id, user_games)
            SELECT ?, b.id, 0
            FROM boardgames b
            WHERE b.name = ?
        """, (user_id, boardgame_name))

        id = conn.read("SELECT id FROM boardgames where name = ?;", (boardgame_name))[0][0]

    except sqlite3.Error as e:
        raise DatabaseError from e

    return id

def update_boardgame(
    boardgame: Boardgame,
    user_id: int,
    users_games: int = None
) -> None:
    conn = SqlConnection(os.getenv("DATABASE_NAME"))
    if not boardgame.category_id:
        raise ValueError("Boardgame does not have category")
    if len(boardgame.name) > 100:
        raise ValueError("Boardgame's name is longer than 100 character")

    values = (
        boardgame.name,
        boardgame.description,
        boardgame.number_of_players,
        boardgame.duration,
        boardgame.category_id,
        boardgame.id
    )

    conn.write("""
        UPDATE boardgames
        SET name = ?,
            description = ?,
            number_of_players = ?,
            duration = ?,
            category_id = ?
        WHERE id = ?;
    """, values)

    if users_games:
        conn.write("""
            UPDATE users_boardgames
            SET user_games = ?
            WHERE user_id = ? AND boardgame_id = ?
        """, (users_games, user_id, boardgame.id))

def delete_boardgame(boardgame: Boardgame, user_id: int) -> None:
    conn = SqlConnection(os.getenv("DATABASE_NAME"))
    conn.write("DELETE FROM photos WHERE boardgame_id = ?;", (boardgame.id,))
    conn.write(
        "DELETE FROM users_boardgames WHERE boardgame_id = ? AND user_id = ?;",
        (boardgame.id, user_id)
    )
    conn.write("DELETE FROM boardgames WHERE id = ?;", (boardgame.id,))

def get_boardgame_by_name(boardgame_name: str) -> Boardgame | None:
    conn = SqlConnection(os.getenv("DATABASE_NAME"))
    result = conn.read("""
        SELECT
            b.number_of_players,
            b.duration,
            b.id,
            b.description,
            SUM(ub.user_games) AS free_games,
            SUM(ub.reserved_user_games) AS reserved_games,
            c.category,
            CAST(AVG(r.rating) AS INTEGER) AS stars,
            IIF(
                AVG(r.rating) - FLOOR(AVG(r.rating))
                BETWEEN 0.25 AND 0.75, 1, 0
            ) AS half_star,
            COUNT(*) AS number_of_photos
        FROM boardgames b
        LEFT JOIN categories c ON b.category_id = c.id
        LEFT JOIN ratings r ON r.boardgame_id = b.id
        LEFT JOIN users_boardgames ub ON ub.boardgame_id = b.id
        LEFT JOIN photos p ON p.boardgame_id = b.id
        WHERE b.name = ?
        GROUP BY b.id;
    """, (boardgame_name,))

    if len(result) > 0:
        return Boardgame(
            boardgame_name,
            result[0][0],
            result[0][1],
            result[0][2],
            result[0][3],
            result[0][4],
            result[0][5],
            category=result[0][6],
            stars=result[0][7],
            half_star=bool(result[0][8]),
            number_of_photos=result[0][9]
        )
    return None

def get_boardgame_by_id(boardgame_id: int) -> Boardgame | None:
    conn = SqlConnection(os.getenv("DATABASE_NAME"))
    result = conn.read("""
        SELECT
            b.name,
            b.number_of_players,
            b.duration,
            b.id,
            b.description,
            SUM(ub.user_games) AS free_games,
            SUM(ub.reserved_user_games) AS reserved_games,
            c.category,
            CAST(AVG(r.rating) AS INTEGER) AS stars,
            IIF(
                AVG(r.rating) - FLOOR(AVG(r.rating))
                BETWEEN 0.25 AND 0.75, 1, 0
            ) AS half_star,
            COUNT(*) AS number_of_photos
        FROM boardgames b
        LEFT JOIN categories c ON b.category_id = c.id
        LEFT JOIN ratings r ON r.boardgame_id = b.id
        LEFT JOIN users_boardgames ub ON ub.boardgame_id = b.id
        LEFT JOIN photos p ON p.boardgame_id = b.id
        WHERE b.id = ?
        GROUP BY b.id;
    """, (boardgame_id,))

    if len(result) > 0:
        return Boardgame(
            result[0][0],
            result[0][1],
            result[0][2],
            result[0][3],
            result[0][4],
            result[0][5],
            result[0][6],
            category=result[0][7],
            stars=result[0][8],
            half_star=bool(result[0][9]),
            number_of_photos=result[0][10]
        )
    return None

def get_number_of_boardgames() -> int:
    conn = SqlConnection(os.getenv("DATABASE_NAME"))
    n = conn.read("""
        SELECT COUNT(*) FROM (
            SELECT b.id
            FROM boardgames b
            LEFT JOIN users_boardgames ub ON ub.boardgame_id = b.id
            GROUP BY b.id
            HAVING COALESCE(SUM(ub.user_games), 0)
                + COALESCE(SUM(ub.reserved_user_games), 0) > 0
        )
    """)
    return n[0][0]

def get_boardgame_page(page_num: int) -> list[Boardgame] | None:
    conn = SqlConnection(os.getenv("DATABASE_NAME"))
    result = conn.read("""
        SELECT
            b.name,
            b.number_of_players,
            b.duration,
            b.id,
            b.description,
            SUM(ub.user_games) AS free_games,
            SUM(ub.reserved_user_games) AS reserved_games,
            c.category,
            CAST(AVG(r.rating) AS INTEGER),
            IIF(
                AVG(r.rating) - FLOOR(AVG(r.rating))
                       BETWEEN 0.25 AND 0.75, 1, 0
            ) AS half_star
        FROM boardgames b
        LEFT JOIN categories c ON b.category_id = c.id
        LEFT JOIN ratings r ON r.boardgame_id = b.id
        LEFT JOIN users_boardgames ub ON ub.boardgame_id = b.id
        GROUP BY b.id
        HAVING COALESCE(
            SUM(ub.user_games), 0) + COALESCE(SUM(ub.reserved_user_games),
            0
        ) > 0
        LIMIT ?
        OFFSET ?;
    """, (int(os.getenv("PAGE_SIZE")), page_num * int(os.getenv("PAGE_SIZE"))))

    if len(result) > 0:
        return list(map(lambda r: Boardgame(
            r[0], r[1], r[2], r[3], r[4], r[5], r[6],
            category=r[7],
            stars=r[8],
            half_star=bool(r[9])
        ),
        result))
    return None

def get_user_boardgames(user_id: int, page_num: int) -> list[Boardgame] | None:
    conn = SqlConnection(os.getenv("DATABASE_NAME"))
    result = conn.read("""
        SELECT
            b.name,
            b.number_of_players,
            b.duration,
            b.id,
            b.description,
            SUM(ub.user_games) AS free_games,
            SUM(ub.reserved_user_games) AS reserved_games,
            c.category,
            CAST(AVG(r.rating) AS INTEGER) AS stars,
            IIF(
                AVG(r.rating) - FLOOR(AVG(r.rating))
                BETWEEN 0.25 AND 0.75, 1, 0
            ) AS half_star
        FROM boardgames b
        LEFT JOIN categories c ON b.category_id = c.id
        LEFT JOIN ratings r ON r.boardgame_id = b.id
        LEFT JOIN users_boardgames ub ON ub.boardgame_id = b.id
        WHERE ub.user_id = ?
        GROUP BY b.id
        LIMIT ?
        OFFSET ?;
    """, (
        user_id,
        int(os.getenv("PAGE_SIZE")),
        page_num * int(os.getenv("PAGE_SIZE"))
    ))

    if len(result) > 0:
        return list(
            map(lambda r:
                Boardgame(
                    r[0], r[1], r[2], r[3], r[4], r[5], r[6],
                    category=r[7],
                    stars=r[8],
                    half_star=bool(r[9])
                ),
                result))
    return None

def get_number_of_user_boardgames(user_id: int) -> int:
    conn = SqlConnection(os.getenv("DATABASE_NAME"))
    n = conn.read(
        "SELECT COUNT(*) FROM users_boardgames WHERE user_id = ?",
        (user_id,)
    )
    return n[0][0]

def search_boardgames(
    search_word: str,
    longer_duration: int,
    shorter_duration: int,
    category_id: int | None,
    more_players: int,
    less_players: int,
    page_num: int
) -> list[Boardgame] | None:
    conn = SqlConnection(os.getenv("DATABASE_NAME"))
    result = conn.read("""
        SELECT
            b.name,
            b.number_of_players,
            b.duration,
            b.id,
            b.description,
            SUM(ub.user_games) AS free_games,
            SUM(ub.reserved_user_games) AS reserved_games,
            c.category,
            CAST(AVG(r.rating) AS INTEGER) AS stars,
            IIF(
                AVG(r.rating) - FLOOR(AVG(r.rating))
                BETWEEN 0.25 AND 0.75, 1, 0
            ) AS half_star
        FROM boardgames b
        LEFT JOIN categories c ON b.category_id = c.id
        LEFT JOIN ratings r ON r.boardgame_id = b.id
        LEFT JOIN users_boardgames ub ON ub.boardgame_id = b.id
        WHERE b.name LIKE ?
            AND b.number_of_players BETWEEN ? AND ?
            AND b.duration BETWEEN ? AND ?
            AND (b.category_id = ? OR ? IS NULL)
        GROUP BY b.id
        HAVING COALESCE(
            SUM(ub.user_games), 0) + COALESCE(SUM(ub.reserved_user_games), 0
        ) > 0
        LIMIT ?
        OFFSET ?;
    """, (
            f"%{search_word}%",
            more_players,
            less_players,
            longer_duration,
            shorter_duration,
            category_id,
            category_id,
            int(os.getenv("PAGE_SIZE")),
            page_num * int(os.getenv("PAGE_SIZE")),
        )
    )

    if len(result) > 0:
        return list(
            map(lambda r: Boardgame(
                r[0], r[1], r[2], r[3], r[4], r[5], r[6],
                category=r[7],
                stars=r[8],
                half_star=bool(r[9])
            ),
            result)
        )

    return None

def count_search_boardgames(
    search_word: str,
    longer_duration: int,
    shorter_duration: int,
    category_id: int | None,
    more_players: int,
    less_players: int
) -> int:
    conn = SqlConnection(os.getenv("DATABASE_NAME"))
    n = conn.read("""
        SELECT COUNT(*) FROM (
            SELECT b.id
            FROM boardgames b
            LEFT JOIN users_boardgames ub ON ub.boardgame_id = b.id
            WHERE b.name LIKE ?
                AND b.number_of_players BETWEEN ? AND ?
                AND b.duration BETWEEN ? AND ?
                AND (b.category_id = ? OR ? IS NULL)
            GROUP BY b.id
            HAVING COALESCE(SUM(ub.user_games), 0)
                + COALESCE(SUM(ub.reserved_user_games), 0) > 0
        )
    """, (
        f"%{search_word}%",
        more_players,
        less_players,
        longer_duration,
        shorter_duration,
        category_id,
        category_id
    ))
    return n[0][0]

def get_boardgame_categories() -> list[tuple[int, str]]:
    conn = SqlConnection(os.getenv("DATABASE_NAME"))
    result = conn.read("""
        SELECT id, category
        FROM categories
        ORDER BY IIF(id = 0, 1, 0), id;
    """)

    if len(result) > 0:
        return result
    return [(0, "muu")]

def get_max_boardgame_category_id() -> int:
    conn = SqlConnection(os.getenv("DATABASE_NAME"))
    result = conn.read("SELECT MAX(id) FROM categories")

    if len(result) > 0:
        return result[0][0]
    return 0
