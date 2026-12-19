from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .routers import databases, tables, query, googleScholar, terminal, sql_exec, sql_files, assistant, notes, table_preview, export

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