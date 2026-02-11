# GymFix

Sistema de mantenimiento para gimnasios: gestión de máquinas, reportes de rotura y mantenimientos preventivos.

## Estructura del proyecto

```
GymFix/
├── backend/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py          # FastAPI app y endpoints
│   │   ├── database.py      # SQLAlchemy + SQLite
│   │   ├── models.py        # Maquina, ReporteRotura, MantenimientoPreventivo
│   │   └── schemas.py       # Pydantic schemas
│   └── requirements.txt
├── frontend/
│   └── index.html           # UI con Tailwind CSS (CDN)
└── README.md
```

## Requisitos

- Python 3.10+

## Instalación y ejecución

1. **Crear entorno virtual (recomendado):**

   ```bash
   cd backend
   python -m venv venv
   # Windows:
   venv\Scripts\activate
   # Linux/macOS:
   source venv/bin/activate
   ```

2. **Instalar dependencias:**

   ```bash
   pip install -r requirements.txt
   ```

3. **Crear o recrear la base de datos (opcional):**

   Si borraste `backend/gymfix.db` o quieres empezar de cero, puedes crear las tablas de dos formas:

   - **Opción A:** Ejecutar el script (desde la carpeta `backend`, con el venv activado):
     ```bash
     cd backend
     python create_db.py
     ```
   - **Opción B:** Arrancar el servidor una vez; al iniciar se crean automáticamente las tablas.

4. **Arrancar el servidor:**

   Desde la **raíz del proyecto** (donde están las carpetas `backend` y `frontend`):

   ```bash
   uvicorn backend.app.main:app --reload
   ```

   La base de datos SQLite se crea automáticamente en `backend/gymfix.db` al primera petición.

5. **Abrir la aplicación:**

   - **Frontend:** [http://127.0.0.1:8000](http://127.0.0.1:8000)
   - **API docs:** [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)

## API principal

| Método | Ruta | Descripción |
|--------|------|-------------|
| GET | `/api/maquinas` | Listar máquinas |
| POST | `/api/maquinas` | Crear máquina |
| GET | `/api/reportes` | Listar reportes de rotura |
| POST | `/api/reportes` | Reportar una rotura |
| GET | `/api/mantenimientos` | Listar mantenimientos preventivos |
| POST | `/api/mantenimientos` | Programar mantenimiento |
| PATCH | `/api/mantenimientos/{id}/completar` | Marcar mantenimiento como completado |

## Modelos

- **Maquina:** `nombre`, `marca`, `estado` (operativa, en_reparacion, fuera_de_servicio).
- **ReporteRotura:** `maquina_id`, `descripcion`, `fecha_reporte`, `estado`.
- **MantenimientoPreventivo:** `maquina_id`, `fecha_programada`, `descripcion`, `completado`, `fecha_completado`.

## Licencia

Uso libre para fines educativos o internos.
