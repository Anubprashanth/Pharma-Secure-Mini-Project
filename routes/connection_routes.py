from fastapi import APIRouter, HTTPException, Body, FastAPI, Request
import pymysql
from pymysql.cursors import DictCursor
from datetime import datetime
from typing import Dict, Any, List
from pydantic import BaseModel
import os
import json
import logging
from fastapi.responses import JSONResponse

logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

UPLOADS_DIR = "uploads"
RESULTS_DIR = "saved_results"
os.makedirs(UPLOADS_DIR, exist_ok=True)
os.makedirs(RESULTS_DIR, exist_ok=True)

MYSQL_CONFIG = {
    "host": "localhost",
    "user": "root",
    "password": "",
    "database": "connectionsDB",
    "port": 3306
}

class ConnectionTestRequest(BaseModel):
    host: str
    port: int
    user: str
    password: str
    connection_type: str

class SaveConnectionRequest(BaseModel):
    name: str
    details: Dict[str, Any]
    save_password: bool

class ListTablesRequest(BaseModel):
    host: str
    port: int
    user: str
    password: str
    database: str

class ColumnsRequest(BaseModel):
    host: str
    port: int
    user: str
    password: str
    database: str
    table: str

class ReferencedDataRequest(BaseModel):
    host: str
    port: int
    user: str
    password: str
    database: str
    table: str
    column: str

router = APIRouter(prefix="/connections", tags=["connections"])

# -----------------------------------------------
# Helper functions
# -----------------------------------------------

def get_saved_connections() -> Dict[str, Dict[str, Any]]:
    conn = pymysql.connect(**MYSQL_CONFIG, cursorclass=DictCursor)
    try:
        with conn.cursor() as cursor:
            cursor.execute("SELECT * FROM connections ORDER BY created_at DESC")
            rows = cursor.fetchall()
            connections = {}
            for row in rows:
                details = json.loads(row["details"])
                has_password_flag = details.pop("_has_password", bool(details.get("password")))
                returned_details = {**details, "password": ""}
                connections[row["name"]] = {
                    "name": row["name"],
                    "details": returned_details,
                    "save_password": bool(has_password_flag),
                    "createdAt": int(row["created_at"].timestamp() * 1000)
                }
        return connections
    finally:
        conn.close()

def save_connection(name: str, details: Dict[str, Any], save_password: bool) -> bool:
    conn = pymysql.connect(**MYSQL_CONFIG, cursorclass=DictCursor)
    try:
        with conn.cursor() as cursor:
            cursor.execute("SELECT COUNT(*) as count FROM connections WHERE name=%s", (name,))
            if cursor.fetchone()["count"] > 0:
                return False
            details_to_save = details.copy()
            password_present = bool(details_to_save.get("password"))
            if not save_password:
                details_to_save.pop("password", None)
            details_to_save["_has_password"] = password_present
            cursor.execute(
                "INSERT INTO connections (name, details, created_at) VALUES (%s, %s, NOW())",
                (name, json.dumps(details_to_save))
            )
        conn.commit()
        return True
    finally:
        conn.close()

def list_databases(host: str, port: int, user: str, password: str) -> List[str]:
    conn = pymysql.connect(host=host, port=port, user=user, password=password,
                           cursorclass=DictCursor, connect_timeout=8)
    try:
        with conn.cursor() as cursor:
            cursor.execute("SHOW DATABASES")
            return [list(row.values())[0] for row in cursor.fetchall()]
    finally:
        conn.close()

def list_tables(host: str, port: int, user: str, password: str, db_name: str) -> List[str]:
    conn = pymysql.connect(host=host, port=port, user=user, password=password,
                           database=db_name, cursorclass=DictCursor, connect_timeout=8)
    try:
        with conn.cursor() as cursor:
            cursor.execute("SHOW TABLES")
            return [list(row.values())[0] for row in cursor.fetchall()]
    finally:
        conn.close()

