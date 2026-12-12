from sqlalchemy import ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from database import Base


class Kategori(Base):
    __tablename__ = "kategori"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    nama: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)

    items: Mapped[list["Item"]] = relationship(back_populates="kategori_rel")


class Item(Base):
    __tablename__ = "item"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    kategori_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("kategori.id", ondelete="RESTRICT"), nullable=False
    )
    judul: Mapped[str] = mapped_column(String(150), nullable=False)
    nama_latin: Mapped[str] = mapped_column(String(150), nullable=False)
    frekuensi_siram: Mapped[str] = mapped_column(String(100), nullable=False)
    kebutuhan_cahaya: Mapped[str] = mapped_column(String(50), nullable=False)

    kategori_rel: Mapped["Kategori"] = relationship(back_populates="items")
