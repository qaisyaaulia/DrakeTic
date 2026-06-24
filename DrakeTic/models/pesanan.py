from abc import ABC, abstractmethod
from exceptions.custom_exceptions import InsufficientSaldoException

class Pesanan(ABC):  # Abstract Class
    def __init__(self, id_pesanan, jadwal_obj):
        self.idPesanan = id_pesanan
        self.jadwal = jadwal_obj
        self.statusBayar = False

    @abstractmethod
    def hitungTotal(self):
        pass

    def konfirmasiPembayaran(self):
        self.statusBayar = True

    @staticmethod
    def format_rupiah(nominal):
        """Static method untuk utilitas konversi format mata uang."""
        return f"Rp {nominal:,.0f}".replace(",", ".")


class PesananIndividu(Pesanan):  # Inheritance
    def __init__(self, id_pesanan, jadwal_obj, kursi_obj, pembeli_user):
        super().__init__(id_pesanan, jadwal_obj)
        self.kursiDipilih = kursi_obj
        self.pembeli = pembeli_user

    def hitungTotal(self):  # Polymorphism (Override)
        return self.kursiDipilih.getHarga()


class PesananGrup(Pesanan):  # Inheritance
    def __init__(self, id_pesanan, jadwal_obj):
        super().__init__(id_pesanan, jadwal_obj)
        self.listAnggota = {}  # Map<User, Kursi>
        self.statusPembayaranAnggota = {}  # Map<User, Boolean>

    def tambahAnggota(self, user, kursi):
        self.listAnggota[user] = kursi
        self.statusPembayaranAnggota[user] = False

    def hitungTotal(self):  # Polymorphism (Override)
        return sum(kursi.getHarga() for kursi in self.listAnggota.values())

    def bayarBagian(self, user):
        if user in self.listAnggota:
            biaya = self.listAnggota[user].getHarga()
            if user.saldo < biaya:
                raise InsufficientSaldoException(
                    f"Saldo {user.nama} tidak cukup untuk bayar split bill sebesar {Pesanan.format_rupiah(biaya)}!"
                )
            user.saldo -= biaya
            self.statusPembayaranAnggota[user] = True

    def cekSemuaLunas(self):
        if not self.statusPembayaranAnggota:
            return False
        return all(self.statusPembayaranAnggota.values())