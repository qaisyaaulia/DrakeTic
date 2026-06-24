class Film:
    def __init__(self, id_film, judul, genre, rating):
        self._idFilm = id_film
        self._judul = judul
        self._genre = genre
        self._rating = float(rating)

    @property
    def idFilm(self): return self._idFilm
    @property
    def judul(self): return self._judul
    @judul.setter
    def judul(self, value): self._judul = value
    @property
    def genre(self): return self._genre
    @genre.setter
    def genre(self, value): self._genre = value
    @property
    def rating(self): return self._rating
    @rating.setter
    def rating(self, value): self._rating = float(value)

    def getDetailFilm(self):
        return f"{self._judul} ({self._genre}) - ★ {self._rating}"