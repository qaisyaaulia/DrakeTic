class RecommendationEngine:
    def __init__(self, database_film):
        self._databaseFilm = database_film

    def getRekomendasi(self, user1, user2=None):
        """
        Simulasi Method Overloading.
        user2=None -> Rekomendasi Personal.
        user2 diisi -> Matchmaking Berdua (Irisan Minat).
        """
        if user2 is None:
            pref = user1.getPreferensi()
            return [f for f in self._databaseFilm if f.genre in pref]
        else:
            pref1 = set(user1.getPreferensi())
            pref2 = set(user2.getPreferensi())
            irisan = pref1.intersection(pref2)
            if irisan:
                return [f for f in self._databaseFilm if f.genre in irisan]
            return [f for f in self._databaseFilm if f.genre in pref1.union(pref2)]