# ═══════════════════════════════════════════════════════════════
#  streaming.py — Backend di DleoStreaming
#
#  Contiene:
#  - Configurazione API (TMDB, YouTube)
#  - Classi OOP (Utente, ContenutoMultimediale, Film, SerieTV,
#    Episodio, Stagione)
#  - Funzioni di accesso alle API esterne
#  - Persistenza dati (carica/salva JSON)
# ═══════════════════════════════════════════════════════════════

import json
import bcrypt
import requests
from datetime import datetime


# ───────────────────────────────────────────────────────────────
#  CONFIGURAZIONE API
# ───────────────────────────────────────────────────────────────

# TMDB — usato per poster, info film, autocompletamento
API_KEY  = "ddaed99d432fead12359ce95093c8c09"
BASE_URL = "https://api.themoviedb.org/3"
IMG_URL  = "https://image.tmdb.org/t/p/w500"   # prefisso per le immagini TMDB

# YouTube — usato per cercare trailer quando non c'è un video diretto
YOUTUBE_API_KEY = "AIzaSyBTfskgBCkJwTPFXkGB1KtEJhb-O5jnI0s"
YOUTUBE_BASE    = "https://www.googleapis.com/youtube/v3"

# Credenziali admin hardcoded — l'admin è unico e non si registra
# La password è hashata con bcrypt per sicurezza
ADMIN_USERNAME = "admin"
ADMIN_PASSWORD = "$2b$12$A7k4UqkXv7.YgZ/wyZrEDehsuh3yijyUwFFvl2vDrghodD9qlaRWe"


# ───────────────────────────────────────────────────────────────
#  UTILITY PASSWORD
# ───────────────────────────────────────────────────────────────

def hash_password(password: str) -> str:
    """Trasforma una password in chiaro in hash bcrypt sicuro."""
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


def verifica_admin(password: str) -> bool:
    """Verifica se la password corrisponde a quella dell'admin hardcoded."""
    return bcrypt.checkpw(password.encode(), ADMIN_PASSWORD.encode())


# ───────────────────────────────────────────────────────────────
#  API YOUTUBE
# ───────────────────────────────────────────────────────────────

def cerca_youtube(titolo: str) -> tuple:
    """
    Cerca il trailer di un film/serie su YouTube.
    Usata nel player del cliente quando non c'è un video_url diretto.
    Ritorna (video_id, titolo_video) oppure (None, None) se non trovato.
    """
    try:
        r = requests.get(
            f"{YOUTUBE_BASE}/search",
            params={
                "key":        YOUTUBE_API_KEY,
                "q":          f"{titolo} trailer ufficiale",
                "part":       "snippet",
                "type":       "video",
                "maxResults": 1,
            },
            timeout=5
        )
        data = r.json()
        if data.get("items"):
            item = data["items"][0]
            return item["id"]["videoId"], item["snippet"]["title"]
    except:
        pass
    return None, None


# ───────────────────────────────────────────────────────────────
#  API TMDB
# ───────────────────────────────────────────────────────────────

def get_poster(titolo: str) -> str:
    """
    Cerca il poster di un film/serie su TMDB.
    Usata nelle card del catalogo cliente e admin.
    Ritorna l'URL dell'immagine o un placeholder se non trovato.
    """
    try:
        r = requests.get(
            f"{BASE_URL}/search/multi",
            params={"api_key": API_KEY, "query": titolo},
            timeout=5
        )
        data = r.json()
        if data["results"]:
            poster_path = data["results"][0].get("poster_path")
            if poster_path:
                return IMG_URL + poster_path
    except:
        pass
    return f"https://placehold.co/200x280/1c1c1e/636366?text={titolo[:10].replace(' ', '+')}"


