import sqlite3
from contextlib import closing 

class SqlConnection:
    def __init__(self, file: str) -> None:
        self._file = file

    def write(self, command: str, params: tuple = ()) -> int:
        with closing(sqlite3.connect(self._file)) as connection:
            connection.execute("PRAGMA foreign_keys = ON;")
            connection.execute(command, params)
            connection.commit()

    def read(self, command: str, params: tuple = ()) -> list:
        with closing(sqlite3.connect(self._file)) as connection:
            connection.execute("PRAGMA foreign_keys = ON;")
            return connection.execute(command, params).fetchall()
