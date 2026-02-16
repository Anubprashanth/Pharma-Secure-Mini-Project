from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
import pymysql, json, os

# Fixed imports
from services.ollama_service import run_ollama_cli
from utils.db_utils import fetch_schema

UPLOADS_DIR = "uploads"  # folder where edited JSONs are saved

router = APIRouter(
    prefix="/ai-sql",
    tags=["AI Text-to-SQL"]
)

# ---------------- Pydantic Models ----------------
class TextToSQLRequest(BaseModel):
    host: str
    port: int
    user: str
    password: str
    database: str
    prompt: str

class ExecuteQueryRequest(BaseModel):
    host: str
    port: int
    user: str
    password: str
    database: str
    query: str

# ---------------- Helper Function ----------------
def friendly_error(msg: str = None):
    """
    Return a structured, user-friendly error message.
    """
    # If a specific message is provided, use it; otherwise, a generic one
    user_msg = msg or "Oops! Something went wrong. Please try again."
    return {"rows": [], "sql_query": "", "message": user_msg}


# ---------------- Endpoints ----------------

@router.post("/generate-schema")
async def generate_schema(request: TextToSQLRequest):
    """
    Returns schema from database.
    """
    try:
        safe_name = "".join(c for c in request.database if c.isalnum() or c in ("-", "_"))
        file_path = os.path.join(UPLOADS_DIR, f"{safe_name}.json")

        if os.path.exists(file_path):
            with open(file_path, "r", encoding="utf-8") as f:
                schema = json.load(f)
        else:
            schema = fetch_schema(
                host=request.host,
                port=request.port,
                user=request.user,
                password=request.password,
                database=request.database
            )
        return {"schema": schema, "message": "Schema fetched successfully!"}

    except Exception as e:
        # User-friendly error
        raise HTTPException(status_code=500, detail=f"Failed to fetch schema. Please check your database connection and credentials.")

@router.post("/text-to-sql")
async def text_to_sql(request: TextToSQLRequest):
    """
    Converts natural language prompt to SQL.
    Uses saved JSON in uploads if exists, otherwise generates schema.
    Returns only the raw SQL query without quotes or code formatting.
    """
    try:
        safe_name = "".join(c for c in request.database if c.isalnum() or c in ("-", "_"))
        file_path = os.path.join(UPLOADS_DIR, f"{safe_name}.json")

        if os.path.exists(file_path):
            with open(file_path, "r", encoding="utf-8") as f:
                schema = json.load(f)
        else:
            schema = fetch_schema(
                host=request.host,
                port=request.port,
                user=request.user,
                password=request.password,
                database=request.database
            )

        schema_str = json.dumps(schema, indent=2)

        prompt_text = f"""
You are a helpful assistant that converts natural language into SQL queries.
Database schema:
{schema_str}

User question:
{request.prompt}

Return ONLY the SQL query. Do NOT include quotes, triple quotes, markdown, or any explanation.
"""

        sql_query = run_ollama_cli("mistral", prompt_text).strip()

        # Strip any surrounding quotes or backticks if present
        if (sql_query.startswith(("'''", '"""')) and sql_query.endswith(("'''", '"""'))):
            sql_query = sql_query[3:-3].strip()
        elif (sql_query.startswith(("'", '"')) and sql_query.endswith(("'", '"'))):
            sql_query = sql_query[1:-1].strip()

        return {"sql_query": sql_query, "message": "Query generated successfully!"}

    except Exception as e:
        # User-friendly error
        raise HTTPException(status_code=500, detail="Failed to generate SQL. Please check your database credentials and prompt.")

@router.post("/execute-query")
async def execute_query(request: ExecuteQueryRequest):
    """
    Executes SELECT query on the database.
    """
    query = request.query.strip()

    if not query.lower().startswith("select"):
        return {"rows": [], "message": "Only SELECT queries are allowed."}

    try:
        conn = pymysql.connect(
            host=request.host,
            port=request.port,
            user=request.user,
            password=request.password,
            database=request.database,
            cursorclass=pymysql.cursors.DictCursor,
            connect_timeout=5
        )
        with conn:
            with conn.cursor() as cursor:
                cursor.execute(query)
                rows = cursor.fetchall()
        return {"rows": rows, "message": "Query executed successfully!"}

    except Exception as e:
        # User-friendly error
        raise HTTPException(status_code=500, detail="Failed to execute query. Please check your SQL syntax and database connection.")
