from ..services.file_store import FileStore
from ..services.terminal import ROOT_DIR
from .files import make_files_router

router = make_files_router("/sql-files", FileStore(ROOT_DIR / "sql", ".sql"), "sql-files")