def get_columns(host: str, port: int, user: str, password: str, db_name: str, table: str) -> List[Dict[str, Any]]:
    conn = pymysql.connect(host=host, port=port, user=user, password=password,
                           database=db_name, cursorclass=DictCursor, connect_timeout=8)
    try:
        with conn.cursor() as cursor:
            cursor.execute(f"SHOW COLUMNS FROM `{table}`")
            columns = []
            for row in cursor.fetchall():
                columns.append({
                    "name": row["Field"],
                    "datatype": row["Type"],
                    "primary_key": "YES" if row["Key"] == "PRI" else "",
                    "default": row["Default"] or "",
                    "reference_table": "",
                    "reference_column": ""
                })
            cursor.execute("""
                SELECT COLUMN_NAME, REFERENCED_TABLE_NAME, REFERENCED_COLUMN_NAME
                FROM information_schema.KEY_COLUMN_USAGE
                WHERE TABLE_SCHEMA=%s AND TABLE_NAME=%s AND REFERENCED_TABLE_NAME IS NOT NULL
            """, (db_name, table))
            fk_rows = cursor.fetchall()
            for fk in fk_rows:
                for col in columns:
                    if col["name"] == fk["COLUMN_NAME"]:
                        col["reference_table"] = fk["REFERENCED_TABLE_NAME"]
                        col["reference_column"] = fk["REFERENCED_COLUMN_NAME"]
            return columns
    finally:
        conn.close()

# -----------------------------------------------
# Saved JSON Helper
# -----------------------------------------------

from typing import Optional, Dict

def get_saved_db_json(db_name: str) -> Optional[Dict]:

    safe_name = "".join(c for c in db_name if c.isalnum() or c in ("-", "_"))
    file_path = os.path.join(RESULTS_DIR, f"{safe_name}.json")
    if os.path.exists(file_path):
        with open(file_path, "r", encoding="utf-8") as f:
            return json.load(f)
    return None

# -----------------------------------------------
# API Endpoints
# -----------------------------------------------

@router.post("/test")
async def test_connection_endpoint(request: ConnectionTestRequest):
    if request.connection_type.lower() != "mysql":
        raise HTTPException(status_code=400, detail="Only MySQL supported")
    try:
        conn = pymysql.connect(host=request.host, port=request.port, user=request.user, password=request.password, connect_timeout=8)
        conn.close()
        databases = list_databases(request.host, request.port, request.user, request.password)
        return {"status": "success", "message": "Connection successful!", "databases": databases}
    except Exception:
        raise HTTPException(status_code=400, detail="Connection failed. Please check your credentials or server status.")

@router.post("/save")
async def save_connection_endpoint(request: SaveConnectionRequest):
    details = request.details
    saved = save_connection(request.name, request.details, request.save_password)
    if not saved:
        raise HTTPException(status_code=409, detail=f"Connection '{request.name}' already exists")
    return {"status": "success", "message": f"Connection '{request.name}' saved"}

@router.get("/saved")
def get_saved_connections_endpoint():
    return {"connections": get_saved_connections()}

@router.delete("/delete/{connection_name}")
async def delete_connection(connection_name: str):
    conn = pymysql.connect(**MYSQL_CONFIG, cursorclass=DictCursor)
    try:
        with conn.cursor() as cursor:
            cursor.execute("SELECT COUNT(*) as count FROM connections WHERE name=%s", (connection_name,))
            if cursor.fetchone()["count"] == 0:
                raise HTTPException(status_code=404, detail=f"Connection '{connection_name}' not found.")
            cursor.execute("DELETE FROM connections WHERE name=%s", (connection_name,))
        conn.commit()
        return {"status": "success", "message": f"Connection '{connection_name}' deleted successfully."}
    finally:
        conn.close()

@router.post("/tables")
async def list_tables_endpoint(request: ListTablesRequest):
    try:
        tables = list_tables(request.host, request.port, request.user, request.password, request.database)
        return {"tables": tables}
    except Exception:
        raise HTTPException(status_code=400, detail="Failed to list tables. Please check your credentials and database.")

@router.post("/columns")
async def list_columns_endpoint(request: ColumnsRequest):
    try:
        columns = get_columns(request.host, request.port, request.user, request.password, request.database, request.table)
        return {"columns": columns}
    except Exception:
        raise HTTPException(status_code=400, detail="Failed to list columns. Please check your credentials and table name.")

@router.post("/table-columns")
async def get_table_columns(request: ColumnsRequest):
    try:
        conn = pymysql.connect(host=request.host, port=request.port, user=request.user,
                               password=request.password, database=request.database, cursorclass=DictCursor)
        with conn.cursor() as cursor:
            cursor.execute(f"SHOW COLUMNS FROM `{request.table}`")
            columns = [row["Field"] for row in cursor.fetchall()]
        conn.close()
        return {"columns": columns}
    except Exception:
        raise HTTPException(status_code=500, detail="Failed to fetch table columns.")

