"""Aplicación FastAPI GymFix - API de mantenimiento para gimnasios."""
from contextlib import asynccontextmanager
from pathlib import Path
from datetime import datetime, timedelta
from typing import Optional

from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from sqlalchemy import case
from sqlalchemy.orm import Session

from .database import engine, get_db, Base
from .models import Maquina, ReporteRotura, MantenimientoPreventivo, Sede
from .schemas import (
    MaquinaCreate,
    MaquinaRead,
    MaquinaPendienteReparar,
    ReporteFalla,
    ReporteResumen,
    ReporteRoturaRead,
    MantenimientoPreventivoCreate,
    MantenimientoPreventivoRead,
    MantenimientoVencidoRead,
    MantenimientoCompletado,
    SedeCreate,
    SedeRead,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Crear tablas al arrancar."""
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(
    title="GymFix API",
    description="API de mantenimiento para gimnasios",
    version="1.0.0",
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Servir frontend (HTML/JS)
FRONTEND_DIR = Path(__file__).resolve().parent.parent.parent / "frontend"
if FRONTEND_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR)), name="static")


# ---------- Inicio: máquinas pendientes de reparar ----------
@app.get("/api/inicio/pendientes", response_model=list[MaquinaPendienteReparar])
def listar_pendientes_reparar(db: Session = Depends(get_db)):
    """Máquinas con reportes no resueltos, ordenadas por criticidad y antigüedad. Incluye detalle de todos los reportes por máquina."""
    orden_gravedad = case(
        (ReporteRotura.nivel_gravedad == "critica", 0),
        (ReporteRotura.nivel_gravedad == "media", 1),
        else_=2,
    )
    reportes = (
        db.query(ReporteRotura)
        .join(Maquina, ReporteRotura.maquina_id == Maquina.id)
        .filter(ReporteRotura.estado != "resuelto")
        .order_by(orden_gravedad, ReporteRotura.fecha_reporte.asc())
        .all()
    )
    reportes_por_maquina = {}
    for r in reportes:
        if r.maquina_id not in reportes_por_maquina:
            reportes_por_maquina[r.maquina_id] = []
        reportes_por_maquina[r.maquina_id].append(
            ReporteResumen(
                descripcion=r.descripcion,
                tipo_falla=r.tipo_falla,
                nivel_gravedad=r.nivel_gravedad,
                fecha_reporte=r.fecha_reporte,
            )
        )
    seen_maquinas = set()
    resultado = []
    for r in reportes:
        if r.maquina_id in seen_maquinas:
            continue
        seen_maquinas.add(r.maquina_id)
        resultado.append(
            MaquinaPendienteReparar(
                maquina_id=r.maquina_id,
                codigo_interno=r.maquina.codigo_interno,
                nombre=r.maquina.nombre,
                marca=r.maquina.marca,
                nivel_gravedad=r.nivel_gravedad,
                fecha_reporte=r.fecha_reporte,
                reportes=reportes_por_maquina.get(r.maquina_id, []),
            )
        )
    return resultado


@app.get("/api/inicio/mantenimientos-vencidos", response_model=list[MantenimientoVencidoRead])
def listar_mantenimientos_vencidos(db: Session = Depends(get_db)):
    """Mantenimientos preventivos vencidos (fecha programada pasada y no completados)."""
    from datetime import timezone
    ahora = datetime.now(timezone.utc)
    lista = (
        db.query(MantenimientoPreventivo)
        .join(Maquina, MantenimientoPreventivo.maquina_id == Maquina.id)
        .filter(
            MantenimientoPreventivo.completado == False,
            MantenimientoPreventivo.fecha_programada <= ahora,
        )
        .order_by(MantenimientoPreventivo.fecha_programada.asc())
        .all()
    )
    return [
        MantenimientoVencidoRead(
            id=m.id,
            maquina_id=m.maquina_id,
            codigo_interno=m.maquina.codigo_interno,
            nombre=m.maquina.nombre,
            marca=m.maquina.marca,
            fecha_programada=m.fecha_programada,
            descripcion=m.descripcion,
            recurrencia=getattr(m, "recurrencia", None),
        )
        for m in lista
    ]


# ---------- Sedes ----------
@app.get("/api/sedes", response_model=list[SedeRead])
def listar_sedes(db: Session = Depends(get_db)):
    """Listar todas las sedes."""
    return db.query(Sede).order_by(Sede.id).all()


@app.post("/api/sedes", response_model=SedeRead)
def crear_sede(data: SedeCreate, db: Session = Depends(get_db)):
    """Crear una nueva sede."""
    s = Sede(**data.model_dump())
    db.add(s)
    db.commit()
    db.refresh(s)
    return s


# ---------- Maquinas ----------
@app.get("/api/maquinas", response_model=list[MaquinaRead])
def listar_maquinas(db: Session = Depends(get_db)):
    """Listar todas las máquinas."""
    return db.query(Maquina).order_by(Maquina.id).all()


@app.post("/api/maquinas", response_model=MaquinaRead)
def crear_maquina(data: MaquinaCreate, db: Session = Depends(get_db)):
    """Crear una nueva máquina. codigo_interno se genera automáticamente (ej: MAQ-001)."""
    sede = db.query(Sede).filter(Sede.id == data.sede_id).first()
    if not sede:
        raise HTTPException(status_code=404, detail="Sede no encontrada")

    cantidad = db.query(Maquina).count()
    codigo_interno = f"MAQ-{cantidad + 1:03d}"

    m = Maquina(
        nombre=data.nombre,
        marca=data.marca,
        estado=data.estado,
        sede_id=data.sede_id,
        codigo_interno=codigo_interno,
    )
    db.add(m)
    db.commit()
    db.refresh(m)
    return m


@app.get("/api/maquinas/{maquina_id}", response_model=MaquinaRead)
def obtener_maquina(maquina_id: int, db: Session = Depends(get_db)):
    """Obtener una máquina por ID."""
    m = db.query(Maquina).filter(Maquina.id == maquina_id).first()
    if not m:
        raise HTTPException(status_code=404, detail="Máquina no encontrada")
    return m


@app.patch("/api/maquinas/{maquina_id}/reparada", response_model=MaquinaRead)
def marcar_maquina_reparada(maquina_id: int, db: Session = Depends(get_db)):
    """Marcar la máquina como reparada: estado operativa y reportes asociados como resueltos."""
    m = db.query(Maquina).filter(Maquina.id == maquina_id).first()
    if not m:
        raise HTTPException(status_code=404, detail="Máquina no encontrada")
    m.estado = "operativa"
    for r in db.query(ReporteRotura).filter(ReporteRotura.maquina_id == maquina_id).all():
        r.estado = "resuelto"
    db.commit()
    db.refresh(m)
    return m


# ---------- Reportes de rotura ----------
@app.get("/api/reportes", response_model=list[ReporteRoturaRead])
def listar_reportes(db: Session = Depends(get_db)):
    """Listar todos los reportes de rotura."""
    return db.query(ReporteRotura).order_by(ReporteRotura.fecha_reporte.desc()).all()


@app.post("/api/reportes", response_model=ReporteRoturaRead)
def reportar_rotura(data: ReporteFalla, db: Session = Depends(get_db)):
    """Reportar una falla. Body: maquina_id (int), fallas (List[str]), gravedad (str)."""
    datos_recibidos = data.model_dump()
    print("POST /api/reportes - datos_recibidos:", datos_recibidos)

    maquina = db.query(Maquina).filter(Maquina.id == data.maquina_id).first()
    if not maquina:
        raise HTTPException(status_code=404, detail="Máquina no encontrada")

    fallas_lista = data.fallas if isinstance(data.fallas, list) else []
    tipo_falla_str = ",".join(str(x) for x in fallas_lista) if fallas_lista else "otros"
    gravedad_str = data.gravedad if data.gravedad in ("critica", "media", "baja") else "media"
    descripcion_str = (data.descripcion or "").strip() or "Sin descripción"

    r = ReporteRotura(
        maquina_id=data.maquina_id,
        descripcion=descripcion_str,
        tipo_falla=tipo_falla_str,
        nivel_gravedad=gravedad_str,
    )
    db.add(r)
    maquina.estado = "fuera_de_servicio"
    db.commit()
    db.refresh(r)
    return r


# ---------- Mantenimiento preventivo ----------
@app.get("/api/mantenimientos", response_model=list[MantenimientoPreventivoRead])
def listar_mantenimientos(db: Session = Depends(get_db)):
    """Listar todos los mantenimientos preventivos."""
    return (
        db.query(MantenimientoPreventivo)
        .order_by(MantenimientoPreventivo.fecha_programada)
        .all()
    )


@app.post("/api/mantenimientos", response_model=MantenimientoPreventivoRead)
def crear_mantenimiento(data: MantenimientoPreventivoCreate, db: Session = Depends(get_db)):
    """Programar un mantenimiento preventivo (fecha y opcional recurrencia)."""
    maquina = db.query(Maquina).filter(Maquina.id == data.maquina_id).first()
    if not maquina:
        raise HTTPException(status_code=404, detail="Máquina no encontrada")
    m = MantenimientoPreventivo(
        maquina_id=data.maquina_id,
        fecha_programada=data.fecha_programada,
        descripcion=data.descripcion,
        recurrencia=data.recurrencia if getattr(data, "recurrencia", None) else None,
    )
    db.add(m)
    db.commit()
    db.refresh(m)
    return m


def _siguiente_fecha_recurrencia(
    recurrencia: Optional[str], desde: datetime
) -> Optional[datetime]:
    if not recurrencia:
        return None
    delta = {"mensual": 30, "trimestral": 90, "semestral": 180, "anual": 365}.get(recurrencia)
    if not delta:
        return None
    return desde + timedelta(days=delta)


@app.patch("/api/mantenimientos/{mantenimiento_id}/completar", response_model=MantenimientoPreventivoRead)
def marcar_mantenimiento_completado(mantenimiento_id: int, db: Session = Depends(get_db)):
    """Marcar un mantenimiento preventivo como completado. Si tiene recurrencia, crea el siguiente."""
    m = (
        db.query(MantenimientoPreventivo)
        .filter(MantenimientoPreventivo.id == mantenimiento_id)
        .first()
    )
    if not m:
        raise HTTPException(status_code=404, detail="Mantenimiento no encontrado")
    m.completado = True
    m.fecha_completado = datetime.utcnow()
    recurrencia = getattr(m, "recurrencia", None)
    if recurrencia:
        desde = m.fecha_completado or datetime.utcnow()
        siguiente = _siguiente_fecha_recurrencia(recurrencia, desde)
        if siguiente:
            next_m = MantenimientoPreventivo(
                maquina_id=m.maquina_id,
                fecha_programada=siguiente,
                descripcion=m.descripcion,
                recurrencia=recurrencia,
            )
            db.add(next_m)
    db.commit()
    db.refresh(m)
    return m


@app.get("/")
def root():
    """Redirigir a la documentación o mensaje de bienvenida."""
    from fastapi.responses import FileResponse
    index_path = FRONTEND_DIR / "index.html"
    if index_path.exists():
        return FileResponse(index_path)
    return {"message": "GymFix API. Docs: /docs"}
