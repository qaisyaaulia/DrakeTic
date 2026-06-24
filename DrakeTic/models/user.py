import random
from exceptions.custom_exceptions import ValidationException

class User:
    total_users = 0

    def __init__(self, id_user, nama, saldo, preferensi_genre):
        self.idUser = id_user
        self.nama = nama
        self.saldo = float(saldo)
        self._preferensiGenre = preferensi_genre  # Encapsulation
        User.total_users += 1

    @classmethod
    def create_default_user(cls, nama, genre_list):
        """Class method untuk mendaftarkan user baru dengan ID otomatis."""
        generated_id = f"USR-{random.randint(100, 999)}"
        return cls(generated_id, nama, 0.0, genre_list)

    def topUp(self, jumlah):
        if jumlah <= 0:
            raise ValidationException("Jumlah top-up harus lebih besar dari Rp 0!")
        self.saldo += jumlah

    def getPreferensi(self):
        return self._preferensiGenre