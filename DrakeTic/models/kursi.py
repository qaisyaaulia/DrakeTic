class Kursi:
    def __init__(self, nomor_kursi, harga=50000.0):
        self.nomorKursi = nomor_kursi
        self._isAvailable = True
        self._harga = harga

    def setAvailable(self, status):
        self._isAvailable = status

    def getHarga(self):
        return self._harga

    @property
    def isAvailable(self):
        return self._isAvailable