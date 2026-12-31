from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from .routers import databases, tables, query, googleScholar, terminal, sql_exec, sql_files, assistant, notes, table_preview, export
from .services.databases import QueryError as DatabaseQueryError
from .services.tables import QueryError as TableQueryError

app = FastAPI(title="SGBD API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5174",   # Vite
        "http://localhost:3000",   # Create React App / Next
    ],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(DatabaseQueryError)
@app.exception_handler(TableQueryError)
def query_error(request: Request, exc: Exception):
    """Erreur MySQL non traitée par une route : 400 avec le message, plutôt qu'un 500 sans détail."""
    return JSONResponse(status_code=400, content={"detail": str(exc)})


app.include_router(databases.router)
app.include_router(tables.router)
app.include_router(query.router)
app.include_router(googleScholar.router)
app.include_router(terminal.router)
app.include_router(sql_files.router)
app.include_router(sql_exec.router)
app.include_router(assistant.router)
app.include_router(notes.router)
app.include_router(table_preview.router)
app.include_router(export.router)