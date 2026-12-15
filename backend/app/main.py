import asyncio
import os
from typing import Literal

import httpx
from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, ValidationError
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from database import get_db
from models import Item, Kategori

load_dotenv()
LLM_MODE = os.environ.get("LLM_MODE", "tiruan")
LLM_BASE_URL = os.environ.get("LLM_BASE_URL", "https://api.openai.com/v1").rstrip("/")
LLM_API_KEY = os.environ.get("LLM_API_KEY", "")
LLM_MODEL = os.environ.get("LLM_MODEL", "gpt-4o-mini")

app = FastAPI(title="API Koleksi Tanaman Hias (UTS)")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class ItemIn(BaseModel):
    judul: str = Field(..., min_length=1)
    kategori: str = Field(..., min_length=1)
    namaLatin: str = Field(..., min_length=1)
    frekuensiSiram: str = Field(..., min_length=1)
    kebutuhanCahaya: str = Field(..., min_length=1)


def _to_dict(item: Item) -> dict:
    return {
        "id": str(item.id),
        "judul": item.judul,
        "kategori": item.kategori_rel.nama,
        "namaLatin": item.nama_latin,
        "frekuensiSiram": item.frekuensi_siram,
        "kebutuhanCahaya": item.kebutuhan_cahaya,
    }


def _get_or_create_kategori(db: Session, nama: str) -> Kategori:
    kat = db.scalar(select(Kategori).where(Kategori.nama == nama))
    if kat is None:
        kat = Kategori(nama=nama)
        db.add(kat)
        db.flush()
    return kat


@app.get("/items")
def daftar_item(db: Session = Depends(get_db)):
    items = db.scalars(select(Item).options(joinedload(Item.kategori_rel)).order_by(Item.id)).all()
    return [_to_dict(i) for i in items]


@app.post("/items", status_code=201)
def tambah_item(payload: ItemIn, db: Session = Depends(get_db)):
    kat = _get_or_create_kategori(db, payload.kategori)
    item = Item(
        kategori_id=kat.id,
        judul=payload.judul,
        nama_latin=payload.namaLatin,
        frekuensi_siram=payload.frekuensiSiram,
        kebutuhan_cahaya=payload.kebutuhanCahaya,
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    return _to_dict(item)


@app.put("/items/{item_id}")
def ubah_item(item_id: int, payload: ItemIn, db: Session = Depends(get_db)):
    item = db.scalar(select(Item).options(joinedload(Item.kategori_rel)).where(Item.id == item_id))
    if item is None:
        raise HTTPException(status_code=404, detail="Item tidak ditemukan")
    kat = _get_or_create_kategori(db, payload.kategori)
    item.kategori_id = kat.id
    item.judul = payload.judul
    item.nama_latin = payload.namaLatin
    item.frekuensi_siram = payload.frekuensiSiram
    item.kebutuhan_cahaya = payload.kebutuhanCahaya
    db.commit()
    db.refresh(item)
    return _to_dict(item)


@app.delete("/items/{item_id}", status_code=204)
def hapus_item(item_id: int, db: Session = Depends(get_db)):
    item = db.get(Item, item_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Item tidak ditemukan")
    db.delete(item)
    db.commit()
    return None


class SaranTanamanIn(BaseModel):
    judul: str = Field(..., min_length=2, max_length=150)
    namaLatin: str = Field(default="", max_length=150)


class SaranTanamanOut(BaseModel):
    kategori: Literal["Tanaman Hias Daun", "Tanaman Hias Bunga", "Tanaman Hias Merambat"]
    frekuensiSiram: str = Field(..., min_length=3)
    kebutuhanCahaya: Literal["Rendah", "Sedang", "Tinggi"]


@app.post("/items/saran-ai", response_model=SaranTanamanOut)
async def saran_ai_tanaman(payload: SaranTanamanIn):
    if LLM_MODE == "tiruan":
        await asyncio.sleep(2)
        return SaranTanamanOut(
            kategori="Tanaman Hias Daun",
            frekuensiSiram="2 Kali Seminggu",
            kebutuhanCahaya="Sedang",
        )
    sistem = (
        "Berikan saran kategori, frekuensiSiram, dan kebutuhanCahaya untuk tanaman hias "
        'dalam JSON valid: {"kategori": "Tanaman Hias Daun|Tanaman Hias Bunga|Tanaman Hias Merambat", '
        '"frekuensiSiram": "...", "kebutuhanCahaya": "Rendah|Sedang|Tinggi"}. Jawab hanya JSON.'
    )
    isi = f"Nama tanaman: {payload.judul}. Nama Latin: {payload.namaLatin}"
    headers = {"Authorization": f"Bearer {LLM_API_KEY}", "Content-Type": "application/json"}
    body = {
        "model": LLM_MODEL,
        "messages": [{"role": "system", "content": sistem}, {"role": "user", "content": isi}],
    }
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            res = await client.post(f"{LLM_BASE_URL}/chat/completions", headers=headers, json=body)
            res.raise_for_status()
        konten = res.json()["choices"][0]["message"]["content"]
        return SaranTanamanOut.model_validate_json(konten)
    except (httpx.HTTPError, KeyError, IndexError, ValidationError) as err:
        raise HTTPException(status_code=502, detail=f"Gagal memproses respons AI: {err}")
