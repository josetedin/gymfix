"""Script para crear la base de datos y todas las tablas (sedes, maquinas, reportes_rotura, mantenimientos_preventivos)."""
import sys
from pathlib import Path

# Asegurar que el backend está en el path
sys.path.insert(0, str(Path(__file__).resolve().parent))

from app.database import engine, Base
from app import models  # noqa: F401 - registra los modelos en Base.metadata

if __name__ == "__main__":
    Base.metadata.create_all(bind=engine)
    print("Base de datos creada: gymfix.db")
    print("Tablas:", list(Base.metadata.tables.keys()))
