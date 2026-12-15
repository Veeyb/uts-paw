import { useRef, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import useKoleksi from '../hooks/useKoleksi.js'
import './Tambah.css'

const AWAL = {
  judul: '',
  kategori: 'Tanaman Hias Daun',
  namaLatin: '',
  frekuensiSiram: '',
  kebutuhanCahaya: 'Sedang',
}

export default function Tambah() {
  const { tambah } = useKoleksi()
  const navigate = useNavigate()
  const [form, setForm] = useState(AWAL)
  const [galat, setGalat] = useState('')
  const [memuatAi, setMemuatAi] = useState(false)
  const [galatAi, setGalatAi] = useState('')
  const [dibuatAi, setDibuatAi] = useState(false)
  const abortRef = useRef(null)

  const ubah = (e) => setForm({ ...form, [e.target.name]: e.target.value })

  const mintaSaranAi = async () => {
    if (form.judul.trim().length < 2) {
      setGalatAi('Isi judul tanaman minimal 2 karakter sebelum meminta saran AI.')
      return
    }
    setGalatAi('')
    setMemuatAi(true)
    const controller = new AbortController()
    abortRef.current = controller

    try {
      const res = await fetch('http://127.0.0.1:8000/items/saran-ai', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ judul: form.judul.trim(), namaLatin: form.namaLatin.trim() }),
        signal: controller.signal,
      })
      if (!res.ok) throw new Error(`Gagal meminta saran AI (status ${res.status})`)
      const saran = await res.json()
      setForm((prev) => ({
        ...prev,
        kategori: saran.kategori,
        frekuensiSiram: saran.frekuensiSiram,
        kebutuhanCahaya: saran.kebutuhanCahaya,
      }))
      setDibuatAi(true)
    } catch (err) {
      if (err.name === 'AbortError') {
        setGalatAi('Permintaan saran AI dibatalkan.')
      } else {
        setGalatAi(err.message)
      }
    } finally {
      setMemuatAi(false)
      abortRef.current = null
    }
  }

  const batalAi = () => abortRef.current?.abort()

  const simpan = async (e) => {
    e.preventDefault()
    if (form.judul.trim().length < 3) {
      setGalat('Judul wajib diisi, minimal 3 karakter.')
      return
    }
    await tambah({ ...form, judul: form.judul.trim() })
    navigate('/koleksi')
  }

  return (
    <form className="formulir" onSubmit={simpan} noValidate>
      <h1>Tambah Tanaman</h1>

      <label htmlFor="judul">Judul</label>
      <input id="judul" name="judul" value={form.judul} onChange={ubah} placeholder="Nama Tanaman" />
      {galat && <p role="alert">{galat}</p>}

      <div>
        <button type="button" onClick={mintaSaranAi} disabled={memuatAi}>
          {memuatAi ? 'Meminta Saran AI...' : 'Saran AI'}
        </button>
        {memuatAi && (
          <button type="button" onClick={batalAi}>
            Batalkan
          </button>
        )}
      </div>
      {memuatAi && <p>Sedang memproses saran AI (perkiraan 3–5 detik)...</p>}
      {galatAi && <p role="alert">{galatAi}</p>}
      {dibuatAi && <p><strong>Dibuat AI</strong> — silakan edit jika perlu sebelum disimpan.</p>}

      <label htmlFor="kategori">Kategori</label>
      <select id="kategori" name="kategori" value={form.kategori} onChange={ubah}>
        <option value="Tanaman Hias Daun">Tanaman Hias Daun</option>
        <option value="Tanaman Hias Bunga">Tanaman Hias Bunga</option>
        <option value="Tanaman Hias Merambat">Tanaman Hias Merambat</option>
        <option value="Tanaman Hias Semak">Tanaman Hias Semak</option>
        <option value="Tanaman Hias Kaktus">Tanaman Hias Kaktus</option>
        <option value="Tanaman Hias Bonsai">Tanaman Hias Bonsai</option>
      </select>

      <label htmlFor="namaLatin">Nama Latin</label>
      <input id="namaLatin" name="namaLatin" value={form.namaLatin} onChange={ubah} placeholder="Masukkan Nama Latin Tanaman" />

      <label htmlFor="frekuensiSiram">Frekuensi Siram</label>
      <input id="frekuensiSiram" name="frekuensiSiram" value={form.frekuensiSiram} onChange={ubah} placeholder="Contoh: 1 Kali Seminggu" />

      <label htmlFor="kebutuhanCahaya">Kebutuhan Cahaya</label>
      <select id="kebutuhanCahaya" name="kebutuhanCahaya" value={form.kebutuhanCahaya} onChange={ubah}>
        <option value="Rendah">Rendah</option>
        <option value="Sedang">Sedang</option>
        <option value="Tinggi">Tinggi</option>
      </select>

      <button type="submit">Simpan</button>
    </form>
  )
}