@router.post("/referenced-data")
async def get_referenced_data(request: ReferencedDataRequest):
    try:
        conn = pymysql.connect(host=request.host, port=request.port, user=request.user,
                               password=request.password, database=request.database,
                               cursorclass=DictCursor)
        with conn.cursor() as cursor:
            cursor.execute(f"SELECT `{request.column}` FROM `{request.table}` LIMIT 50")
            rows = cursor.fetchall()
        conn.close()
        return {"rows": rows}
    except Exception:
        raise HTTPException(status_code=500, detail="Failed to fetch referenced data.")

@router.post("/referenced-column-details")
async def referenced_column_details(request: dict = Body(...)):
    host = request.get("host")
    port = int(request.get("port"))
    user = request.get("user")
    password = request.get("password")
    db_name = request.get("database")
    table = request.get("table")
    column = request.get("column")
    if not all([host, port, user, db_name, table, column]):
        raise HTTPException(status_code=400, detail="Missing fields")
    try:
        conn = pymysql.connect(host=host, port=port, user=user, password=password,
                               database=db_name, cursorclass=DictCursor)
        with conn.cursor() as cursor:
            cursor.execute(f"SHOW COLUMNS FROM `{table}` LIKE %s", (column,))
            row = cursor.fetchone()
            if not row:
                raise HTTPException(status_code=404, detail="Column not found")
            col_details = {
                "name": row["Field"],
                "datatype": row["Type"],
                "primary_key": "YES" if row["Key"] == "PRI" else "",
                "default": row["Default"] or "",
                "reference_table": "",
                "reference_column": ""
            }
            cursor.execute("""
                SELECT REFERENCED_TABLE_NAME, REFERENCED_COLUMN_NAME
                FROM information_schema.KEY_COLUMN_USAGE
                WHERE TABLE_SCHEMA=%s AND TABLE_NAME=%s AND COLUMN_NAME=%s
                  AND REFERENCED_TABLE_NAME IS NOT NULL
            """, (db_name, table, column))
            fk = cursor.fetchone()
            if fk:
                col_details["reference_table"] = fk["REFERENCED_TABLE_NAME"]
                col_details["reference_column"] = fk["REFERENCED_COLUMN_NAME"]
        conn.close()
        return {"column": col_details}
    except Exception:
        raise HTTPException(status_code=500, detail="Failed to fetch column details.")
@router.post("/tree")
async def get_database_tree(request: ListTablesRequest):
    host, port, user, password, db_name = request.host, request.port, request.user, request.password, request.database
    try:
        conn = pymysql.connect(host=host, port=port, user=user, password=password,
                               database=db_name, cursorclass=DictCursor, connect_timeout=8)
        database_tree = {"database": {"database_name": db_name, "type": "mysql", "tables": [], "relationships": []}}
        with conn.cursor() as cursor:
            cursor.execute("SHOW TABLES")
            tables = [list(row.values())[0] for row in cursor.fetchall()]
            for table in tables:
                cursor.execute(f"SHOW COLUMNS FROM `{table}`")
                col_rows = cursor.fetchall()
                columns = []
                for row in col_rows:
                    columns.append({
                        "column_name": row["Field"],
                        "type": row["Type"],
                        "nullable": row["Null"] == "YES",
                        "primary_key": row["Key"] == "PRI",
                        "unique": row["Key"] == "UNI",
                        "default": row["Default"],
                        "extra": row["Extra"],
                        "description": None
                    })
                cursor.execute("""
                    SELECT COLUMN_NAME, REFERENCED_TABLE_NAME, REFERENCED_COLUMN_NAME, CONSTRAINT_NAME
                    FROM information_schema.KEY_COLUMN_USAGE
                    WHERE TABLE_SCHEMA=%s AND TABLE_NAME=%s AND REFERENCED_TABLE_NAME IS NOT NULL
                """, (db_name, table))
                fk_rows = cursor.fetchall()
                foreign_keys = []
                for fk in fk_rows:
                    foreign_keys.append({
                        "column_name": fk["COLUMN_NAME"],
                        "references": {"table": fk["REFERENCED_TABLE_NAME"], "column": fk["REFERENCED_COLUMN_NAME"]},
                        "constraint_name": fk["CONSTRAINT_NAME"],
                        "description": None
                    })
                database_tree["database"]["tables"].append({
                    "table_name": table,
                    "columns": columns,
                    "foreign_keys": foreign_keys
                })
                for fk in foreign_keys:
                    database_tree["database"]["relationships"].append({
                        "child_table": table,
                        "child_column": fk["column_name"],
                        "parent_table": fk["references"]["table"],
                        "parent_column": fk["references"]["column"],
                        "constraint_name": fk["constraint_name"]
                    })
        conn.close()
        return database_tree
    except Exception:
        raise HTTPException(status_code=500, detail="Failed to build database tree.")