def cerca_tmdb_suggerimenti(query: str) -> list:
    """
    Cerca film e serie su TMDB in base a una query testuale.
    Usata per l'autocompletamento nei form Aggiungi e Proponi.
    Ritorna lista di dizionari con: titolo, anno, poster, voto, tipo.
    """
    try:
        r = requests.get(
            f"{BASE_URL}/search/multi",
            params={"api_key": API_KEY, "query": query, "language": "it-IT"},
            timeout=5
        )
        data      = r.json()
        risultati = []
        for item in data.get("results", [])[:6]:
            tipo = item.get("media_type", "movie")
            if tipo not in ("movie", "tv"):
                continue
            titolo = item.get("title") or item.get("name") or ""
            anno   = (item.get("release_date") or item.get("first_air_date") or "")[:4]
            poster = IMG_URL + item["poster_path"] if item.get("poster_path") else None
            voto   = round(item.get("vote_average", 0), 1)
            risultati.append({
                "titolo": titolo,
                "anno":   anno,
                "poster": poster,
                "voto":   voto,
                "tipo":   "film" if tipo == "movie" else "serie",
            })
        return risultati
    except:
        return []


def cerca_info_tmdb(titolo: str) -> dict:
    """
    Recupera le informazioni complete di un film o serie da TMDB.
    Usata per precompilare tutti i campi del form quando si seleziona
    un suggerimento TMDB.
    Ritorna dizionario con: tipo, titolo, anno, genere, durata,
    stagioni, episodi, poster, trama, voto.
    """
    try:
        # prova prima come film
        r = requests.get(
            f"{BASE_URL}/search/movie",
            params={"api_key": API_KEY, "query": titolo, "language": "it-IT"},
            timeout=5
        )
        data = r.json()
        if data.get("results"):
            item     = data["results"][0]
            movie_id = item["id"]
            r2       = requests.get(f"{BASE_URL}/movie/{movie_id}",
                params={"api_key": API_KEY, "language": "it-IT"}, timeout=5)
            det    = r2.json()
            generi = ", ".join([g["name"] for g in det.get("genres", [])])
            return {
                "tipo":   "film",
                "titolo": det.get("title", titolo),
                "anno":   (det.get("release_date") or "")[:4],
                "genere": generi or "Sconosciuto",
                "durata": det.get("runtime", 0),
                "poster": IMG_URL + det["poster_path"] if det.get("poster_path") else None,
                "trama":  det.get("overview", ""),
                "voto":   round(det.get("vote_average", 0), 1),
            }

        # se non è un film cerca come serie TV
        r = requests.get(
            f"{BASE_URL}/search/tv",
            params={"api_key": API_KEY, "query": titolo, "language": "it-IT"},
            timeout=5
        )
        data = r.json()
        if data.get("results"):
            item    = data["results"][0]
            show_id = item["id"]
            r2      = requests.get(f"{BASE_URL}/tv/{show_id}",
                params={"api_key": API_KEY, "language": "it-IT"}, timeout=5)
            det    = r2.json()
            generi = ", ".join([g["name"] for g in det.get("genres", [])])
            return {
                "tipo":     "serie",
                "titolo":   det.get("name", titolo),
                "anno":     (det.get("first_air_date") or "")[:4],
                "genere":   generi or "Sconosciuto",
                "stagioni": det.get("number_of_seasons", 1),
                "episodi":  det.get("number_of_episodes", 1),
                "poster":   IMG_URL + det["poster_path"] if det.get("poster_path") else None,
                "trama":    det.get("overview", ""),
                "voto":     round(det.get("vote_average", 0), 1),
            }
    except:
        pass
    return None


# ───────────────────────────────────────────────────────────────
#  CLASSI UTENTE
#  Gerarchia: Utente (base) → Cliente, Amministratore
# ───────────────────────────────────────────────────────────────

