import pymysql


def fetch_schema(host, port, user, password, database):
    conn = pymysql.connect(
        host=host, port=port, user=user, password=password, database=database, connect_timeout=5
    )
    schema = {}
    with conn.cursor() as cursor:
        cursor.execute("SHOW TABLES")
        tables = [row[0] for row in cursor.fetchall()]
        for table in tables:
            cursor.execute(f"SHOW COLUMNS FROM `{table}`")
            cols = cursor.fetchall()
            schema[table] = [col[0] for col in cols]
    conn.close()
    return schema
