# ═══════════════════════════════════════════════════════════════
#  views/cliente.py — Interfaccia cliente DleoStreaming
#
#  Accessibile dopo il login come utente normale.
#  Contiene le sezioni:
#   - Catalogo:   sfoglia contenuti con filtri e ricerca
#   - Ricerca:    ricerca live con suggerimenti TMDB
#   - Preferiti:  lista personale con stato "da vedere/visto"
#   - Proponi:    proposta di nuovi contenuti (limite 1/giorno)
#   - Notifiche:  esito delle proposte inviate
# ═══════════════════════════════════════════════════════════════

import flet as ft
import webbrowser
import threading
import time
from streaming import salva_utenti, salva_catalogo, Film, SerieTV, carica_contenuti_in_attesa, salva_contenuti_in_attesa, get_poster


def view_cliente(page, stato, catalogo, contenuti_in_attesa, utenti, go):
    """
    Vista principale del cliente.
    La navigazione è interna: mostra() svuota e riempie il corpo
    senza ricaricare tutta la pagina — più veloce e fluido.
    """
    u = stato["utente"]

    if u is None or u == "admin":
        go("home")
        return []

    # ─────────────────────────────────────────
    #  SEZIONI
    # ─────────────────────────────────────────
    corpo = ft.Column(expand=True, scroll="auto", spacing=0)

    def mostra(sezione):
        corpo.controls.clear()
        match sezione:
            case "catalogo":   corpo.controls.append(sezione_catalogo())
            case "ricerca":    corpo.controls.append(sezione_ricerca())
            case "preferiti":  corpo.controls.append(sezione_preferiti())
            case "proponi":    corpo.controls.append(sezione_proponi())
            case "notifiche":  corpo.controls.append(sezione_notifiche())
        page.update()

    # ─────────────────────────────────────────
    #  NAVBAR
    # ─────────────────────────────────────────
    def nav_btn(testo, icona, sezione):
        return ft.IconButton(
            icon=icona,
            icon_color="#ffffff",
            icon_size=22,
            tooltip=testo,
            on_click=lambda e: mostra(sezione)
        )

    non_lette = sum(1 for n in u.notifiche if not n.get("letto", False))
    badge_notifiche = ft.Text(
        f"({non_lette})" if non_lette > 0 else "",
        color="#f5c518", size=10, weight="bold"
    )

    navbar = ft.Container(
        bgcolor="#242424",
        padding=ft.Padding(10, 8, 10, 8),
        border=ft.border.only(bottom=ft.BorderSide(1, "#333333")),
        content=ft.Row(
            alignment="spaceBetween",
            controls=[
                # logo
                ft.Row(
                    spacing=4,
                    controls=[
                        ft.Icon(ft.Icons.PLAY_CIRCLE_FILLED, color="#f5c518", size=24),
                        ft.Text("Dleo", size=16, weight="bold", color="white"),
                    ]
                ),
                # nav buttons icone
                ft.Row(
                    spacing=0,
                    controls=[
                        nav_btn("Catalogo",  ft.Icons.MOVIE,          "catalogo"),
                        nav_btn("Ricerca",   ft.Icons.SEARCH,         "ricerca"),
                        nav_btn("Preferiti", ft.Icons.FAVORITE,       "preferiti"),
                        nav_btn("Proponi",   ft.Icons.ADD_CIRCLE,     "proponi"),
                        ft.Stack(
                            controls=[
                                ft.IconButton(
                                    icon=ft.Icons.NOTIFICATIONS,
                                    icon_color="#ffffff",
                                    icon_size=22,
                                    tooltip="Notifiche",
                                    on_click=lambda e: mostra("notifiche")
                                ),
                                ft.Container(
                                    right=4, top=4,
                                    visible=non_lette > 0,
                                    bgcolor="#f5c518",
                                    border_radius=10,
                                    padding=ft.Padding(3, 0, 3, 0),
                                    content=ft.Text(str(non_lette), size=9, color="#ffffff")
                                )
                            ]
                        ),
                    ]
                ),
                # logout
                ft.IconButton(
                    icon=ft.Icons.LOGOUT,
                    icon_color="#f5c518",
                    icon_size=22,
                    tooltip=f"Logout ({u.username})",
                    on_click=lambda e: go("home")
                )
            ]
        )
    )

    # ─────────────────────────────────────────
    #  CARD CONTENUTO
    # ─────────────────────────────────────────
    def card(c):
        tipo     = "Film" if isinstance(c, Film) else "Serie"
        colore   = "#f5c518" if isinstance(c, Film) else "#22c55e"
        nei_pref = c.titolo in u.preferiti
        mio_voto = c.rating.get(u.username, 0)
        media    = c.media_rating()

        if isinstance(c, Film):
            dettaglio = f"⏱ {c.durata} min"
        else:
            dettaglio = f"📺 {c.num_stagioni} stagioni · {c.num_episodi} ep."

        # ── stelle interattive ──
        def stella(n):
            return ft.IconButton(
                icon=ft.Icons.STAR if mio_voto >= n else ft.Icons.STAR_BORDER,
                icon_color="#d97706" if mio_voto >= n else "grey",
                icon_size=16,
                tooltip=f"Vota {n}",
                on_click=lambda e, n=n, c=c: dai_voto(c, n)
            )

        stelle_row = ft.Row(
            spacing=0,
            controls=[stella(i) for i in range(1, 6)]
        )

        media_text = ft.Text(
            f"⭐ {media}/5" if media > 0 else "nessun voto",
            size=10,
            color="orange" if media > 0 else "#555555"
        )

        return ft.Container(
            width=200,
            border_radius=14,
            bgcolor="#242424",
            shadow=ft.BoxShadow(blur_radius=6, color="#00000040", offset=ft.Offset(0,2)),
            padding=10,
            ink=True,
            content=ft.Column(
                spacing=6,
                controls=[
                    ft.Stack(
                        controls=[
                            ft.Image(
                                src=get_poster(c.titolo) or f"https://placehold.co/200x280/242424/555555?text={c.titolo[:10].replace(' ', '+')}",
                                width=180, height=240,
                                fit="cover",
                                border_radius=10,
                            ),
                            ft.Container(
                                left=0, top=0,
                                bgcolor=colore,
                                border_radius=ft.BorderRadius(10, 0, 0, 0),
                                padding=ft.Padding(6, 2, 6, 2),
                                content=ft.Text(tipo, size=10, color="#ffffff", weight="bold")
                            ),
                            # media voti in alto a destra
                            ft.Container(
                                right=0, top=0,
                                bgcolor="#000000aa",
                                border_radius=ft.BorderRadius(0, 10, 0, 0),
                                padding=ft.Padding(5, 2, 5, 2),
                                content=ft.Text(
                                    f"⭐{media}" if media > 0 else "—",
                                    size=10, color="#d97706", weight="bold"
                                )
                            ),
                        ]
                    ),
                    ft.Text(c.titolo, weight="bold", size=13, max_lines=2, overflow="ellipsis"),
                    ft.Text(f"{c.genere} · {c.anno}", size=11, color="#aaaaaa"),
                    ft.Text(dettaglio, size=11, color="#f5c518"),
                    # stelle voto utente
                    ft.Column(
                        spacing=2,
                        controls=[
                            ft.Text("Il tuo voto:", size=10, color="#666666"),
                            stelle_row,
                            media_text,
                        ]
                    ),
                    ft.Row(
                        alignment="spaceBetween",
                        controls=[
                            ft.IconButton(
                                icon=ft.Icons.PLAY_CIRCLE,
                                icon_color="#f5c518", icon_size=22,
                                tooltip="Riproduci",
                                on_click=lambda e, c=c: apri_episodi(c) if isinstance(c, SerieTV) and c.stagioni else apri_riproduci(c)
                            ),
                            ft.IconButton(
                                icon=ft.Icons.FAVORITE if nei_pref else ft.Icons.FAVORITE_BORDER,
                                icon_color="#f5c518" if nei_pref else "grey",
                                icon_size=22,
                                tooltip="Preferiti",
                                on_click=lambda e, c=c: toggle_preferito(c)
                            ),
                            ft.IconButton(
                                icon=ft.Icons.MOVIE,
                                icon_color="grey", icon_size=22,
                                tooltip="Trailer",
                                on_click=lambda e, t=c.titolo: webbrowser.open(
                                    f"https://www.youtube.com/results?search_query={t.replace(' ', '+')}+trailer"
                                )
                            ),
                        ]
                    )
                ]
            )
        )
    # ─────────────────────────────────────────
    #  TOGGLE PREFERITO
    # ─────────────────────────────────────────
    # toggle_preferito aggiunge o rimuove un contenuto dalla lista
    # personale dell'utente e salva subito su utenti.json
    def toggle_preferito(c):
        if c.titolo in u.preferiti:
            del u.preferiti[c.titolo]
        else:
            u.preferiti[c.titolo] = "da vedere"
        salva_utenti(utenti)
        mostra("catalogo")

    # dai_voto salva il voto dell'utente nel dizionario rating del contenuto
    # { username: voto } — poi ricalcola la media automaticamente
    def dai_voto(c, voto):
        c.rating[u.username] = voto
        salva_catalogo(catalogo)
        mostra("catalogo")
    # ─────────────────────────────────────────
    #  RIPRODUZIONE
    # ─────────────────────────────────────────
    # apri_riproduci gestisce tre casi:
    # 1. video_url diretto → apre subito nel browser
    # 2. nessun video → cerca trailer su YouTube
    # 3. nessun trailer → mostra messaggio "non disponibile"
    def apri_riproduci(c, video_url_override=None):
        if c.titolo in u.preferiti:
            u.preferiti[c.titolo] = "visto"
            salva_utenti(utenti)

        from streaming import cerca_youtube

        # usa video_url diretto se disponibile
        video_url_diretto = video_url_override or getattr(c, "video_url", "")

        def chiudi(e):
            page.overlay.clear()
            page.update()

        if video_url_diretto:
            # apri direttamente a schermo intero nel browser
            webbrowser.open(video_url_diretto)
            return

        # nessun video diretto → cerca su YouTube
        tipo         = "Film" if isinstance(c, Film) else "Serie TV"
        durata_testo = f"{c.durata} min" if isinstance(c, Film) else f"{c.num_stagioni} stagioni · {c.num_episodi} ep."
        video_id, titolo_yt = cerca_youtube(c.titolo)

        if video_id:
            contenuto_video = ft.Column(
                horizontal_alignment="center",
                spacing=20,
                controls=[
                    ft.Container(
                        width=540, height=290,
                        border_radius=15,
                        bgcolor="#242424",
                        border=ft.border.all(2, "#333333"),
                        alignment=ft.Alignment(0, 0),
                        content=ft.Column(
                            alignment="center",
                            horizontal_alignment="center",
                            spacing=12,
                            controls=[
                                ft.Icon(ft.Icons.PLAY_CIRCLE_FILLED, size=75, color="#f5c518"),
                                ft.Text(f"▶  {c.titolo}", size=20, weight="bold", color="#ffffff", text_align="center"),
                                ft.Text(f"{tipo}  ·  {c.genere}  ·  {c.anno}", size=12, color="#aaaaaa"),
                                ft.Text(durata_testo, size=12, color="#f5c518"),
                                ft.Text("Trailer trovato su YouTube!", size=13, color="#22c55e"),
                                ft.Text(f"📺 {titolo_yt}", size=11, color="#666666", italic=True, text_align="center"),
                            ]
                        )
                    ),
                    ft.ElevatedButton(
                        "▶  Apri Trailer su YouTube",
                        icon=ft.Icons.OPEN_IN_NEW,
                        bgcolor="#f5c518",
                        color="#ffffff",
                        width=300,
                        on_click=lambda e: webbrowser.open(f"https://www.youtube.com/watch?v={video_id}")
                    ),
                    ft.TextButton(
                        "✕ Chiudi",
                        style=ft.ButtonStyle(color="#aaaaaa"),
                        on_click=chiudi
                    )
                ]
            )
        else:
            # nessun video → messaggio
            contenuto_video = ft.Column(
                horizontal_alignment="center",
                spacing=20,
                controls=[
                    ft.Container(
                        width=540, height=290,
                        border_radius=15, bgcolor="#242424",
                        border=ft.border.all(2, "#333333"),
                        alignment=ft.Alignment(0, 0),
                        content=ft.Column(
                            alignment="center",
                            horizontal_alignment="center",
                            spacing=10,
                            controls=[
                                ft.Icon(ft.Icons.MOVIE_CREATION_OUTLINED, size=75, color="#555555"),
                                ft.Text(f"{c.titolo}", size=20, weight="bold", color="#ffffff", text_align="center"),
                                ft.Text("Nessun video disponibile", size=14, color="#888888"),
                                ft.Text("Chiedi all'admin di aggiungere un URL video", size=12, color="#666666", italic=True),
                            ]
                        )
                    ),
                    ft.TextButton(
                        "✕ Chiudi",
                        style=ft.ButtonStyle(color="#aaaaaa"),
                        on_click=chiudi
                    )
                ]
            )

        schermo = ft.Container(
            expand=True,
            bgcolor="#00000066",
            alignment=ft.Alignment(0, 0),
            content=contenuto_video
        )

        page.overlay.clear()
        page.overlay.append(schermo)
        page.update()

    # ─────────────────────────────────────────
    #  OVERLAY EPISODI SERIE
    # ─────────────────────────────────────────
    # apri_episodi mostra un overlay con le stagioni e gli episodi
    # della serie — ogni episodio cliccabile apre il video nel browser
    def apri_episodi(c):
        def chiudi(e):
            page.overlay.clear()
            page.update()

        stagione_attiva = {"n": 1}
        tab_row   = ft.Row(spacing=8, wrap=True)
        ep_lista  = ft.Column(spacing=8, scroll="auto", height=350)

        def build_tabs():
            tab_row.controls.clear()
            for stag in c.stagioni:
                attivo = stagione_attiva["n"] == stag.numero
                tab_row.controls.append(
                    ft.Container(
                        border_radius=8,
                        bgcolor="#f5c518" if attivo else "#333333",
                        padding=ft.Padding(14, 6, 14, 6),
                        ink=True,
                        on_click=lambda e, n=stag.numero: cambia_stag(n),
                        content=ft.Text(f"S{stag.numero}", size=13, color="#ffffff",
                            weight="bold" if attivo else "normal")
                    )
                )

        def cambia_stag(n):
            stagione_attiva["n"] = n
            build_tabs()
            build_episodi()
            page.update()

        def build_episodi():
            ep_lista.controls.clear()
            stag_corrente = next((s for s in c.stagioni if s.numero == stagione_attiva["n"]), None)
            if not stag_corrente or not stag_corrente.episodi:
                ep_lista.controls.append(
                    ft.Text("Nessun episodio disponibile", color="#666666", italic=True)
                )
                return
            for ep in stag_corrente.episodi:
                ha_video = bool(getattr(ep, "video_url", ""))
                ep_lista.controls.append(
                    ft.Container(
                        padding=12, border_radius=10,
                        bgcolor="#ffffff",
                        border=ft.border.all(1, "#333333"),
                        ink=True,
                        on_click=(lambda e, ep=ep: [chiudi(e), webbrowser.open(ep.video_url)]) if ha_video else None,
                        content=ft.Row(
                            alignment="spaceBetween",
                            controls=[
                                ft.Column(spacing=3, controls=[
                                    ft.Row(spacing=8, controls=[
                                        ft.Text(f"Ep.{ep.numero}", size=12, color="#f5c518", weight="bold"),
                                        ft.Text(ep.titolo, size=14, weight="bold", color="#ffffff"),
                                    ]),
                                    ft.Text(f"⏱ {ep.durata} min", size=11, color="#f5c518"),
                                    ft.Text(ep.descrizione, size=11, color="#888888", italic=True) if ep.descrizione else ft.Text(""),
                                ]),
                                ft.Icon(
                                    ft.Icons.PLAY_CIRCLE_FILLED if ha_video else ft.Icons.LOCK_OUTLINE,
                                    color="#f5c518" if ha_video else "#555555",
                                    size=30
                                )
                            ]
                        )
                    )
                )

        build_tabs()
        build_episodi()

        overlay = ft.Container(
            expand=True,
            bgcolor="#00000066",
            alignment=ft.Alignment(0, 0),
            on_click=chiudi,
            content=ft.Container(
                width=520,
                padding=25,
                border_radius=20,
                bgcolor="#242424",
                on_click=lambda e: None,
                content=ft.Column(
                    spacing=14,
                    controls=[
                        ft.Row(alignment="spaceBetween", controls=[
                            ft.Column(spacing=2, controls=[
                                ft.Text(c.titolo, size=20, weight="bold", color="#ffffff"),
                                ft.Text(f"{c.num_stagioni} stagioni · {c.num_episodi} episodi", size=12, color="#888888"),
                            ]),
                            ft.IconButton(icon=ft.Icons.CLOSE, icon_color="#888888", on_click=chiudi)
                        ]),
                        ft.Divider(color="#333333"),
                        ft.Text("Scegli stagione:", size=13, color="#aaaaaa"),
                        tab_row,
                        ft.Divider(color="#333333"),
                        ft.Text("Clicca un episodio per guardarlo:", size=12, color="#888888", italic=True),
                        ep_lista,
                    ]
                )
            )
        )

        page.overlay.clear()
        page.overlay.append(overlay)
        page.update()

    # ─────────────────────────────────────────
    #  SEZIONE CATALOGO
    # ─────────────────────────────────────────
    # ─── SEZIONE CATALOGO ───────────────────────────────────────────
    # Grid di card con poster TMDB, stelle rating e tasto play.
    # Per le serie il play apre l'overlay episodi invece del video diretto.
    def sezione_catalogo():
        grid = ft.Row(wrap=True, spacing=15, run_spacing=15)

        search = ft.TextField(
            hint_text="Cerca...",
            prefix_icon=ft.Icons.SEARCH,
            width=280,
            bgcolor="#242424",
            border_color="grey",
            focused_border_color="#f5c518", color="#ffffff")

        filtro_tipo = ft.Dropdown(
            width=140, value="tutti", label="Tipo",
            options=[
                ft.dropdown.Option("tutti"),
                ft.dropdown.Option("film"),
                ft.dropdown.Option("serie"),
            ]
        )

        generi = sorted(set(c.genere for c in catalogo))
        filtro_genere = ft.Dropdown(
            width=160, value="tutti", label="Genere",
            options=[ft.dropdown.Option("tutti")] + [ft.dropdown.Option(g) for g in generi]
        )

        def aggiorna(e=None):
            query      = (search.value or "").lower().strip()
            tipo_sel   = filtro_tipo.value
            genere_sel = filtro_genere.value

            risultati = []
            for c in catalogo:
                tipo = "film" if isinstance(c, Film) else "serie"
                if query and query not in c.titolo.lower() and query not in c.genere.lower():
                    continue
                if tipo_sel != "tutti" and tipo != tipo_sel:
                    continue
                if genere_sel != "tutti" and c.genere != genere_sel:
                    continue
                risultati.append(c)

            grid.controls.clear()
            if not risultati:
                grid.controls.append(ft.Text("Nessun risultato", color="#666666"))
            else:
                grid.controls.extend([card(c) for c in risultati])
            page.update()

        search.on_change        = aggiorna
        filtro_tipo.on_change   = aggiorna
        filtro_genere.on_change = aggiorna
        aggiorna()

        return ft.Container(
            padding=25,
            content=ft.Column(
                spacing=15,
                controls=[
                    ft.Text("🎬 Catalogo", size=26, weight="bold"),
                    ft.Row(wrap=True, spacing=10, controls=[search, filtro_tipo, filtro_genere]),
                    ft.Divider(color="#333333"),
                    grid,
                ]
            )
        )

    # ─────────────────────────────────────────
    #  SEZIONE RICERCA
    # ─────────────────────────────────────────
    # ─── SEZIONE RICERCA ────────────────────────────────────────────
    # Ricerca live: suggerimenti TMDB a sinistra + risultati catalogo a destra.
    # Debounce 400ms per non sovraccaricare le API.
    def sezione_ricerca():
        from streaming import cerca_tmdb_suggerimenti
        import threading

        grid         = ft.Row(wrap=True, spacing=15, run_spacing=15)
        suggerimenti = ft.Column(spacing=8)
        msg          = ft.Text("Cerca un titolo o genere...", color="#888888", italic=True)
        timer        = {"t": None}

        search = ft.TextField(
            hint_text="Cerca su TMDB o nel catalogo...",
            prefix_icon=ft.Icons.SEARCH,
            width=420,
            autofocus=True,
            bgcolor="#242424",
            border_color="#333333",
            focused_border_color="#f5c518",
            color="#ffffff",
        )

        def chip_suggerimento(s):
            nel_catalogo = any(c.titolo.lower() == s["titolo"].lower() for c in catalogo)
            voto_colore  = "#22c55e" if s["voto"] >= 7 else ("#b45309" if s["voto"] >= 5 else "#dc2626")

            return ft.Container(
                border_radius=10,
                bgcolor="#ffffff",
                border=ft.border.all(1, "#333333"),
                padding=10,
                ink=True,
                on_click=lambda e, s=s: seleziona(s),
                content=ft.Row(
                    spacing=12,
                    controls=[
                        ft.Image(
                            src=s["poster"] or "https://placehold.co/50x70/242424/555555?text=?",
                            width=50, height=70,
                            fit="cover",
                            border_radius=6,
                        ),
                        ft.Column(
                            spacing=4,
                            controls=[
                                ft.Text(s["titolo"], weight="bold", size=13, color="#ffffff", max_lines=2, overflow="ellipsis"),
                                ft.Text(s["anno"], size=11, color="#888888"),
                                ft.Row(
                                    spacing=8,
                                    controls=[
                                        ft.Text(f"⭐ {s['voto']}", size=11, color=voto_colore),
                                        ft.Container(
                                            bgcolor="#dcfce7" if nel_catalogo else "#f0f0f0",
                                            border_radius=4,
                                            padding=ft.Padding(5, 1, 5, 1),
                                            content=ft.Text(
                                                "Nel catalogo" if nel_catalogo else "Non presente",
                                                size=9,
                                                color="#22c55e" if nel_catalogo else "#888888"
                                            )
                                        ),
                                    ]
                                ),
                            ]
                        )
                    ]
                )
            )

        def seleziona(s):
            search.value = s["titolo"]
            suggerimenti.controls.clear()
            cerca_in_catalogo(s["titolo"])
            page.update()

        def cerca_in_catalogo(query):
            grid.controls.clear()
            risultati = [
                c for c in catalogo
                if query.lower() in c.titolo.lower() or query.lower() in c.genere.lower()
            ]
            if not risultati:
                msg.value = f"'{query}' non è nel catalogo"
                grid.controls.append(
                    ft.Container(
                        padding=20,
                        border_radius=12,
                        bgcolor="#242424",
                        border=ft.border.all(1, "#333333"),
                        content=ft.Column(
                            horizontal_alignment="center",
                            spacing=12,
                            controls=[
                                ft.Icon(ft.Icons.SEARCH_OFF, size=40, color="#555555"),
                                ft.Text("Non presente nel catalogo", color="#888888"),
                                ft.ElevatedButton(
                                    "➕ Proponi questo contenuto",
                                    bgcolor="#f5c518",
                                    color="white",
                                    on_click=lambda e: mostra("proponi")
                                )
                            ]
                        )
                    )
                )
            else:
                msg.value = f"{len(risultati)} risultati nel catalogo"
                grid.controls.extend([card(c) for c in risultati])
            page.update()

        def on_change(e):
            query = (search.value or "").strip()

            if not query:
                suggerimenti.controls.clear()
                grid.controls.clear()
                msg.value = "Cerca un titolo o genere..."
                page.update()
                return

            # cancella timer precedente (debounce)
            if timer["t"]:
                timer["t"].cancel()

            def esegui():
                # svuota SEMPRE prima di aggiungere nuovi risultati
                suggerimenti.controls.clear()
                grid.controls.clear()

                risultati = cerca_tmdb_suggerimenti(query)
                if risultati:
                    suggerimenti.controls.append(
                        ft.Text("Suggerimenti TMDB:", size=12, color="#888888", italic=True)
                    )
                    for s in risultati:
                        suggerimenti.controls.append(chip_suggerimento(s))
                cerca_in_catalogo(query)

            t = threading.Timer(0.5, esegui)
            timer["t"] = t
            t.start()

        search.on_change = on_change

        return ft.Container(
            padding=25,
            content=ft.Column(
                spacing=15,
                controls=[
                    ft.Text("🔍 Ricerca", size=26, weight="bold", color="#ffffff"),
                    search,
                    msg,
                    ft.Divider(color="#333333"),
                    ft.Row(
                        spacing=25,
                        alignment="start",
                        vertical_alignment="start",
                        controls=[
                            ft.Container(width=300, content=suggerimenti),
                            ft.Container(expand=True, content=grid),
                        ]
                    )
                ]
            )
        )



        def chip_suggerimento(s):
            nel_catalogo = any(c.titolo.lower() == s["titolo"].lower() for c in catalogo)
            voto_colore  = "green" if s["voto"] >= 7 else ("orange" if s["voto"] >= 5 else "red")

            return ft.Container(
                border_radius=10,
                bgcolor="#242424",
                padding=10,
                ink=True,
                on_click=lambda e, s=s: seleziona(s),
                content=ft.Row(
                    spacing=12,
                    controls=[
                        ft.Image(
                            src=s["poster"] or "https://placehold.co/50x70/1c1c1e/636366?text=?",
                            width=50, height=70,
                            fit="cover",
                            border_radius=6,
                        ),
                        ft.Column(
                            spacing=4,
                            controls=[
                                ft.Text(s["titolo"], weight="bold", size=13, max_lines=2, overflow="ellipsis"),
                                ft.Text(s["anno"], size=11, color="#aaaaaa"),
                                ft.Row(
                                    spacing=8,
                                    controls=[
                                        ft.Text(f"⭐ {s['voto']}", size=11, color=voto_colore),
                                        ft.Container(
                                            bgcolor="#22c55e" if nel_catalogo else "#333333",
                                            border_radius=4,
                                            padding=ft.Padding(5, 1, 5, 1),
                                            content=ft.Text(
                                                "Nel catalogo" if nel_catalogo else "Non in catalogo",
                                                size=9, color="#ffffff"
                                            )
                                        ),
                                    ]
                                ),
                            ]
                        )
                    ]
                )
            )

        def seleziona(s):
            search.value = s["titolo"]
            suggerimenti.controls.clear()
            cerca_in_catalogo(s["titolo"])
            page.update()

        def cerca_in_catalogo(query):
            grid.controls.clear()
            risultati = [
                c for c in catalogo
                if query.lower() in c.titolo.lower() or query.lower() in c.genere.lower()
            ]
            if not risultati:
                msg.value = f"'{query}' non è nel catalogo"
                grid.controls.append(
                    ft.Container(
                        padding=20,
                        border_radius=12,
                        bgcolor="#242424",
                        content=ft.Column(
                            horizontal_alignment="center",
                            spacing=12,
                            controls=[
                                ft.Icon(ft.Icons.SEARCH_OFF, size=40, color="#555555"),
                                ft.Text("Non presente nel catalogo", color="#666666"),
                                ft.ElevatedButton(
                                    "➕ Proponi questo contenuto",
                                    bgcolor="#f5c518",
                                    color="#ffffff",
                                    on_click=lambda e: mostra("proponi")
                                )
                            ]
                        )
                    )
                )
            else:
                msg.value = f"{len(risultati)} risultati nel catalogo"
                grid.controls.extend([card(c) for c in risultati])
            page.update()

        def on_change(e):
            query = (search.value or "").strip()
            suggerimenti.controls.clear()
            grid.controls.clear()

            if not query:
                msg.value = "Cerca un titolo o genere..."
                page.update()
                return

            # debounce 400ms
            if timer["t"]:
                timer["t"].cancel()

            def esegui():
                risultati = cerca_tmdb_suggerimenti(query)
                suggerimenti.controls.clear()
                if risultati:
                    suggerimenti.controls.append(
                        ft.Text("Suggerimenti TMDB:", size=12, color="#666666", italic=True)
                    )
                    for s in risultati:
                        suggerimenti.controls.append(chip_suggerimento(s))
                cerca_in_catalogo(query)

            t = threading.Timer(0.4, esegui)
            timer["t"] = t
            t.start()

        search.on_change = on_change

        return ft.Container(
            padding=25,
            content=ft.Column(
                spacing=15,
                controls=[
                    ft.Text("🔍 Ricerca", size=26, weight="bold"),
                    search,
                    msg,
                    ft.Divider(color="#333333"),
                    ft.Row(
                        spacing=25,
                        alignment="start",
                        vertical_alignment="start",
                        controls=[
                            ft.Container(width=300, content=suggerimenti),
                            ft.Container(expand=True, content=grid),
                        ]
                    )
                ]
            )
        )

    # ─────────────────────────────────────────
    #  SEZIONE PREFERITI
    # ─────────────────────────────────────────
    # ─── SEZIONE PREFERITI ──────────────────────────────────────────
    # Lista personale dell'utente con stato da vedere/visto.
    # Segna come visto e rimuovi aggiornano subito utenti.json.
    def sezione_preferiti():

        def segna_visto(titolo):
            u.preferiti[titolo] = "visto"
            salva_utenti(utenti)
            mostra("preferiti")

        def rimuovi_preferito(titolo):
            del u.preferiti[titolo]
            salva_utenti(utenti)
            mostra("preferiti")

        def build():
            if not u.preferiti:
                return ft.Container(
                    padding=30,
                    border_radius=12,
                    bgcolor="#242424",
                    border=ft.border.all(1, "#333333"),
                    content=ft.Column(
                        horizontal_alignment="center",
                        spacing=12,
                        controls=[
                            ft.Icon(ft.Icons.FAVORITE_BORDER, size=60, color="#555555"),
                            ft.Text("La tua lista è vuota", size=18, color="#888888", italic=True),
                            ft.Text("Aggiungi contenuti dal catalogo!", size=13, color="#888888"),
                        ]
                    )
                )

            grid_pref = ft.Row(wrap=True, spacing=15, run_spacing=15)

            for titolo, stato_pref in u.preferiti.items():
                # cerca il contenuto nel catalogo per avere poster e info
                contenuto = next((c for c in catalogo if c.titolo == titolo), None)
                poster_src = get_poster(titolo) if contenuto else f"https://placehold.co/150x210/e0e0e0/666666?text={titolo[:8].replace(' ', '+')}"
                is_visto   = stato_pref == "visto"

                grid_pref.controls.append(
                    ft.Container(
                        width=170,
                        border_radius=12,
                        bgcolor="#242424",
                        border=ft.border.all(1, "#333333"),
                        padding=10,
                        content=ft.Column(
                            spacing=8,
                            controls=[
                                ft.Stack(
                                    controls=[
                                        ft.Image(
                                            src=poster_src,
                                            width=150, height=210,
                                            fit="cover",
                                            border_radius=8,
                                        ),
                                        # badge stato
                                        ft.Container(
                                            right=0, top=0,
                                            bgcolor="#22c55e" if is_visto else "#f59e0b",
                                            border_radius=ft.BorderRadius(0, 8, 0, 8),
                                            padding=ft.Padding(6, 2, 6, 2),
                                            content=ft.Text(
                                                "✅ Visto" if is_visto else "🕐 Da vedere",
                                                size=9, color="white"
                                            )
                                        ),
                                    ]
                                ),
                                ft.Text(titolo, weight="bold", size=12, color="#ffffff", max_lines=2, overflow="ellipsis"),
                                ft.Row(
                                    alignment="spaceBetween",
                                    controls=[
                                        # play
                                        ft.IconButton(
                                            icon=ft.Icons.PLAY_CIRCLE,
                                            icon_color="#f5c518",
                                            icon_size=22,
                                            tooltip="Riproduci",
                                            on_click=lambda e, c=contenuto: apri_riproduci(c) if c else None,
                                            disabled=contenuto is None
                                        ),
                                        # segna visto
                                        ft.IconButton(
                                            icon=ft.Icons.CHECK_CIRCLE if is_visto else ft.Icons.CHECK_CIRCLE_OUTLINE,
                                            icon_color="#22c55e",
                                            icon_size=22,
                                            tooltip="Segna come visto",
                                            on_click=lambda e, t=titolo: segna_visto(t),
                                            disabled=is_visto
                                        ),
                                        # rimuovi
                                        ft.IconButton(
                                            icon=ft.Icons.DELETE_OUTLINE,
                                            icon_color="#ef4444",
                                            icon_size=22,
                                            tooltip="Rimuovi",
                                            on_click=lambda e, t=titolo: rimuovi_preferito(t)
                                        ),
                                    ]
                                )
                            ]
                        )
                    )
                )

            return grid_pref

        return ft.Container(
            expand=True,
            padding=25,
            content=ft.Column(
                spacing=15,
                scroll="auto",
                controls=[
                    ft.Row(
                        alignment="spaceBetween",
                        controls=[
                            ft.Text("❤️ La mia lista", size=26, weight="bold", color="#ffffff"),
                            ft.Text(f"{len(u.preferiti)} contenuti", size=13, color="#888888"),
                        ]
                    ),
                    ft.Divider(color="#333333"),
                    build(),
                ]
            )
        )

    # ─────────────────────────────────────────
    #  SEZIONE PROPONI
    # ─────────────────────────────────────────
    # ─── SEZIONE PROPONI ────────────────────────────────────────────
    # Permette di proporre un contenuto all'admin (1 volta al giorno).
    # Se già proposto oggi mostra schermata di blocco invece del form.
    # Autocompletamento TMDB identico alla sezione Aggiungi dell'admin.
    def sezione_proponi():
        from streaming import cerca_tmdb_suggerimenti, cerca_info_tmdb
        from datetime import datetime, date
        import threading

        # ── controllo limite giornaliero ──
        oggi = str(date.today())
        ultima = getattr(u, "ultima_proposta", "")
        if ultima == oggi:
            return ft.Container(
                expand=True, padding=25,
                content=ft.Column(
                    horizontal_alignment="center",
                    spacing=20,
                    controls=[
                        ft.Text("➕ Proponi contenuto", size=26, weight="bold"),
                        ft.Divider(color="#333333"),
                        ft.Container(
                            padding=30, border_radius=15,
                            bgcolor="#242424",
                            border=ft.border.all(1, "#333333"),
                            content=ft.Column(
                                horizontal_alignment="center",
                                spacing=12,
                                controls=[
                                    ft.Icon(ft.Icons.SCHEDULE, size=60, color="#666666"),
                                    ft.Text("Hai già proposto un contenuto oggi!", size=18, weight="bold", color="#ffffff"),
                                    ft.Text("Puoi fare una nuova proposta domani.", size=14, color="#888888"),
                                    ft.Text(f"Prossima proposta disponibile: domani", size=12, color="#f5c518", italic=True),
                                ]
                            )
                        )
                    ]
                )
            )

        # ── stato ──
        tipo_corrente  = {"valore": "film"}
        generi_sel_set = set()
        timer_tmdb     = {"t": None}

        TIPI = [
            ("film",           "🎬", "Film"),
            ("serie",          "📺", "Serie TV"),
            ("documentario",   "🎥", "Documentario"),
            ("cortometraggio", "🎞", "Cortometraggio"),
        ]

        nav_tabs  = ft.Row(spacing=0, wrap=True)
        form_body = ft.Column(spacing=14)

        def build_nav():
            nav_tabs.controls.clear()
            for key, icon, label in TIPI:
                attivo = tipo_corrente["valore"] == key
                nav_tabs.controls.append(
                    ft.Container(
                        padding=ft.Padding(12, 7, 12, 7),
                        border=ft.border.only(bottom=ft.BorderSide(3, "#f5c518" if attivo else "transparent")),
                        ink=True,
                        on_click=lambda e, k=key: cambia_tipo(k),
                        content=ft.Row(spacing=5, controls=[
                            ft.Text(icon, size=13),
                            ft.Text(label, size=12,
                                weight="bold" if attivo else "normal",
                                color="#f5c518" if attivo else "#888888"),
                        ])
                    )
                )

        def cambia_tipo(key):
            tipo_corrente["valore"] = key
            build_nav()
            build_form()
            page.update()

        # ── campi ──
        f_titolo     = ft.TextField(label="Titolo",          width=360, prefix_icon=ft.Icons.MOVIE,          bgcolor="#242424", border_color="#333333", focused_border_color="#f5c518", color="#ffffff")
        f_anno       = ft.TextField(label="Anno",            width=130, prefix_icon=ft.Icons.CALENDAR_TODAY, bgcolor="#242424", border_color="#333333", focused_border_color="#f5c518", color="#ffffff")
        f_regista    = ft.TextField(label="Regista/Creatore",width=360, prefix_icon=ft.Icons.PERSON,         bgcolor="#242424", border_color="#333333", focused_border_color="#f5c518", color="#ffffff")
        f_desc       = ft.TextField(label="Sinossi",         width=360, prefix_icon=ft.Icons.DESCRIPTION,    bgcolor="#242424", border_color="#333333", focused_border_color="#f5c518", color="#ffffff", multiline=True, min_lines=3, max_lines=5)
        f_durata     = ft.TextField(label="Durata (minuti)", width=150, prefix_icon=ft.Icons.TIMER,          bgcolor="#242424", border_color="#333333", focused_border_color="#f5c518", color="#ffffff")
        num_stagioni = ft.Dropdown(label="N. stagioni", width=150, value="1", bgcolor="#242424",
            options=[ft.dropdown.Option(str(i)) for i in range(1, 21)])

        GENERI_LISTA = ["Azione","Avventura","Animazione","Commedia","Crime","Documentario",
                        "Dramma","Fantasy","Horror","Mistero","Musicale","Romance",
                        "Fantascienza","Sport","Thriller","Western"]
        generi_chips = ft.Row(wrap=True, spacing=6, run_spacing=6)

        def build_generi():
            generi_chips.controls.clear()
            for g in GENERI_LISTA:
                sel = g in generi_sel_set
                generi_chips.controls.append(
                    ft.Container(
                        border_radius=20,
                        bgcolor="#f5c518" if sel else "#333333",
                        padding=ft.Padding(10, 4, 10, 4),
                        ink=True,
                        on_click=lambda e, g=g: toggle_genere(g),
                        content=ft.Text(g, size=12, color="#ffffff")
                    )
                )

        def toggle_genere(g):
            if g in generi_sel_set: generi_sel_set.discard(g)
            else: generi_sel_set.add(g)
            build_generi()
            page.update()

        build_generi()

        # ── anteprima TMDB ──
        preview_poster   = ft.Image(src="https://placehold.co/120x170/242424/555555?text=?", width=120, height=170, fit="cover", border_radius=10, visible=False)
        trama_text       = ft.Text("", size=12, color="#888888", italic=True, max_lines=5, overflow="ellipsis", width=220)
        voto_text        = ft.Text("", size=13, color="#f59e0b")
        carica_label     = ft.Text("", size=11, color="#f5c518", italic=True)
        anteprima        = ft.Container(visible=False, padding=14, border_radius=12, bgcolor="#242424", border=ft.border.all(1, "#333333"),
            content=ft.Row(spacing=14, vertical_alignment="start", controls=[
                preview_poster,
                ft.Column(spacing=6, controls=[
                    ft.Text("Da TMDB:", size=11, color="#666666"),
                    voto_text, trama_text,
                ])
            ])
        )

        suggerimenti_col = ft.Column(spacing=5, visible=False)

        def chip_tmdb(s):
            nel_cat = any(c.titolo.lower() == s["titolo"].lower() for c in catalogo)
            voto_col = "#22c55e" if s["voto"] >= 7 else ("#b45309" if s["voto"] >= 5 else "#dc2626")
            return ft.Container(
                border_radius=10, bgcolor="#242424",
                border=ft.border.all(1, "#333333"),
                padding=ft.Padding(10, 8, 10, 8), ink=True,
                on_click=lambda e, s=s: seleziona(s),
                content=ft.Row(spacing=12, controls=[
                    ft.Image(src=s["poster"] or "https://placehold.co/45x60/1c1c1e/636366?text=?", width=45, height=60, fit="cover", border_radius=6),
                    ft.Column(spacing=3, controls=[
                        ft.Text(s["titolo"], weight="bold", size=13, color="#ffffff"),
                        ft.Text(f"{s['anno']} · {'Film' if s['tipo']=='film' else 'Serie'}", size=11, color="#888888"),
                        ft.Row(spacing=8, controls=[
                            ft.Text(f"⭐ {s['voto']}", size=11, color=voto_col),
                            ft.Container(border_radius=4, bgcolor="#f5c518" if nel_cat else "#333333",
                                padding=ft.Padding(5,1,5,1),
                                content=ft.Text("Nel catalogo" if nel_cat else "Non presente", size=9, color="#ffffff"))
                        ])
                    ])
                ])
            )

        def seleziona(s):
            suggerimenti_col.visible = False
            f_titolo.value = s["titolo"]
            carica_label.value = "⏳ Caricamento da TMDB..."
            page.update()
            def carica():
                info = cerca_info_tmdb(s["titolo"])
                if info:
                    f_titolo.value  = info["titolo"]
                    f_anno.value    = info["anno"]
                    f_desc.value    = info.get("trama", "")
                    f_regista.value = info.get("regista", "")
                    nuovo_tipo = info["tipo"] if info["tipo"] in ("film","serie") else "film"
                    tipo_corrente["valore"] = nuovo_tipo
                    build_nav()
                    if nuovo_tipo == "film":
                        f_durata.value = str(info.get("durata",""))
                    else:
                        num_stagioni.value = str(info.get("stagioni", 1))
                    generi_sel_set.clear()
                    for g in (info.get("genere") or "").split(", "):
                        if g.strip() in GENERI_LISTA:
                            generi_sel_set.add(g.strip())
                    build_generi()
                    if info.get("poster"):
                        preview_poster.src     = info["poster"]
                        preview_poster.visible = True
                    voto_text.value   = f"⭐ {info['voto']}/10"
                    trama_text.value  = info.get("trama","")
                    anteprima.visible = True
                    carica_label.value = "✅ Compilato automaticamente!"
                    carica_label.color = "#22c55e"
                    build_form()
                else:
                    carica_label.value = "⚠️ Info non trovate"
                try: page.update()
                except: pass
            threading.Thread(target=carica, daemon=True).start()

        def on_titolo_change(e):
            query = (f_titolo.value or "").strip()
            suggerimenti_col.controls.clear()
            suggerimenti_col.visible = False
            if not query or len(query) < 2:
                carica_label.value = ""
                page.update()
                return
            if timer_tmdb["t"]: timer_tmdb["t"].cancel()
            carica_label.value = "🔍 Cercando su TMDB..."
            carica_label.color = "#f5c518"
            page.update()
            def esegui():
                try:
                    risultati = cerca_tmdb_suggerimenti(query)
                    suggerimenti_col.controls.clear()
                    if risultati:
                        suggerimenti_col.controls.append(ft.Text("Seleziona per compilare:", size=11, color=ft.Colors.with_opacity(0.5,"#242424"), italic=True))
                        for s in risultati: suggerimenti_col.controls.append(chip_tmdb(s))
                        suggerimenti_col.visible = True
                        carica_label.value = f"{len(risultati)} trovati su TMDB"
                    else:
                        carica_label.value = "Nessun risultato TMDB"
                        suggerimenti_col.visible = False
                except:
                    carica_label.value = ""
                try: page.update()
                except: pass
            t = threading.Timer(0.5, esegui)
            timer_tmdb["t"] = t
            t.start()

        f_titolo.on_change = on_titolo_change

        errore = ft.Text("", color="#ef4444", size=13)
        esito  = ft.Text("", color="#22c55e", size=13)

        def build_form():
            form_body.controls.clear()
            is_serie = tipo_corrente["valore"] == "serie"
            form_body.controls.extend([
                ft.Text("📋 Informazioni", size=13, weight="bold", color=ft.Colors.with_opacity(0.6,"#242424")),
                f_titolo, carica_label, suggerimenti_col,
                ft.Row(spacing=10, controls=[f_anno]),
                f_regista, f_desc,
                anteprima,
                ft.Divider(color="#333333"),
                ft.Text("🎭 Generi", size=13, weight="bold", color=ft.Colors.with_opacity(0.6,"#242424")),
                generi_chips,
            ])
            if is_serie:
                form_body.controls.extend([
                    ft.Divider(color="#333333"),
                    ft.Text("📺 Stagioni", size=13, weight="bold", color=ft.Colors.with_opacity(0.6,"#242424")),
                    num_stagioni,
                ])
            else:
                form_body.controls.append(f_durata)
            form_body.controls.extend([
                ft.Divider(color="#333333"),
                errore, esito,
                ft.ElevatedButton("📨 Invia proposta", icon=ft.Icons.SEND,
                    width=360, height=48, bgcolor="#f5c518", color="#000000", on_click=invia),
                ft.Text("Puoi inviare una proposta al giorno.", size=11,
                    color=ft.Colors.with_opacity(0.4,"#242424"), italic=True, text_align="center"),
            ])

        def invia(e):
            errore.value = ""
            esito.value  = ""
            t = (f_titolo.value or "").strip()
            a = (f_anno.value or "").strip()
            if not t or not a:
                errore.value = "titolo e anno obbligatori"
                page.update()
                return
            for c in catalogo:
                if c.titolo.lower() == t.lower():
                    errore.value = "già presente nel catalogo"
                    page.update()
                    return
            # controlla se già proposto oggi da questo utente
            for c in contenuti_in_attesa:
                if getattr(c, "proposto_da", "") == u.username and getattr(c, "data_proposta", "") == str(date.today()):
                    errore.value = "hai già fatto una proposta oggi"
                    page.update()
                    return
            try:
                anno_int = int(a)
                if anno_int < 1888 or anno_int > datetime.now().year + 1:
                    raise ValueError
            except:
                errore.value = "anno non valido"
                page.update()
                return
            genere = ", ".join(generi_sel_set) if generi_sel_set else "Sconosciuto"
            tipo   = tipo_corrente["valore"]
            if tipo != "serie":
                try:
                    d = int((f_durata.value or "").strip()) if (f_durata.value or "").strip() else 0
                    if d <= 0: raise ValueError
                except:
                    errore.value = "durata non valida"
                    page.update()
                    return
                nuovo = Film(t, anno_int, genere, d,
                    descrizione=(f_desc.value or "").strip(),
                    regista=(f_regista.value or "").strip(),
                    sottotipo=tipo)
            else:
                ns = int(num_stagioni.value or "1")
                nuovo = SerieTV(t, anno_int, genere, ns, 0,
                    descrizione=(f_desc.value or "").strip(),
                    regista=(f_regista.value or "").strip())
            nuovo.proposto_da   = u.username
            nuovo.data_proposta = str(date.today())
            contenuti_in_attesa.append(nuovo)
            salva_contenuti_in_attesa(contenuti_in_attesa)
            # salva data ultima proposta sull'utente
            u.ultima_proposta = str(date.today())
            salva_utenti(utenti)
            esito.value = "✅ Proposta inviata! L'admin la esaminerà a breve."
            f_titolo.value = f_anno.value = f_regista.value = f_desc.value = f_durata.value = ""
            generi_sel_set.clear()
            tipo_corrente["valore"] = "film"
            build_nav()
            build_form()
            page.update()

        build_nav()
        build_form()

        return ft.Container(
            expand=True,
            content=ft.Column(
                spacing=0,
                controls=[
                    ft.Container(
                        padding=ft.Padding(20, 15, 20, 0),
                        content=ft.Column(spacing=4, controls=[
                            ft.Text("➕ Proponi contenuto", size=22, weight="bold", color="#ffffff"),
                            ft.Text("Suggerisci un film o serie da aggiungere al catalogo.", size=13, color=ft.Colors.with_opacity(0.5,"#242424")),
                        ])
                    ),
                    ft.Container(
                        padding=ft.Padding(20, 8, 20, 0),
                        border=ft.border.only(bottom=ft.BorderSide(1, "#333333")),
                        content=nav_tabs,
                    ),
                    ft.Container(
                        expand=True,
                        padding=ft.Padding(20, 15, 20, 20),
                        content=ft.Column(expand=True, scroll="auto", controls=[form_body])
                    )
                ]
            )
        )

    # ─── SEZIONE NOTIFICHE ──────────────────────────────────────────
    # Mostra le notifiche delle proposte approvate/rifiutate dall'admin.
    # Badge rosso nella navbar indica quante non lette ci sono.
    def sezione_notifiche():
        def build():
            lista = ft.Column(spacing=10)

            if not u.notifiche:
                lista.controls.append(
                    ft.Container(
                        padding=20,
                        border_radius=12,
                        bgcolor="#242424",
                        content=ft.Column(
                            horizontal_alignment="center",
                            spacing=10,
                            controls=[
                                ft.Icon(ft.Icons.NOTIFICATIONS_NONE, size=50, color="#555555"),
                                ft.Text("Nessuna notifica", color="#666666", italic=True),
                            ]
                        )
                    )
                )
            else:
                for i, n in enumerate(reversed(u.notifiche)):
                    approvata = n["tipo"] == "approvata"
                    icona     = ft.Icons.CHECK_CIRCLE if approvata else ft.Icons.CANCEL
                    colore    = "green" if approvata else "red"
                    testo     = f"'{n['titolo']}' è stata approvata e aggiunta al catalogo!" if approvata else f"'{n['titolo']}' è stata rifiutata dall'admin."
                    letto     = n.get("letto", False)

                    lista.controls.append(
                        ft.Container(
                            padding=14,
                            border_radius=12,
                            bgcolor="#242424" if letto else "#1e1e2e",
                            border=ft.border.all(1, "#333333" if letto else colore),
                            content=ft.Row(
                                alignment="spaceBetween",
                                controls=[
                                    ft.Row(
                                        spacing=14,
                                        controls=[
                                            ft.Icon(icona, color=colore, size=30),
                                            ft.Column(
                                                spacing=3,
                                                controls=[
                                                    ft.Text(
                                                        "Proposta approvata ✅" if approvata else "Proposta rifiutata ❌",
                                                        weight="bold", size=14, color=colore
                                                    ),
                                                    ft.Text(testo, size=12, color="#aaaaaa"),
                                                ]
                                            )
                                        ]
                                    ),
                                    ft.IconButton(
                                        icon=ft.Icons.CLOSE,
                                        icon_color="#555555",
                                        icon_size=18,
                                        tooltip="Segna come letta",
                                        on_click=lambda e, idx=len(u.notifiche)-1-i: segna_letta(idx)
                                    )
                                ]
                            )
                        )
                    )
            return lista

        def segna_letta(idx):
            u.notifiche[idx]["letto"] = True
            badge_notifiche.value = ""
            salva_utenti(utenti)
            mostra("notifiche")

        def segna_tutte_lette(e):
            for n in u.notifiche:
                n["letto"] = True
            badge_notifiche.value = ""
            salva_utenti(utenti)
            mostra("notifiche")

        def cancella_tutte(e):
            u.notifiche.clear()
            badge_notifiche.value = ""
            salva_utenti(utenti)
            mostra("notifiche")

        non_lette = sum(1 for n in u.notifiche if not n.get("letto", False))

        return ft.Container(
            padding=25,
            content=ft.Column(
                spacing=15,
                controls=[
                    ft.Row(
                        alignment="spaceBetween",
                        controls=[
                            ft.Text("🔔 Notifiche", size=26, weight="bold"),
                            ft.Row(
                                spacing=10,
                                controls=[
                                    ft.TextButton(
                                        "Segna tutte come lette",
                                        style=ft.ButtonStyle(color="#aaaaaa"),
                                        on_click=segna_tutte_lette,
                                        visible=non_lette > 0
                                    ),
                                    ft.TextButton(
                                        "Cancella tutte",
                                        style=ft.ButtonStyle(color="#f5c518"),
                                        on_click=cancella_tutte,
                                        visible=len(u.notifiche) > 0
                                    ),
                                ]
                            )
                        ]
                    ),
                    ft.Text(
                        f"{non_lette} non lette" if non_lette > 0 else "tutto letto",
                        size=13, color="#aaaaaa"
                    ),
                    ft.Divider(color="#333333"),
                    build(),
                ]
            )
        )
    # ─────────────────────────────────────────
    #  LAYOUT
    # ─────────────────────────────────────────
    mostra("catalogo")

    return [
        ft.Column(
            expand=True,
            spacing=0,
            controls=[
                navbar,
                ft.Container(expand=True, content=corpo)
            ]
        )
    ]