class Utente:
    """
    Classe base per tutti gli utenti del sistema.
    Dimostra i tre livelli di accesso OOP:
      - username:    pubblico  (accessibile direttamente)
      - _email:      protetto  (convenzione: non modificare dall'esterno)
      - __password:  privato   (name mangling Python → _Utente__password)
    """

    def __init__(self, username: str, email: str, password: str):
        self.username          = username        # pubblico
        self._email            = email           # protetto
        self.__password        = password        # privato (hash bcrypt)
        self.preferiti         = {}              # { titolo: "da vedere" | "visto" }
        self.tentativi_falliti = 0               # contatore per il sistema di blocco
        self.bloccato_fino     = 0               # timestamp Unix fino a cui è bloccato
        self.livello_blocco    = 0               # aumenta ad ogni blocco (tempo esponenziale)
        self.notifiche         = []              # lista notifiche proposte approvate/rifiutate
        self.ultima_proposta   = ""              # data ultima proposta (YYYY-MM-DD)

    # ── getter ──
    def get_email(self) -> str:
        return self._email

    def get_password(self) -> str:
        """Restituisce la password hashata (non in chiaro)."""
        return self.__password

    # ── setter ──
    def set_email(self, nuova_email: str):
        """Setter con validazione: accetta solo email con @ e punto."""
        if "@" in nuova_email and "." in nuova_email:
            self._email = nuova_email
        else:
            print("  email non valida")

    def verifica_password(self, password: str) -> bool:
        """
        Confronta la password in chiaro con l'hash salvato usando bcrypt.
        Non espone mai la password originale.
        """
        try:
            return bcrypt.checkpw(password.encode(), self.__password.encode())
        except:
            return False

    def to_dict(self) -> dict:
        """Serializza l'utente in dizionario per il salvataggio JSON."""
        return {
            "username":          self.username,
            "email":             self._email,
            "password":          self.__password,
            "preferiti":         self.preferiti,
            "tentativi_falliti": self.tentativi_falliti,
            "bloccato_fino":     self.bloccato_fino,
            "livello_blocco":    self.livello_blocco,
            "notifiche":         self.notifiche,
            "ultima_proposta":   self.ultima_proposta,
        }


class Cliente(Utente):
    """
    Utente con ruolo cliente.
    Può sfogliare il catalogo, gestire preferiti e proporre contenuti.
    Eredita tutti i metodi di Utente.
    """
    def __init__(self, username: str, email: str, password: str):
        super().__init__(username, email, password)
        self.ruolo = "cliente"


class Amministratore(Utente):
    """
    Utente admin — esiste uno solo, con credenziali hardcoded.
    Non si registra tramite l'interfaccia normale.
    Override di verifica_password per usare l'hash hardcoded.
    """
    def __init__(self):
        super().__init__(ADMIN_USERNAME, "admin@dleostreaming.it", ADMIN_PASSWORD)
        self.ruolo = "admin"

    def verifica_password(self, password: str) -> bool:
        """Override: verifica contro la password hardcoded."""
        return bcrypt.checkpw(password.encode(), ADMIN_PASSWORD.encode())


# ───────────────────────────────────────────────────────────────
#  CLASSI CONTENUTO MULTIMEDIALE
#  Gerarchia: ContenutoMultimediale (base) → Film, SerieTV
#             SerieTV contiene: lista di Stagione
#             Stagione contiene: lista di Episodio
# ───────────────────────────────────────────────────────────────

class ContenutoMultimediale:
    """
    Classe base per tutti i contenuti del catalogo.
    Implementa overload operatori per confronto e uguaglianza.
    """

    def __init__(self, titolo: str, anno: int, genere: str):
        self.titolo  = titolo
        self.anno    = anno
        self.genere  = genere
        self.rating  = {}   # { username: voto (1-5) } — voti degli utenti

    def mostra_dettagli(self):
        """Override nelle classi figlie per stampare info specifiche."""
        print(f"  [{self.titolo}] - {self.genere} ({self.anno})")

    def __gt__(self, altro) -> bool:
        """Overload >: confronta due contenuti per anno di uscita."""
        return self.anno > altro.anno

    def __eq__(self, altro) -> bool:
        """Overload ==: due contenuti sono uguali se hanno lo stesso titolo."""
        return self.titolo.lower() == altro.titolo.lower()

    def media_rating(self) -> float:
        """Calcola la media dei voti degli utenti (0 se nessun voto)."""
        if not self.rating:
            return 0
        return round(sum(self.rating.values()) / len(self.rating), 1)

    def to_dict(self) -> dict:
        return {
            "titolo": self.titolo,
            "anno":   self.anno,
            "genere": self.genere,
            "rating": self.rating,
        }


