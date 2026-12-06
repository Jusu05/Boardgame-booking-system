import os
from datatypes import Review, User
from db import SqlConnection

def get_reviews_by_boardgame_id(
    boardgame_id: int,
    page_num: int
) -> list[Review] | None:
    conn = SqlConnection(os.getenv("DATABASE_NAME"))
    result = conn.read("""
        SELECT
            u.id,
            u.username,
            r.review,
            r.rating,
            CAST(r.rating AS INTEGER) AS stars,
            IIF(
                r.rating - FLOOR(r.rating)
                BETWEEN 0.25 AND 0.75, 1, 0
            ) AS half_star
        FROM ratings r
        LEFT JOIN users u ON u.id = r.user_id
        WHERE r.boardgame_id = ?
        LIMIT ?
        OFFSET ?;
    """, (
        boardgame_id,
        int(os.getenv("PAGE_SIZE")),
        page_num * int(os.getenv("PAGE_SIZE"))
    ))

    if len(result) > 0:
        return list(
            map(lambda r: Review(
                User(r[0], r[1], None),
                r[2], r[3], r[4], r[5]
            ),
            result))
    return None

def get_number_of_user_ratings(user_id: int) -> int:
    conn = SqlConnection(os.getenv("DATABASE_NAME"))
    n = conn.read("SELECT COUNT(*) FROM ratings WHERE user_id = ?", (user_id,))
    return n[0][0]

def get_number_of_boardgame_reviews(boardgame_id: int) -> int:
    conn = SqlConnection(os.getenv("DATABASE_NAME"))
    n = conn.read(
        "SELECT COUNT(*) FROM ratings WHERE boardgame_id = ?",
        (boardgame_id,)
    )
    return n[0][0]

def get_user_review_stats(user_id: int) -> tuple[int, int, bool] | None:
    conn = SqlConnection(os.getenv("DATABASE_NAME"))
    result = conn.read("""
        SELECT
            COUNT(*),
            CAST(AVG(r.rating) AS INTEGER) AS stars,
            IIF(
                AVG(r.rating) - FLOOR(AVG(r.rating))
                BETWEEN 0.25 AND 0.75, 1, 0
            ) AS half_star
        FROM ratings r
        LEFT JOIN users u ON u.id = r.user_id
        WHERE u.id = ?;
    """, (user_id,))

    if len(result) > 0:
        return result[0]
    return None

def upsert_review(boardgame_id: int, review: Review) -> None:
    conn = SqlConnection(os.getenv("DATABASE_NAME"))
    conn.write("""
        INSERT INTO ratings (boardgame_id, user_id, rating, review)
        VALUES(?, ?, ?, ?)
        ON CONFLICT(boardgame_id, user_id) DO UPDATE SET
            rating = excluded.rating,
            review = excluded.review
        WHERE excluded.boardgame_id = ratings.boardgame_id AND
            excluded.user_id = ratings.user_id;
    """, (boardgame_id, review.user.id, review.rating, review.text))
