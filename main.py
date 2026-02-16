from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from routes import connection_routes, ai_sql_routes  #  root-level imports

app = FastAPI(
    title="Database Connection API",
    description="An API to test and manage database connections, plus AI-powered text-to-SQL.",
    version="1.0.0",
)

# Routers
app.include_router(connection_routes.router)
app.include_router(ai_sql_routes.router)

# Frontend (static files)
app.mount("/", StaticFiles(directory="templates", html=True), name="frontend")