class Episodio:
    """
    Singolo episodio di una SerieTV.
    Contiene titolo, durata, descrizione e URL del video diretto.
    """

    def __init__(self, numero: int, titolo: str, durata: int,
                 descrizione: str = "", video_url: str = ""):
        self.numero      = numero
        self.titolo      = titolo
        self.durata      = durata        # in minuti
        self.descrizione = descrizione
        self.video_url   = video_url     # URL diretto per la riproduzione

    def mostra_dettagli(self):
        print(f"    Ep.{self.numero} - {self.titolo} | {self.durata} min")
        if self.descrizione:
            print(f"    {self.descrizione}")

    def to_dict(self) -> dict:
        return {
            "numero":      self.numero,
            "titolo":      self.titolo,
            "durata":      self.durata,
            "descrizione": self.descrizione,
            "video_url":   self.video_url,
        }


class Stagione:
    """
    Stagione di una SerieTV — contiene una lista di Episodio.
    """

    def __init__(self, numero: int, episodi: list = None):
        self.numero  = numero
        self.episodi = episodi or []

    def aggiungi_episodio(self, episodio: Episodio):
        self.episodi.append(episodio)

    def mostra_dettagli(self):
        print(f"  Stagione {self.numero} — {len(self.episodi)} episodi")
        for ep in self.episodi:
            ep.mostra_dettagli()

    def to_dict(self) -> dict:
        return {
            "numero":  self.numero,
            "episodi": [ep.to_dict() for ep in self.episodi],
        }


class Film(ContenutoMultimediale):
    """
    Film, Documentario o Cortometraggio.
    Il campo 'sottotipo' distingue: "film" | "documentario" | "cortometraggio".
    Eredita rating e operatori da ContenutoMultimediale.
    """

    def __init__(self, titolo: str, anno: int, genere: str, durata: int,
                 descrizione: str = "", regista: str = "", cast: str = "",
                 paese: str = "", eta: str = "Per tutti",
                 poster_url: str = "", banner_url: str = "", video_url: str = "",
                 risoluzione: str = "1080p", lingua: str = "Italiano",
                 sottotitoli: list = None, tag: list = None,
                 sottotipo: str = "film"):
        super().__init__(titolo, anno, genere)
        self.durata      = durata        # in minuti
        self.descrizione = descrizione
        self.regista     = regista
        self.cast        = cast
        self.paese       = paese
        self.eta         = eta           # es. "VM14", "Per tutti", "18+"
        self.poster_url  = poster_url
        self.banner_url  = banner_url
        self.video_url   = video_url     # URL diretto per la riproduzione
        self.risoluzione = risoluzione   # es. "4K", "1080p"
        self.lingua      = lingua
        self.sottotitoli = sottotitoli or []
        self.tag         = tag or []
        self.sottotipo   = sottotipo     # distingue film da documentario/cortometraggio

    def mostra_dettagli(self):
        """Override: stampa anche durata e tipo specifico."""
        icone = {"film": "🎬", "documentario": "🎥", "cortometraggio": "🎞"}
        icona = icone.get(self.sottotipo, "🎬")
        print(f"  {icona} [{self.titolo}] - {self.genere} ({self.anno}) | {self.durata} min | {self.eta}")
        if self.regista:
            print(f"     Regia: {self.regista}")

    def to_dict(self) -> dict:
        d = super().to_dict()
        d.update({
            "tipo":        "film",
            "sottotipo":   self.sottotipo,
            "durata":      self.durata,
            "descrizione": self.descrizione,
            "regista":     self.regista,
            "cast":        self.cast,
            "paese":       self.paese,
            "eta":         self.eta,
            "poster_url":  self.poster_url,
            "banner_url":  self.banner_url,
            "video_url":   self.video_url,
            "risoluzione": self.risoluzione,
            "lingua":      self.lingua,
            "sottotitoli": self.sottotitoli,
            "tag":         self.tag,
        })
        return d