# -----------------------------------------------
# Database JSON Endpoints (with persistence)
# -----------------------------------------------

@router.post("/download-json")
async def download_database_json(request: dict = Body(...)):
    host = request.get("host")
    port = int(request.get("port", 3306))
    user = request.get("user")
    password = request.get("password")
    db_name = request.get("database")
    db_description = request.get("description", "")

    if not all([host, port, user, db_name]):
        raise HTTPException(status_code=400, detail="Missing required fields")

    # consistent file name for database
    safe_name = "".join(c for c in db_name if c.isalnum() or c in ("-", "_"))
    file_path = os.path.join(UPLOADS_DIR, f"{safe_name}.json")

    # 1️⃣ Load saved JSON if exists
    if os.path.exists(file_path):
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                saved_json = json.load(f)
            return saved_json
        except Exception as e:
            print("Failed to read saved JSON, falling back to live DB:", e)

    # 2️⃣ Otherwise fetch from live DB
    try:
        conn = pymysql.connect(host=host, port=port, user=user, password=password,
                               database=db_name, cursorclass=DictCursor)
        database_json = {"database": {"name": db_name, "type": "mysql", "description": db_description, "tables": [], "relationships": []}}
        with conn.cursor() as cursor:
            cursor.execute("SHOW TABLES")
            tables = [list(row.values())[0] for row in cursor.fetchall()]
            for table in tables:
                cursor.execute(f"SHOW FULL COLUMNS FROM `{table}`")
                cols = cursor.fetchall()
                columns = []
                for col in cols:
                    columns.append({
                        "name": col["Field"],
                        "type": col["Type"],
                        "nullable": col["Null"] == "YES",
                        "primary_key": col["Key"] == "PRI",
                        "unique": col["Key"] == "UNI",
                        "default": col["Default"],
                        "extra": col["Extra"],
                        "description": col.get("Comment", "")
                    })
                database_json["database"]["tables"].append({"name": table, "columns": columns})
        conn.close()
        return database_json
    except Exception:
        raise HTTPException(status_code=500, detail="Failed to generate database JSON.")

@router.post("/save-json-file")
async def save_json_file(request: dict = Body(...)):
    data = request.get("data")
    db_name = request.get("save_name")  # pass database name as save_name
    if not db_name or not data:
        raise HTTPException(status_code=400, detail="Missing fields")

    safe_name = "".join(c for c in db_name if c.isalnum() or c in ("-", "_"))
    file_path = os.path.join(UPLOADS_DIR, f"{safe_name}.json")
    try:
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=4, ensure_ascii=False)
        return {"status": "success", "message": f"JSON saved as {safe_name}.json"}
    except Exception:
        raise HTTPException(status_code=500, detail="Failed to save JSON file.")


# -----------------------------------------------
# Save results endpoint
# -----------------------------------------------

@router.post("/save-results")
async def save_results(request: dict = Body(...)):
    file_name = request.get("file_name")
    prompt = request.get("prompt")
    query = request.get("query")
    results = request.get("results")
    if not all([file_name, prompt, query]):
        raise HTTPException(status_code=400, detail="Missing required fields")
    safe_name = "".join(c for c in file_name if c.isalnum() or c in ("-", "_"))
    file_path = os.path.join(RESULTS_DIR, f"{safe_name}.json")
    data_to_save = {
        "prompt": prompt,
        "query": query,
        "results": results,
        "saved_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }
    try:
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(data_to_save, f, indent=4, ensure_ascii=False)
        return {"status": "success", "message": f"Results saved as {safe_name}.json"}
    except Exception:
        raise HTTPException(status_code=500, detail="Failed to save results.")

# -----------------------------------------------
# Databases listing endpoint
# -----------------------------------------------

@router.post("/databases")
async def get_databases_endpoint(payload: dict = Body(...)):
    host = payload.get("host")
    port = int(payload.get("port", 3306))
    user = payload.get("user")
    password = payload.get("password", "")
    if not all([host, port, user]):
        raise HTTPException(status_code=400, detail="Missing required fields")
    try:
        dbs = list_databases(host, port, user, password)
        return {"databases": dbs}
    except Exception:
        raise HTTPException(status_code=400, detail="Failed to list databases. Please check your credentials.")

# -----------------------------------------------
# FastAPI app initialization
# -----------------------------------------------

app = FastAPI()
app.include_router(router)

@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    return JSONResponse(
        status_code=exc.status_code,
        content={"status": "error", "message": exc.detail}
    )
