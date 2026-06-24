from models.kursi import Kursi
from exceptions.custom_exceptions import SeatNotAvailableException

class JadwalTayang:
    def __init__(self, id_jadwal, waktu_tayang, film_obj):
        self._idJadwal = id_jadwal
        self._waktuTayang = waktu_tayang
        self.film = film_obj  # Aggregation
        # Composition: Instansiasi otomatis daftar kursi milik jadwal ini
        self._daftarKursi = [Kursi(f"{baris}{kolom}") for baris in ["A", "B", "C"] for kolom in range(1, 6)]

    def tampilkanKursiKosong(self):
        return [k.nomorKursi for k in self._daftarKursi if k.isAvailable]

    def bookingKursi(self, no_kursi):
        for k in self._daftarKursi:
            if k.nomorKursi == no_kursi:
                if not k.isAvailable:
                    raise SeatNotAvailableException(f"Maaf, Kursi {no_kursi} sudah ter-booking!")
                k.setAvailable(False)
                return k
        return None