class SerieTV(ContenutoMultimediale):
    """
    Serie TV con struttura stagioni → episodi.
    num_stagioni e num_episodi sono contatori totali.
    stagioni è la lista di oggetti Stagione con gli episodi effettivi.
    """

    def __init__(self, titolo: str, anno: int, genere: str,
                 num_stagioni: int, num_episodi: int,
                 descrizione: str = "", regista: str = "", cast: str = "",
                 paese: str = "", eta: str = "Per tutti",
                 poster_url: str = "", banner_url: str = "", video_url: str = "",
                 risoluzione: str = "1080p", lingua: str = "Italiano",
                 sottotitoli: list = None, tag: list = None):
        super().__init__(titolo, anno, genere)
        self.num_stagioni = num_stagioni
        self.num_episodi  = num_episodi
        self.descrizione  = descrizione
        self.regista      = regista
        self.cast         = cast
        self.paese        = paese
        self.eta          = eta
        self.poster_url   = poster_url
        self.banner_url   = banner_url
        self.video_url    = video_url
        self.risoluzione  = risoluzione
        self.lingua       = lingua
        self.sottotitoli  = sottotitoli or []
        self.tag          = tag or []
        self.stagioni     = []           # lista di oggetti Stagione

    def mostra_dettagli(self):
        """Override: stampa stagioni, episodi e info aggiuntive."""
        print(f"  📺 [{self.titolo}] - {self.genere} ({self.anno}) | {self.num_stagioni} stagioni, {self.num_episodi} ep.")
        if self.regista:
            print(f"     Creatore: {self.regista}")
        for s in self.stagioni:
            s.mostra_dettagli()

    def to_dict(self) -> dict:
        d = super().to_dict()
        d.update({
            "tipo":          "serie",
            "stagioni":      self.num_stagioni,
            "episodi":       self.num_episodi,
            "descrizione":   self.descrizione,
            "regista":       self.regista,
            "cast":          self.cast,
            "paese":         self.paese,
            "eta":           self.eta,
            "poster_url":    self.poster_url,
            "banner_url":    self.banner_url,
            "video_url":     self.video_url,
            "risoluzione":   self.risoluzione,
            "lingua":        self.lingua,
            "sottotitoli":   self.sottotitoli,
            "tag":           self.tag,
            "dati_stagioni": [s.to_dict() for s in self.stagioni],
        })
        return d


# ───────────────────────────────────────────────────────────────
#  PERSISTENZA DATI
#  I dati vengono salvati in tre file JSON:
#   - utenti.json          → lista utenti registrati
#   - catalogo.json        → lista contenuti approvati
#   - attesa.json          → proposte in attesa di approvazione admin
# ───────────────────────────────────────────────────────────────

def carica_utenti() -> list:
    """
    Deserializza gli utenti dal file JSON e istanzia oggetti Utente.
    Usa __dict__ per aggirare il name mangling della password privata.
    """
    try:
        with open("utenti.json", "r") as f:
            contenuto = f.read()
        if not contenuto.strip():
            return []
        dati   = json.loads(contenuto)
        utenti = []
        for d in dati:
            # Creiamo l'oggetto bypassando __init__ per poter impostare
            # l'attributo privato __password già hashato dal JSON
            u = Utente.__new__(Utente)
            u.username          = d["username"]
            u._email            = d["email"]
            u.__dict__["_Utente__password"] = d["password"]   # name mangling
            u.preferiti         = d.get("preferiti", {})
            u.tentativi_falliti = d.get("tentativi_falliti", 0)
            u.bloccato_fino     = d.get("bloccato_fino", 0)
            u.livello_blocco    = d.get("livello_blocco", 0)
            u.notifiche         = d.get("notifiche", [])
            u.ultima_proposta   = d.get("ultima_proposta", "")
            u.ruolo             = d.get("ruolo", "cliente")
            utenti.append(u)
        return utenti
    except:
        return []


def salva_utenti(utenti: list):
    """Serializza la lista utenti e la scrive su utenti.json."""
    with open("utenti.json", "w") as f:
        f.write(json.dumps([u.to_dict() for u in utenti], indent=4))


