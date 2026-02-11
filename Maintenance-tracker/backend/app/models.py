"""Modelos SQLAlchemy para GymFix."""
from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from .database import Base


class Sede(Base):
    """Sede del gimnasio."""
    __tablename__ = "sedes"

    id = Column(Integer, primary_key=True, index=True)
    nombre = Column(String(120), nullable=False)
    direccion = Column(String(200), nullable=False)

    maquinas = relationship("Maquina", back_populates="sede")


class Maquina(Base):
    """Máquina del gimnasio."""
    __tablename__ = "maquinas"

    id = Column(Integer, primary_key=True, index=True)
    codigo_interno = Column(String(50), unique=True, nullable=False, index=True)  # ej: MAQ-001
    nombre = Column(String(100), nullable=False)
    marca = Column(String(80), nullable=False)
    estado = Column(String(30), nullable=False, default="operativa")  # operativa, en_reparacion, fuera_de_servicio
    sede_id = Column(Integer, ForeignKey("sedes.id"), nullable=False)

    sede = relationship("Sede", back_populates="maquinas")
    reportes = relationship("ReporteRotura", back_populates="maquina")
    mantenimientos = relationship("MantenimientoPreventivo", back_populates="maquina")


# Fallas comunes y niveles de gravedad (valores permitidos en BD)
TIPOS_FALLA = ("cables", "ruidos", "pantalla", "tapiceria", "otros")
NIVELES_GRAVEDAD = ("critica", "media", "baja")  # Inutilizada, Funcionamiento incómodo, Falla estética


class ReporteRotura(Base):
    """Reporte de rotura de una máquina."""
    __tablename__ = "reportes_rotura"

    id = Column(Integer, primary_key=True, index=True)
    maquina_id = Column(Integer, ForeignKey("maquinas.id"), nullable=False)
    descripcion = Column(Text, nullable=False)
    tipo_falla = Column(String(120), nullable=False)  # ej. cables_poleas,ruido_extrano (varios separados por coma)
    nivel_gravedad = Column(String(30), nullable=False)  # critica, media, baja
    fecha_reporte = Column(DateTime(timezone=True), server_default=func.now())
    estado = Column(String(30), nullable=False, default="pendiente")  # pendiente, en_reparacion, resuelto

    maquina = relationship("Maquina", back_populates="reportes")


class MantenimientoPreventivo(Base):
    """Mantenimiento preventivo programado (no correctivo)."""
    __tablename__ = "mantenimientos_preventivos"

    id = Column(Integer, primary_key=True, index=True)
    maquina_id = Column(Integer, ForeignKey("maquinas.id"), nullable=False)
    fecha_programada = Column(DateTime(timezone=True), nullable=False)
    descripcion = Column(Text, nullable=True)
    recurrencia = Column(String(20), nullable=True)  # mensual, trimestral, semestral, anual o null (único)
    completado = Column(Boolean, nullable=False, default=False)
    fecha_completado = Column(DateTime(timezone=True), nullable=True)

    maquina = relationship("Maquina", back_populates="mantenimientos")
