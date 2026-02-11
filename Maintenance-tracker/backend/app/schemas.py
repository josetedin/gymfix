"""Schemas Pydantic para request/response de la API."""
from datetime import datetime
from typing import List, Literal, Optional

from pydantic import BaseModel, Field


# --- Sede ---
class SedeBase(BaseModel):
    nombre: str
    direccion: str


class SedeCreate(SedeBase):
    pass


class SedeRead(SedeBase):
    id: int

    class Config:
        from_attributes = True


# --- Maquina ---
class MaquinaBase(BaseModel):
    nombre: str
    marca: str
    estado: str = "operativa"
    codigo_interno: str
    sede_id: int


class MaquinaCreate(BaseModel):
    nombre: str
    marca: str
    estado: str = "operativa"
    sede_id: int


class MaquinaRead(MaquinaBase):
    id: int

    class Config:
        from_attributes = True


# --- ReporteRotura / ReporteFalla ---
# Modelo para crear reporte: solo maquina_id, fallas (lista), gravedad (string).
# En DB se guarda tipo_falla = ",".join(fallas) y nivel_gravedad = gravedad.
NivelGravedad = Literal["critica", "media", "baja"]


class ReporteFalla(BaseModel):
    """Body del POST /api/reportes: maquina_id, fallas, gravedad y descripcion (incluye texto de 'Otro')."""
    maquina_id: int
    fallas: List[str] = []
    gravedad: str = "media"
    descripcion: str = "Sin descripción"


class ReporteRoturaBase(BaseModel):
    maquina_id: int
    descripcion: str
    tipo_falla: str
    nivel_gravedad: str
    estado: str = "pendiente"


class ReporteRoturaCreate(BaseModel):
    """Alias compatible con ReporteFalla."""
    maquina_id: int
    fallas: List[str] = []
    gravedad: str = "media"


class ReporteRoturaRead(ReporteRoturaBase):
    id: int
    fecha_reporte: Optional[datetime] = None

    class Config:
        from_attributes = True


class ReporteResumen(BaseModel):
    """Detalle de un reporte para mostrar en Inicio/Máquinas."""
    descripcion: str
    tipo_falla: str
    nivel_gravedad: str
    fecha_reporte: Optional[datetime] = None


class MaquinaPendienteReparar(BaseModel):
    """Resumen de una máquina pendiente de reparar (para pantalla Inicio)."""
    maquina_id: int
    codigo_interno: str
    nombre: str
    marca: str
    nivel_gravedad: str
    fecha_reporte: Optional[datetime] = None
    reportes: list[ReporteResumen] = []

    class Config:
        from_attributes = True


# --- MantenimientoPreventivo ---
class MantenimientoPreventivoBase(BaseModel):
    maquina_id: int
    fecha_programada: datetime
    descripcion: Optional[str] = None
    recurrencia: Optional[str] = None
    completado: bool = False


class MantenimientoPreventivoCreate(BaseModel):
    maquina_id: int
    fecha_programada: datetime
    descripcion: Optional[str] = None
    recurrencia: Optional[str] = None  # mensual, trimestral, semestral, anual


class MantenimientoPreventivoRead(MantenimientoPreventivoBase):
    id: int
    fecha_completado: Optional[datetime] = None

    class Config:
        from_attributes = True


class MantenimientoVencidoRead(BaseModel):
    """Mantenimiento preventivo vencido para Inicio."""
    id: int
    maquina_id: int
    codigo_interno: str
    nombre: str
    marca: str
    fecha_programada: Optional[datetime] = None
    descripcion: Optional[str] = None
    recurrencia: Optional[str] = None


class MantenimientoCompletado(BaseModel):
    completado: bool = True