def carica_catalogo() -> list:
    """
    Deserializza il catalogo da JSON.
    Ricostruisce la gerarchia completa: SerieTV → Stagione → Episodio.
    """
    try:
        with open("catalogo.json", "r") as f:
            contenuto = f.read()
        if not contenuto.strip():
            return []
        dati     = json.loads(contenuto)
        catalogo = []
        for d in dati:
            if d["tipo"] == "film":
                c = Film(
                    d["titolo"], d["anno"], d["genere"], d["durata"],
                    d.get("descrizione", ""), d.get("regista", ""),
                    d.get("cast", ""), d.get("paese", ""), d.get("eta", "Per tutti"),
                    d.get("poster_url", ""), d.get("banner_url", ""),
                    d.get("video_url", ""), d.get("risoluzione", "1080p"),
                    d.get("lingua", "Italiano"), d.get("sottotitoli", []),
                    d.get("tag", []), d.get("sottotipo", "film")
                )
            else:
                c = SerieTV(
                    d["titolo"], d["anno"], d["genere"],
                    d["stagioni"], d["episodi"],
                    d.get("descrizione", ""), d.get("regista", ""),
                    d.get("cast", ""), d.get("paese", ""), d.get("eta", "Per tutti"),
                    d.get("poster_url", ""), d.get("banner_url", ""),
                    d.get("video_url", ""), d.get("risoluzione", "1080p"),
                    d.get("lingua", "Italiano"), d.get("sottotitoli", []),
                    d.get("tag", [])
                )
                # ricostruisce la gerarchia Stagione → Episodio
                for sd in d.get("dati_stagioni", []):
                    stag = Stagione(sd["numero"])
                    for ed in sd.get("episodi", []):
                        ep = Episodio(
                            ed["numero"], ed["titolo"],
                            ed["durata"], ed.get("descrizione", ""),
                            ed.get("video_url", "")
                        )
                        stag.aggiungi_episodio(ep)
                    c.stagioni.append(stag)

            c.rating = d.get("rating", {})
            catalogo.append(c)
        return catalogo
    except:
        return []


def salva_catalogo(catalogo: list):
    """Serializza il catalogo e lo scrive su catalogo.json."""
    with open("catalogo.json", "w") as f:
        f.write(json.dumps([c.to_dict() for c in catalogo], indent=4))


def carica_contenuti_in_attesa() -> list:
    """
    Carica le proposte in attesa di approvazione da attesa.json.
    Ogni proposta è un Film o SerieTV con attributi extra:
    proposto_da (username) e data_proposta (YYYY-MM-DD).
    """
    try:
        with open("attesa.json", "r") as f:
            contenuto = f.read()
        if not contenuto.strip():
            return []
        dati  = json.loads(contenuto)
        lista = []
        for d in dati:
            if d.get("tipo") == "film":
                c = Film(
                    d["titolo"], d["anno"], d["genere"], d.get("durata", 0),
                    d.get("descrizione", ""), d.get("regista", ""),
                    sottotipo=d.get("sottotipo", "film")
                )
            else:
                c = SerieTV(
                    d["titolo"], d["anno"], d["genere"],
                    d.get("stagioni", 1), d.get("episodi", 0),
                    d.get("descrizione", ""), d.get("regista", "")
                )
            c.proposto_da   = d.get("proposto_da", "")
            c.data_proposta = d.get("data_proposta", "")
            lista.append(c)
        return lista
    except:
        return []


def salva_contenuti_in_attesa(lista: list):
    """
    Salva le proposte in attesa su attesa.json.
    Aggiunge proposto_da e data_proposta al dizionario base.
    """
    dati = []
    for c in lista:
        d = c.to_dict()
        d["proposto_da"]   = getattr(c, "proposto_da", "")
        d["data_proposta"] = getattr(c, "data_proposta", "")
        dati.append(d)
    with open("attesa.json", "w") as f:
        f.write(json.dumps(dati, indent=4))
