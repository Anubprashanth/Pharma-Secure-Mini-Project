import pymysql
from pymysql.cursors import DictCursor
from typing import Dict, Any, List
import json
from datetime import datetime

# ----------------- MySQL Config -----------------
MYSQL_CONFIG = {
    "host": "localhost",
    "user": "root",      # your MySQL username
    "password": "",      # your MySQL password
    "database": "connectionsDB",
    "port": 3306
}

# ----------------- Connection Functions -----------------
def get_saved_connections() -> Dict[str, Dict[str, Any]]:
    """
    Fetch all saved connections from MySQL.
    Returns a dict keyed by connection name.
    """
    conn = pymysql.connect(**MYSQL_CONFIG, cursorclass=DictCursor)
    try:
        with conn.cursor() as cursor:
            cursor.execute("SELECT * FROM connections ORDER BY created_at DESC")
            rows = cursor.fetchall()
            connections = {}
            for row in rows:
                details = json.loads(row["details"])
                connections[row["name"]] = {
                    "name": row["name"],
                    "details": details,
                    "save_password": bool(details.get("password")),
                    "createdAt": int(row["created_at"].timestamp() * 1000)
                }
        return connections
    finally:
        conn.close()


def save_connection(name: str, details: Dict[str, Any], save_password: bool) -> bool:
    """
    Save a new connection to MySQL.
    Returns False if a connection with the same name already exists.
    """
    conn = pymysql.connect(**MYSQL_CONFIG, cursorclass=DictCursor)
    try:
        with conn.cursor() as cursor:
            # Check if the connection already exists
            cursor.execute("SELECT COUNT(*) as count FROM connections WHERE name=%s", (name,))
            if cursor.fetchone()["count"] > 0:
                return False

            # Optionally remove password
            details_to_save = details.copy()
            if not save_password:
                details_to_save["password"] = None

            # Insert into database
            cursor.execute(
                "INSERT INTO connections (name, details, created_at) VALUES (%s, %s, %s)",
                (name, json.dumps(details_to_save), datetime.now())
            )
        conn.commit()
        return True
    finally:
        conn.close()

# ----------------- Utility Functions -----------------
def list_databases(host: str, port: int, user: str, password: str) -> List[str]:
    """
    Return a list of databases on the given MySQL server.
    """
    try:
        connection = pymysql.connect(
            host=host, port=port, user=user, password=password, connect_timeout=5
        )
        with connection.cursor() as cursor:
            cursor.execute("SHOW DATABASES")
            databases = [row[0] for row in cursor.fetchall()]
        connection.close()
        return databases
    except Exception as e:
        raise Exception(f"Failed to list databases: {e}")


def list_tables(host: str, port: int, user: str, password: str, db_name: str) -> List[str]:
    """
    Return a list of tables in a given MySQL database.
    """
    try:
        connection = pymysql.connect(
            host=host, port=port, user=user, password=password,
            database=db_name, connect_timeout=5
        )
        with connection.cursor() as cursor:
            cursor.execute("SHOW TABLES")
            tables = [row[0] for row in cursor.fetchall()]
        connection.close()
        return tables
    except Exception as e:
        raise Exception(f"Failed to list tables in database '{db_name}': {e}")
