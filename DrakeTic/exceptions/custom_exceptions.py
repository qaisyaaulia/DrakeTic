class InsufficientSaldoException(Exception):
    """Exception jika saldo user tidak mencukupi saat bayar tiket/patungan."""
    pass

class SeatNotAvailableException(Exception):
    """Exception jika kursi yang dipilih ternyata sudah dipesan."""
    pass

class ValidationException(Exception):
    """Exception jika validasi input dari user tidak sesuai standar."""
    pass