# ═══════════════════════════════════════════════════════════════
#  views/admin.py — Pannello di amministrazione DleoStreaming
#
#  Accessibile solo con le credenziali admin hardcoded.
#  Contiene le sezioni:
#   - Catalogo:    visualizza, modifica ed elimina contenuti
#   - Aggiungi:    aggiunge nuovi contenuti con autocompletamento TMDB
#   - Utenti:      visualizza gli utenti registrati
#   - Statistiche: contatori del catalogo e proposte
#   - Proposte:    approva o rifiuta le proposte dei clienti
# ═══════════════════════════════════════════════════════════════

import flet as ft
from streaming import (
    Film, SerieTV, salva_catalogo, salva_utenti,
    salva_contenuti_in_attesa
)


def view_admin(page, catalogo, utenti, contenuti_in_attesa, go):
    """
    Vista principale dell'admin.
    Riceve catalogo, utenti e contenuti_in_attesa per riferimento —
    qualsiasi modifica si riflette automaticamente sui dati in memoria.
    """

    corpo = ft.Column(
    expand=True,
    scroll="auto",
    spacing=0,
)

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

    in_attesa_count = ft.Text("", color="#f5c518", size=10, weight="bold")

    def aggiorna_badge():
        n = len(contenuti_in_attesa)
        in_attesa_count.value = f"({n})" if n > 0 else ""
        page.update()

    navbar = ft.Container(
        bgcolor="#242424",
        padding=ft.Padding(10, 8, 10, 8),
        border=ft.border.only(bottom=ft.BorderSide(1, "#333333")),
        content=ft.Row(
            alignment="spaceBetween",
            controls=[
                # logo + badge admin
                ft.Row(
                    spacing=4,
                    controls=[
                        ft.Icon(ft.Icons.PLAY_CIRCLE_FILLED, color="#f5c518", size=24),
                        ft.Text("Dleo", size=16, weight="bold", color="white"),
                        ft.Container(
                            bgcolor="#f5c518",
                            border_radius=4,
                            padding=ft.Padding(5, 2, 5, 2),
                            content=ft.Text("ADMIN", size=9, color="white", weight="bold")
                        )
                    ]
                ),
                # nav icone
                ft.Row(
                    spacing=0,
                    controls=[
                        nav_btn("Catalogo",    ft.Icons.MOVIE,          "catalogo"),
                        nav_btn("Aggiungi",    ft.Icons.ADD_CIRCLE,     "aggiungi"),
                        nav_btn("Utenti",      ft.Icons.PEOPLE,         "utenti"),
                        nav_btn("Statistiche", ft.Icons.BAR_CHART,      "statistiche"),
                        ft.Stack(
                            controls=[
                                ft.IconButton(
                                    icon=ft.Icons.PENDING_ACTIONS,
                                    icon_color="#ffffff",
                                    icon_size=22,
                                    tooltip="Proposte",
                                    on_click=lambda e: mostra("proposte")
                                ),
                                ft.Container(
                                    right=4, top=4,
                                    visible=len(contenuti_in_attesa) > 0,
                                    bgcolor="#f5c518",
                                    border_radius=10,
                                    padding=ft.Padding(3, 0, 3, 0),
                                    content=in_attesa_count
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
                    tooltip="Logout",
                    on_click=lambda e: go("home")
                )
            ]
        )
    )

    # ─────────────────────────────────────────
    #  ROUTER INTERNO
    # ─────────────────────────────────────────
    def mostra(sezione):
        corpo.controls.clear()
        match sezione:
            case "catalogo":    corpo.controls.append(sezione_catalogo())
            case "aggiungi":    corpo.controls.append(sezione_aggiungi())
            case "utenti":      corpo.controls.append(sezione_utenti())
            case "statistiche": corpo.controls.append(sezione_statistiche())
            case "proposte":    corpo.controls.append(sezione_proposte())
        aggiorna_badge()
    # ─────────────────────────────────────────
    #  DETTAGLIO OVERLAY
    # ─────────────────────────────────────────
    # apri_dettaglio mostra un overlay (pannello sovrapposto) con tutti
    # i dettagli del contenuto e i bottoni modifica/elimina
    def apri_dettaglio(i):
        c    = catalogo[i]
        icone_tipo = {"film":"🎬 Film","documentario":"🎥 Documentario","cortometraggio":"🎞 Cortometraggio"}
        tipo = icone_tipo.get(getattr(c,"sottotipo","film"), "🎬 Film") if isinstance(c, Film) else "📺 Serie TV"

        if isinstance(c, Film):
            extra = ft.Text(f"⏱ Durata: {c.durata} minuti", size=13, color="#f5c518")
        else:
            extra = ft.Text(f"📺 {c.num_stagioni} stagioni · {c.num_episodi} episodi", size=13, color="#f5c518")

        def chiudi(e):
            page.overlay.clear()
            page.update()

        overlay = ft.Container(
            expand=True,
            bgcolor="#00000066",
            alignment=ft.Alignment(0, 0),
            on_click=chiudi,
            content=ft.Container(
                width=380,
                padding=25,
                border_radius=20,
                bgcolor="#242424",
                on_click=lambda e: None,
                content=ft.Column(
                    horizontal_alignment="center",
                    spacing=12,
                    controls=[
                        ft.Image(
                            src=f"https://via.placeholder.com/300x400.png?text={c.titolo.replace(' ', '+')}",
                            width=180, height=250,
                            fit="cover",
                            border_radius=12,
                        ),
                        ft.Text(c.titolo, size=20, weight="bold", text_align="center"),
                        ft.Text(tipo, size=13, color="#aaaaaa"),
                        ft.Text(f"📅 {c.anno}  ·  🎭 {c.genere}", size=13),
                        extra,
                        ft.Divider(color="#333333"),
                        ft.Row(
                            alignment="center",
                            spacing=12,
                            controls=[
                                ft.ElevatedButton(
                                    "✏️ Modifica",
                                    bgcolor="#f5c518",
                                    color="#ffffff",
                                    on_click=lambda e, i=i: [chiudi(e), apri_modifica(i)]
                                ),
                                ft.ElevatedButton(
                                    "🗑 Elimina",
                                    bgcolor="#f5c518",
                                    color="#ffffff",
                                    on_click=lambda e, i=i: [chiudi(e), conferma_elimina(i)]
                                ),
                                ft.TextButton(
                                    "Chiudi",
                                    style=ft.ButtonStyle(color="#aaaaaa"),
                                    on_click=chiudi
                                ),
                            ]
                        )
                    ]
                )
            )
        )

        page.overlay.clear()
        page.overlay.append(overlay)
        page.update()

    # ─────────────────────────────────────────
    #  MODIFICA OVERLAY
    # ─────────────────────────────────────────
    # apri_modifica carica tutti i dati esistenti nei campi del form
    # precompilati — l'utente modifica solo quello che vuole
    def apri_modifica(i):
        from streaming import Stagione, Episodio
        import threading

        c = catalogo[i]
        is_serie = isinstance(c, SerieTV)

        # ── ricostruisci stagioni_dati dall'oggetto esistente ──
        stagioni_dati   = {}
        stagione_attiva = {"n": 1}
        if is_serie:
            for stag in c.stagioni:
                stagioni_dati[stag.numero] = [
                    {
                        "titolo":      ep.titolo,
                        "durata":      ep.durata,
                        "descrizione": ep.descrizione,
                        "video_url":   getattr(ep, "video_url", ""),
                    }
                    for ep in stag.episodi
                ]
        f_titolo     = ft.TextField(label="Titolo",       value=c.titolo,           width=420, bgcolor="#242424", border_color="#333333", focused_border_color="#f5c518", color="#ffffff")
        f_anno       = ft.TextField(label="Anno",         value=str(c.anno),        width=130, bgcolor="#242424", border_color="#333333", focused_border_color="#f5c518", color="#ffffff")
        f_regista    = ft.TextField(label="Regista",      value=getattr(c,"regista",""),   width=420, bgcolor="#242424", border_color="#333333", focused_border_color="#f5c518", color="#ffffff")
        f_cast       = ft.TextField(label="Cast",         value=getattr(c,"cast",""),      width=420, bgcolor="#242424", border_color="#333333", focused_border_color="#f5c518", color="#ffffff")
        f_desc       = ft.TextField(label="Sinossi",      value=getattr(c,"descrizione",""), width=420, bgcolor="#242424", border_color="#333333", focused_border_color="#f5c518", color="#ffffff", multiline=True, min_lines=3, max_lines=5)
        f_poster_url = ft.TextField(label="URL Poster",   value=getattr(c,"poster_url",""),  width=420, bgcolor="#242424", border_color="#333333", focused_border_color="#f5c518", color="#ffffff")
        f_banner_url = ft.TextField(label="URL Banner",   value=getattr(c,"banner_url",""),  width=420, bgcolor="#242424", border_color="#333333", focused_border_color="#f5c518", color="#ffffff")
        f_video_url  = ft.TextField(label="URL Video",    value=getattr(c,"video_url",""),   width=420, bgcolor="#242424", border_color="#333333", focused_border_color="#f5c518", color="#ffffff")
        f_durata     = ft.TextField(label="Durata (min)", value=str(c.durata) if isinstance(c, Film) else "", width=150, bgcolor="#242424", border_color="#333333", focused_border_color="#f5c518", color="#ffffff")

        num_stagioni_dd = ft.Dropdown(
            label="N. stagioni", width=160, bgcolor="#242424",
            value=str(c.num_stagioni) if is_serie else "1",
            options=[ft.dropdown.Option(str(i)) for i in range(1, 21)]
        )

        # ── anteprima poster ──
        preview_poster = ft.Image(
            src=getattr(c, "poster_url", "") or "https://via.placeholder.com/140x200.png?text=Poster",
            width=140, height=200, fit="cover", border_radius=10
        )

        def aggiorna_preview(e):
            if f_poster_url.value.strip():
                preview_poster.src = f_poster_url.value.strip()
                page.update()

        f_poster_url.on_change = aggiorna_preview
        tab_stagioni      = ft.Row(spacing=8, wrap=True)
        lista_episodi_col = ft.Column(spacing=10)

        def build_tab_stagioni():
            tab_stagioni.controls.clear()
            n = int(num_stagioni_dd.value or "1")
            for idx in range(1, n + 1):
                attivo = stagione_attiva["n"] == idx
                tab_stagioni.controls.append(
                    ft.Container(
                        border_radius=8,
                        bgcolor="#f5c518" if attivo else "#333333",
                        padding=ft.Padding(14, 6, 14, 6),
                        ink=True,
                        on_click=lambda e, idx=idx: cambia_stagione(idx),
                        content=ft.Text(f"S{idx}", size=13, color="#ffffff", weight="bold" if attivo else "normal")
                    )
                )

        def cambia_stagione(n):
            stagione_attiva["n"] = n
            build_tab_stagioni()
            build_lista_episodi()
            page.update()

        def build_lista_episodi():
            lista_episodi_col.controls.clear()
            n_stag = stagione_attiva["n"]
            eps    = stagioni_dati.get(n_stag, [])

            lista_episodi_col.controls.append(
                ft.Text(f"Stagione {n_stag} — {len(eps)} episodi", size=13, weight="bold", color="#ffffff")
            )

            for idx, ep in enumerate(eps):
                video_url  = ep.get("video_url", "")
                video_label = f"🔗 {video_url[:40]}..." if len(video_url) > 40 else f"🔗 {video_url}" if video_url else ""
                lista_episodi_col.controls.append(
                    ft.Container(
                        padding=10, border_radius=10, bgcolor="#2d2d2d",
                        border=ft.border.all(1, "#333333"),
                        content=ft.Row(alignment="spaceBetween", controls=[
                            ft.Column(spacing=2, controls=[
                                ft.Text(f"Ep.{idx+1} — {ep['titolo']}", weight="bold", size=13),
                                ft.Text(f"⏱ {ep['durata']} min", size=11, color="#f5c518"),
                                ft.Text(ep.get("descrizione",""), size=11, color=ft.Colors.with_opacity(0.5,"#242424"), italic=True) if ep.get("descrizione") else ft.Text(""),
                                ft.Text(video_label, size=10, color=ft.Colors.with_opacity(0.4,"#242424")) if video_label else ft.Text(""),
                            ]),
                            ft.IconButton(icon=ft.Icons.DELETE_OUTLINE, icon_color="#ef4444", icon_size=18,
                                on_click=lambda e, idx=idx: rimuovi_episodio(idx))
                        ])
                    )
                )
            ep_titolo = ft.TextField(label="Titolo episodio", width=200, bgcolor="#242424", border_color="#333333", focused_border_color="#f5c518", color="#ffffff")
            ep_durata = ft.TextField(label="Durata (min)",    width=100, bgcolor="#242424", border_color="#333333", focused_border_color="#f5c518", color="#ffffff")
            ep_desc   = ft.TextField(label="Descrizione",     width=310, bgcolor="#242424", border_color="#333333", focused_border_color="#f5c518", color="#ffffff", multiline=True, min_lines=2)
            ep_video  = ft.TextField(label="URL Video episodio", width=310, prefix_icon=ft.Icons.PLAY_CIRCLE, bgcolor="#242424", border_color="#333333", focused_border_color="#f5c518", color="#ffffff")

            def aggiungi_ep(e):
                t = (ep_titolo.value or "").strip()
                d = (ep_durata.value or "").strip()
                if not t or not d: return
                try:
                    d_int = int(d)
                    if d_int <= 0: raise ValueError
                except: return
                ns = stagione_attiva["n"]
                if ns not in stagioni_dati: stagioni_dati[ns] = []
                stagioni_dati[ns].append({
                    "titolo":      t,
                    "durata":      d_int,
                    "descrizione": (ep_desc.value or "").strip(),
                    "video_url":   (ep_video.value or "").strip(),
                })
                ep_titolo.value = ep_durata.value = ep_desc.value = ep_video.value = ""
                build_lista_episodi()
                page.update()

            lista_episodi_col.controls.extend([
                ft.Divider(color="#333333"),
                ft.Text("➕ Nuovo episodio", size=13, weight="bold", color=ft.Colors.with_opacity(0.5,"#242424")),
                ft.Row(spacing=8, controls=[ep_titolo, ep_durata]),
                ep_desc, ep_video,
                ft.ElevatedButton("Aggiungi episodio", icon=ft.Icons.ADD, bgcolor="#333333", color="#ffffff", on_click=aggiungi_ep)
            ])

        def rimuovi_episodio(idx):
            ns = stagione_attiva["n"]
            if ns in stagioni_dati and idx < len(stagioni_dati[ns]):
                stagioni_dati[ns].pop(idx)
            build_lista_episodi()
            page.update()

        def on_num_stagioni_change(e):
            stagione_attiva["n"] = 1
            build_tab_stagioni()
            build_lista_episodi()
            page.update()

        num_stagioni_dd.on_change = on_num_stagioni_change

        if is_serie:
            build_tab_stagioni()
            build_lista_episodi()

        errore = ft.Text("", color="#ef4444", size=12)
        esito  = ft.Text("", color="#22c55e", size=12)

        def salva(e):
            errore.value = ""
            esito.value  = ""
            try:
                c.titolo      = f_titolo.value.strip()
                c.anno        = int(f_anno.value.strip())
                c.genere      = f_genere_field.value.strip() if hasattr(c, "genere") else c.genere
                c.descrizione = f_desc.value.strip()
                c.regista     = f_regista.value.strip()
                c.cast        = f_cast.value.strip()
                c.poster_url  = f_poster_url.value.strip()
                c.banner_url  = f_banner_url.value.strip()
                c.video_url   = f_video_url.value.strip()
                if isinstance(c, Film):
                    c.sottotipo = sottotipo_dd.value

                if isinstance(c, Film):
                    c.durata = int(f_durata.value.strip())
                else:
                    c.num_stagioni = int(num_stagioni_dd.value or "1")
                    tot_ep = sum(len(eps) for eps in stagioni_dati.values())
                    c.num_episodi  = tot_ep
                    # ricostruisci stagioni
                    c.stagioni = []
                    for ns in range(1, c.num_stagioni + 1):
                        stag = Stagione(ns)
                        for idx2, ep in enumerate(stagioni_dati.get(ns, []), 1):
                            stag.aggiungi_episodio(Episodio(idx2, ep["titolo"], ep["durata"], ep["descrizione"], ep.get("video_url","")))
                        c.stagioni.append(stag)

                salva_catalogo(catalogo)
                esito.value = "✅ Salvato!"
                page.update()
                import time as t2
                import threading
                def chiudi_dopo():
                    t2.sleep(1)
                    page.overlay.clear()
                    try:
                        page.update()
                        mostra("catalogo")
                    except: pass
                threading.Thread(target=chiudi_dopo, daemon=True).start()

            except Exception as ex:
                errore.value = f"errore: {str(ex)[:60]}"
                page.update()

        def chiudi(e):
            page.overlay.clear()
            page.update()

        f_genere_field = ft.TextField(label="Genere", value=c.genere, width=420, bgcolor="#242424", border_color="#333333", focused_border_color="#f5c518", color="#ffffff")

        sottotipo_dd = ft.Dropdown(
            label="Tipo", width=200, bgcolor="#242424",
            value=getattr(c, "sottotipo", "film") if isinstance(c, Film) else "serie",
            options=[
                ft.dropdown.Option("film",           "🎬 Film"),
                ft.dropdown.Option("documentario",   "🎥 Documentario"),
                ft.dropdown.Option("cortometraggio", "🎞 Cortometraggio"),
                ft.dropdown.Option("serie",          "📺 Serie TV"),
            ],
            disabled=True 
        )
        campi_tipo = ft.Column(spacing=12, controls=[f_durata] if isinstance(c, Film) else [
            num_stagioni_dd,
            ft.Text("📺 Episodi per stagione", size=14, weight="bold", color=ft.Colors.with_opacity(0.7,"#242424")),
            tab_stagioni,
            lista_episodi_col,
        ])

        overlay = ft.Container(
            expand=True,
            bgcolor="#00000066",
            alignment=ft.Alignment(0, 0),
            on_click=chiudi,
            content=ft.Container(
                width=520,
                height=700,
                padding=25,
                border_radius=20,
                bgcolor="#242424",
                on_click=lambda e: None,
                content=ft.Column(
                    spacing=12,
                    scroll="auto",
                    controls=[
                        ft.Row(alignment="spaceBetween", controls=[
                            ft.Text("✏️ Modifica contenuto", size=20, weight="bold", color="#ffffff"),
                            ft.IconButton(icon=ft.Icons.CLOSE, icon_color=ft.Colors.with_opacity(0.5,"#242424"), on_click=chiudi)
                        ]),
                        ft.Divider(color="#333333"),

                        ft.Text("📋 Info principali", size=13, weight="bold", color=ft.Colors.with_opacity(0.6,"#242424")),
                        sottotipo_dd,
                        ft.Row(spacing=10, controls=[
                            preview_poster,
                            ft.Column(spacing=10, controls=[f_titolo, f_anno, f_genere_field])
                        ]),
                        f_regista, f_cast, f_desc,

                        ft.Divider(color="#333333"),
                        ft.Text("🖼 Immagini & Video", size=13, weight="bold", color=ft.Colors.with_opacity(0.6,"#242424")),
                        f_poster_url, f_banner_url, f_video_url,

                        ft.Divider(color="#333333"),
                        ft.Text("🎬 Dettagli tecnici", size=13, weight="bold", color=ft.Colors.with_opacity(0.6,"#242424")),
                        campi_tipo,

                        ft.Divider(color="#333333"),
                        errore, esito,
                        ft.Row(alignment="center", spacing=12, controls=[
                            ft.ElevatedButton("💾 Salva modifiche", bgcolor="#f5c518", color="#000000", width=200, on_click=salva),
                            ft.TextButton("Annulla", style=ft.ButtonStyle(color=ft.Colors.with_opacity(0.5,"#242424")), on_click=chiudi)
                        ])
                    ]
                )
            )
        )

        page.overlay.clear()
        page.overlay.append(overlay)
        page.update()

    # ─────────────────────────────────────────
    #  ELIMINA CONFERMA
    # ─────────────────────────────────────────
    # conferma_elimina mostra un dialogo di conferma prima di eliminare
    # per evitare eliminazioni accidentali
    def conferma_elimina(i):
        c = catalogo[i]

        def elimina(e):
            catalogo.pop(i)
            salva_catalogo(catalogo)
            page.overlay.clear()
            page.update()
            mostra("catalogo")

        def chiudi(e):
            page.overlay.clear()
            page.update()

        overlay = ft.Container(
            expand=True,
            bgcolor="#00000066",
            alignment=ft.Alignment(0, 0),
            content=ft.Container(
                width=340,
                padding=25,
                border_radius=20,
                bgcolor="#242424",
                content=ft.Column(
                    horizontal_alignment="center",
                    spacing=16,
                    controls=[
                        ft.Icon(ft.Icons.WARNING_ROUNDED, size=50, color="#f5c518"),
                        ft.Text("Conferma eliminazione", size=18, weight="bold"),
                        ft.Text(
                            f"Vuoi eliminare '{c.titolo}'?\nL'operazione è irreversibile.",
                            text_align="center",
                            color="#aaaaaa",
                            size=13
                        ),
                        ft.Row(
                            alignment="center",
                            spacing=12,
                            controls=[
                                ft.ElevatedButton(
                                    "Elimina",
                                    bgcolor="#f5c518",
                                    color="#ffffff",
                                    on_click=elimina
                                ),
                                ft.TextButton(
                                    "Annulla",
                                    style=ft.ButtonStyle(color="#aaaaaa"),
                                    on_click=chiudi
                                )
                            ]
                        )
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
    # Mostra tutti i contenuti come card con poster TMDB.
    # Ogni card è cliccabile per aprire il pannello dettaglio.
    # Filtri: tipo (film/serie) e ricerca per titolo/genere.
    def sezione_catalogo():
        from streaming import get_poster
        import threading

        grid   = ft.Row(wrap=True, spacing=15, run_spacing=15)
        carica_label = ft.Text("", size=12, color="#666666", italic=True)

        search = ft.TextField(
            hint_text="Cerca per titolo o genere...",
            prefix_icon=ft.Icons.SEARCH,
            width=260,
            bgcolor="#242424",
            border_color="grey",
            focused_border_color="#f5c518", color="#ffffff")
        filtro_tipo = ft.Dropdown(
            width=130, value="tutti", label="Tipo",
            options=[
                ft.dropdown.Option("tutti"),
                ft.dropdown.Option("film"),
                ft.dropdown.Option("serie"),
            ]
        )
        generi_disponibili = sorted(set(c.genere for c in catalogo))
        filtro_genere = ft.Dropdown(
            width=160, value="tutti", label="Genere",
            options=[ft.dropdown.Option("tutti")] + [ft.dropdown.Option(g) for g in generi_disponibili]
        )
        ordinamento = ft.Dropdown(
            width=140, value="titolo", label="Ordina",
            options=[
                ft.dropdown.Option("titolo"),
                ft.dropdown.Option("anno"),
                ft.dropdown.Option("voto"),
            ]
        )
        poster_cache = {}

        def get_poster_cached(titolo):
            if titolo not in poster_cache:
                poster_cache[titolo] = get_poster(titolo)
            return poster_cache[titolo]

        def card_admin(i, c):
            icone_tipo2 = {"film":"Film","documentario":"Doc","cortometraggio":"Short"}
            tipo   = icone_tipo2.get(getattr(c,"sottotipo","film"), "Film") if isinstance(c, Film) else "Serie"
            colore = "#f5c518" if isinstance(c, Film) else "#22c55e"
            media  = c.media_rating() if hasattr(c, "media_rating") else 0

            if isinstance(c, Film):
                dettaglio = f"⏱ {c.durata} min"
            else:
                dettaglio = f"📺 {c.num_stagioni} stagioni · {c.num_episodi} ep."

            return ft.Container(
                width=195,
                border_radius=14,
                bgcolor="#242424",
                padding=10,
                ink=True,
                on_click=lambda e, i=i: apri_dettaglio(i),
                content=ft.Column(
                    spacing=7,
                    controls=[
                        ft.Stack(
                            controls=[
                                ft.Image(
                                    src=get_poster_cached(c.titolo),
                                    width=175, height=245,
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
                        ft.Row(
                            alignment="spaceBetween",
                            controls=[
                                ft.IconButton(
                                    icon=ft.Icons.EDIT,
                                    icon_color="#f5c518", icon_size=20,
                                    tooltip="Modifica",
                                    on_click=lambda e, i=i: apri_modifica(i)
                                ),
                                ft.IconButton(
                                    icon=ft.Icons.DELETE,
                                    icon_color="#f5c518", icon_size=20,
                                    tooltip="Elimina",
                                    on_click=lambda e, i=i: conferma_elimina(i)
                                ),
                            ]
                        )
                    ]
                )
            )

        def aggiorna(e=None):
            query      = (search.value or "").lower().strip()
            tipo_sel   = filtro_tipo.value
            genere_sel = filtro_genere.value
            ordine     = ordinamento.value

            risultati = []
            for idx, c in enumerate(catalogo):
                tipo = "film" if isinstance(c, Film) else "serie"
                if query and query not in c.titolo.lower() and query not in c.genere.lower():
                    continue
                if tipo_sel != "tutti" and tipo != tipo_sel:
                    continue
                if genere_sel != "tutti" and c.genere != genere_sel:
                    continue
                risultati.append((idx, c))

            if ordine == "titolo":
                risultati.sort(key=lambda x: x[1].titolo.lower())
            elif ordine == "anno":
                risultati.sort(key=lambda x: x[1].anno, reverse=True)
            elif ordine == "voto":
                risultati.sort(key=lambda x: x[1].media_rating() if hasattr(x[1], "media_rating") else 0, reverse=True)

            grid.controls.clear()
            carica_label.value = f"{len(risultati)} contenuti" if risultati else ""

            if not risultati:
                grid.controls.append(ft.Text("Nessun contenuto trovato", color="#666666"))
            else:
                # carica poster in background
                def carica_poster():
                    for idx, c in risultati:
                        get_poster_cached(c.titolo)
                    grid.controls.clear()
                    grid.controls.extend([card_admin(i, c) for i, c in risultati])
                    try:
                        page.update()
                    except:
                        pass

                grid.controls.extend([card_admin(i, c) for i, c in risultati])
                threading.Thread(target=carica_poster, daemon=True).start()

            page.update()

        search.on_change      = aggiorna
        filtro_tipo.on_change = aggiorna
        filtro_genere.on_change = aggiorna
        ordinamento.on_change = aggiorna
        aggiorna()

        return ft.Container(
            bgcolor="#1a1a1a",
            padding=25,
            content=ft.Column(
                spacing=15,
                controls=[
                    ft.Text("📋 Catalogo", size=26, weight="bold"),
                    ft.Text("Clicca su una card per dettagli completi", size=12, color="#666666", italic=True),
                    ft.Row(wrap=True, spacing=10, controls=[search, filtro_tipo, filtro_genere, ordinamento]),
                    carica_label,
                    ft.Divider(color="#333333"),
                    grid,
                ]
            )
        )

    # ─────────────────────────────────────────
    #  SEZIONE AGGIUNGI
    # ─────────────────────────────────────────
    # ─── SEZIONE AGGIUNGI ───────────────────────────────────────────
    # Form completo per aggiungere nuovi contenuti.
    # Navbar in cima per scegliere il tipo (Film/Serie/Doc/Short).
    # Autocompletamento TMDB: digita il titolo → seleziona → campi precompilati.
    def sezione_aggiungi():
        from streaming import cerca_tmdb_suggerimenti, cerca_info_tmdb, Stagione, Episodio
        from datetime import datetime
        import threading, time

        # ── stato ──
        tipo_corrente   = {"valore": "film"}
        stagioni_dati   = {}
        stagione_attiva = {"n": 1}
        timer_tmdb      = {"t": None}
        timer_search    = {"last": 0}
        generi_sel_set  = set()
        tag_list        = []

        # ── corpo del form (cambia in base al tipo) ──
        form_body = ft.Column(spacing=14, scroll="auto")

        # ── NAVBAR TIPO ──
        TIPI = [
            ("film",           "🎬", "Film"),
            ("serie",          "📺", "Serie TV"),
            ("documentario",   "🎥", "Documentario"),
            ("cortometraggio", "🎞", "Cortometraggio"),
        ]

        nav_tabs = ft.Row(spacing=0)

        def build_nav():
            nav_tabs.controls.clear()
            for key, icon, label in TIPI:
                attivo = tipo_corrente["valore"] == key
                nav_tabs.controls.append(
                    ft.Container(
                        padding=ft.Padding(18, 10, 18, 10),
                        border=ft.border.only(bottom=ft.BorderSide(3, "#f5c518" if attivo else "transparent")),
                        ink=True,
                        on_click=lambda e, k=key: cambia_tipo(k),
                        content=ft.Row(spacing=6, controls=[
                            ft.Text(icon, size=16),
                            ft.Text(label, size=14,
                                weight="bold" if attivo else "normal",
                                color="#ffffff" if attivo else "#888888"),
                        ])
                    )
                )

        def cambia_tipo(key):
            tipo_corrente["valore"] = key
            build_nav()
            build_form()
            page.update()

        # ── CAMPI COMUNI ──
        f_titolo     = ft.TextField(label="Titolo",                width=420, prefix_icon=ft.Icons.MOVIE,          bgcolor="#242424", border_color="#333333", focused_border_color="#f5c518", color="#ffffff")
        f_anno       = ft.TextField(label="Anno",                  width=130, prefix_icon=ft.Icons.CALENDAR_TODAY, bgcolor="#242424", border_color="#333333", focused_border_color="#f5c518", color="#ffffff")
        f_regista    = ft.TextField(label="Regista/Creatore",      width=420, prefix_icon=ft.Icons.PERSON,         bgcolor="#242424", border_color="#333333", focused_border_color="#f5c518", color="#ffffff")
        f_cast       = ft.TextField(label="Cast principale",       width=420, prefix_icon=ft.Icons.GROUP,          bgcolor="#242424", border_color="#333333", focused_border_color="#f5c518", color="#ffffff")
        f_desc       = ft.TextField(label="Sinossi",               width=420, prefix_icon=ft.Icons.DESCRIPTION,    bgcolor="#242424", border_color="#333333", focused_border_color="#f5c518", color="#ffffff", multiline=True, min_lines=3, max_lines=5)
        f_poster_url = ft.TextField(label="URL Poster (300x450)",  width=420, prefix_icon=ft.Icons.IMAGE,          bgcolor="#242424", border_color="#333333", focused_border_color="#f5c518", color="#ffffff")
        f_banner_url = ft.TextField(label="URL Banner (1920x1080)",width=420, prefix_icon=ft.Icons.PANORAMA,       bgcolor="#242424", border_color="#333333", focused_border_color="#f5c518", color="#ffffff")
        f_video_url  = ft.TextField(label="URL Video (HLS/Embed)", width=420, prefix_icon=ft.Icons.PLAY_CIRCLE,    bgcolor="#242424", border_color="#333333", focused_border_color="#f5c518", color="#ffffff")
        f_durata     = ft.TextField(label="Durata (minuti)",       width=150, prefix_icon=ft.Icons.TIMER,          bgcolor="#242424", border_color="#333333", focused_border_color="#f5c518", color="#ffffff")
        f_tag_input  = ft.TextField(label="Tag (premi Invio)",     width=420, prefix_icon=ft.Icons.TAG,            bgcolor="#242424", border_color="#333333", focused_border_color="#f5c518", color="#ffffff")

        paese_dd = ft.Dropdown(label="Paese", width=180, value="Italia", bgcolor="#242424", options=[
            ft.dropdown.Option(p) for p in ["Italia","USA","UK","Francia","Germania","Giappone","Spagna","Corea del Sud","Altro"]
        ])
        eta_dd = ft.Dropdown(label="Età", width=140, value="Per tutti", bgcolor="#242424", options=[
            ft.dropdown.Option(e) for e in ["Per tutti","VM7","VM12","VM14","VM16","VM18","18+"]
        ])
        risoluzione_dd = ft.Dropdown(label="Risoluzione", width=140, value="1080p", bgcolor="#242424", options=[
            ft.dropdown.Option(r) for r in ["4K","1080p","720p","480p"]
        ])
        lingua_dd = ft.Dropdown(label="Lingua", width=160, value="Italiano", bgcolor="#242424", options=[
            ft.dropdown.Option(l) for l in ["Italiano","Inglese","Originale","Doppiato","Multilingua"]
        ])
        num_stagioni_dd = ft.Dropdown(label="N. stagioni", width=160, value="1", bgcolor="#242424",
            options=[ft.dropdown.Option(str(i)) for i in range(1, 21)])

        # ── generi ──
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
                        padding=ft.Padding(12, 5, 12, 5),
                        ink=True,
                        on_click=lambda e, g=g: toggle_genere(g),
                        content=ft.Text(g, size=12, color="#ffffff")
                    )
                )

        def toggle_genere(g):
            if g in generi_sel_set:
                generi_sel_set.discard(g)
            else:
                generi_sel_set.add(g)
            build_generi()
            page.update()

        build_generi()

        # ── tag ──
        tag_chips = ft.Row(wrap=True, spacing=6, run_spacing=6)

        def build_tags():
            tag_chips.controls.clear()
            for t in tag_list:
                tag_chips.controls.append(
                    ft.Container(
                        border_radius=20, bgcolor="#333333",
                        padding=ft.Padding(10, 4, 10, 4),
                        content=ft.Row(spacing=5, controls=[
                            ft.Text(f"#{t}", size=12, color="#ffffff"),
                            ft.GestureDetector(
                                content=ft.Icon(ft.Icons.CLOSE, size=12, color="#636366"),
                                on_tap=lambda e, t=t: rimuovi_tag(t)
                            )
                        ])
                    )
                )

        def aggiungi_tag(e):
            val = (f_tag_input.value or "").strip().lstrip("#")
            if val and val not in tag_list:
                tag_list.append(val)
                build_tags()
                f_tag_input.value = ""
                page.update()

        def rimuovi_tag(t):
            if t in tag_list: tag_list.remove(t)
            build_tags()
            page.update()

        f_tag_input.on_submit = aggiungi_tag

        # ── anteprima immagini ──
        preview_poster = ft.Image(src="https://placehold.co/140x200/242424/555555?text=Poster", width=140, height=200, fit="cover", border_radius=10)
        preview_banner = ft.Image(src="https://placehold.co/420x80/1c1c1e/636366?text=Banner",  width=420, height=80,  fit="cover", border_radius=8)

        def aggiorna_preview_poster(e):
            url = (f_poster_url.value or "").strip()
            if url:
                preview_poster.src = url
                page.update()

        def aggiorna_preview_banner(e):
            url = (f_banner_url.value or "").strip()
            if url:
                preview_banner.src = url
                page.update()

        f_poster_url.on_change = aggiorna_preview_poster
        f_banner_url.on_change = aggiorna_preview_banner

        # ── video url validazione ──
        video_status = ft.Text("", size=11, italic=True)

        def valida_video(e):
            url = (f_video_url.value or "").strip()
            if not url:
                video_status.value = ""
                page.update()
                return
            def check():
                try:
                    import requests as req
                    r = req.head(url, timeout=4, allow_redirects=True)
                    video_status.value = "✅ URL raggiungibile" if r.status_code < 400 else f"⚠️ Status {r.status_code}"
                    video_status.color = "#22c55e" if r.status_code < 400 else "#f59e0b"
                except:
                    video_status.value = "❌ URL non raggiungibile"
                    video_status.color = "#ef4444"
                try: page.update()
                except: pass
            threading.Thread(target=check, daemon=True).start()

        f_video_url.on_blur = valida_video

        # ── anno validazione ──
        anno_stato = ft.Text("", size=11)

        def valida_anno(e):
            try:
                a = int((f_anno.value or "").strip())
                if a > datetime.now().year:
                    anno_stato.value = "⚠️ futuro"
                    anno_stato.color = "#f59e0b"
                elif a < 1888:
                    anno_stato.value = "❌ non valido"
                    anno_stato.color = "#ef4444"
                else:
                    anno_stato.value = "✅"
                    anno_stato.color = "#22c55e"
            except:
                anno_stato.value = "❌"
                anno_stato.color = "#ef4444"
            page.update()

        f_anno.on_change = valida_anno

        # ── episodi ──
        tab_stagioni      = ft.Row(spacing=8, wrap=True)
        lista_episodi_col = ft.Column(spacing=10)

        def build_tab_stagioni():
            tab_stagioni.controls.clear()
            n = int(num_stagioni_dd.value or "1")
            for i in range(1, n + 1):
                attivo = stagione_attiva["n"] == i
                tab_stagioni.controls.append(
                    ft.Container(
                        border_radius=8,
                        bgcolor="#f5c518" if attivo else "#333333",
                        padding=ft.Padding(14, 6, 14, 6),
                        ink=True,
                        on_click=lambda e, i=i: cambia_stagione(i),
                        content=ft.Text(f"S{i}", size=13, color="#ffffff", weight="bold" if attivo else "normal")
                    )
                )

        def cambia_stagione(n):
            stagione_attiva["n"] = n
            build_tab_stagioni()
            build_lista_episodi()
            page.update()

        def build_lista_episodi():
            lista_episodi_col.controls.clear()
            n_stag = stagione_attiva["n"]
            eps    = stagioni_dati.get(n_stag, [])
            lista_episodi_col.controls.append(
                ft.Text(f"Stagione {n_stag} — {len(eps)} episodi", size=13, weight="bold", color="#cccccc")
            )
            for i, ep in enumerate(eps):
                video_url = ep.get("video_url", "")
                video_label = f"🔗 {video_url[:45]}..." if len(video_url) > 45 else f"🔗 {video_url}" if video_url else ""
                lista_episodi_col.controls.append(
                    ft.Container(
                        padding=12, border_radius=10, bgcolor="#242424",
                        border=ft.border.all(1, "#333333"),
                        content=ft.Row(alignment="spaceBetween", controls=[
                            ft.Column(spacing=2, controls=[
                                ft.Text(f"Ep.{i+1} — {ep['titolo']}", weight="bold", size=13),
                                ft.Text(f"⏱ {ep['durata']} min", size=11, color="#f5c518"),
                                ft.Text(ep["descrizione"], size=11, color="#888888", italic=True) if ep.get("descrizione") else ft.Text(""),
                                ft.Text(video_label, size=10, color="#666666") if video_label else ft.Text(""),
                            ]),
                            ft.IconButton(icon=ft.Icons.DELETE_OUTLINE, icon_color="#ef4444", icon_size=18,
                                on_click=lambda e, i=i: rimuovi_episodio(i))
                        ])
                    )
                )
            ep_titolo = ft.TextField(label="Titolo episodio", width=210, bgcolor="#242424", border_color="#333333", focused_border_color="#f5c518", color="#ffffff")
            ep_durata = ft.TextField(label="Durata (min)",    width=110, bgcolor="#242424", border_color="#333333", focused_border_color="#f5c518", color="#ffffff")
            ep_desc   = ft.TextField(label="Descrizione",     width=330, bgcolor="#242424", border_color="#333333", focused_border_color="#f5c518", color="#ffffff", multiline=True, min_lines=2)
            ep_video  = ft.TextField(label="URL Video episodio", width=330, prefix_icon=ft.Icons.PLAY_CIRCLE, bgcolor="#242424", border_color="#333333", focused_border_color="#f5c518", color="#ffffff")

            def aggiungi_ep(e):
                t = (ep_titolo.value or "").strip()
                d = (ep_durata.value or "").strip()
                if not t or not d: return
                try:
                    d_int = int(d)
                    if d_int <= 0: raise ValueError
                except: return
                ns = stagione_attiva["n"]
                if ns not in stagioni_dati: stagioni_dati[ns] = []
                stagioni_dati[ns].append({
                    "titolo":      t,
                    "durata":      d_int,
                    "descrizione": (ep_desc.value or "").strip(),
                    "video_url":   (ep_video.value or "").strip(),
                })
                ep_titolo.value = ep_durata.value = ep_desc.value = ep_video.value = ""
                build_lista_episodi()
                page.update()

            lista_episodi_col.controls.extend([
                ft.Divider(color="#333333"),
                ft.Text("➕ Nuovo episodio", size=13, weight="bold", color="#888888"),
                ft.Row(spacing=8, controls=[ep_titolo, ep_durata]),
                ep_desc,
                ep_video,
                ft.ElevatedButton("Aggiungi episodio", icon=ft.Icons.ADD, bgcolor="#333333", color="#ffffff", on_click=aggiungi_ep)
            ])

        def rimuovi_episodio(i):
            ns = stagione_attiva["n"]
            if ns in stagioni_dati and i < len(stagioni_dati[ns]):
                stagioni_dati[ns].pop(i)
            build_lista_episodi()
            page.update()

        def on_num_stagioni_change(e):
            stagione_attiva["n"] = 1
            build_tab_stagioni()
            build_lista_episodi()
            page.update()

        num_stagioni_dd.on_change = on_num_stagioni_change

        # ── messaggi ──
        errore = ft.Text("", color="#ef4444", size=13)
        esito  = ft.Text("", color="#22c55e", size=13)

        # ── AUTOCOMPILAZIONE TMDB MIGLIORATA ──
        suggerimenti_col  = ft.Column(spacing=4, visible=False)
        tmdb_badge        = ft.Container(visible=False)
        caricamento_label = ft.Text("", size=11, color="#f5c518", italic=True)

        def chip_tmdb(s):
            nel_cat = any(c.titolo.lower() == s["titolo"].lower() for c in catalogo)
            voto_col = "#22c55e" if s["voto"] >= 7 else ("#f59e0b" if s["voto"] >= 5 else "#ef4444")
            return ft.Container(
                border_radius=10, bgcolor="#242424",
                border=ft.border.all(1, "#333333"),
                padding=ft.Padding(10, 8, 10, 8),
                ink=True,
                on_click=lambda e, s=s: seleziona_tmdb(s),
                content=ft.Row(spacing=12, controls=[
                    ft.Image(
                        src=s["poster"] or "https://via.placeholder.com/45x60.png?text=?",
                        width=45, height=60, fit="cover", border_radius=6
                    ),
                    ft.Column(spacing=3, controls=[
                        ft.Text(s["titolo"], weight="bold", size=13, color="#ffffff"),
                        ft.Text(f"{s['anno']} · {'Film' if s['tipo']=='film' else 'Serie'}", size=11, color="#888888"),
                        ft.Row(spacing=8, controls=[
                            ft.Text(f"⭐ {s['voto']}", size=11, color=voto_col),
                            ft.Container(
                                border_radius=4, bgcolor="#f5c518" if nel_cat else "#333333",
                                padding=ft.Padding(6, 1, 6, 1),
                                content=ft.Text("Nel catalogo" if nel_cat else "Non presente", size=9, color="#ffffff")
                            )
                        ])
                    ])
                ])
            )

        def seleziona_tmdb(s):
            # chiudi suggerimenti e mostra caricamento
            suggerimenti_col.visible = False
            caricamento_label.value  = "⏳ Caricamento info da TMDB..."
            f_titolo.value           = s["titolo"]
            page.update()

            def carica():
                try:
                    info = cerca_info_tmdb(s["titolo"])
                    if not info:
                        caricamento_label.value = "⚠️ Info non trovate su TMDB"
                        page.update()
                        return

                    # compila tutti i campi
                    f_titolo.value = info["titolo"]
                    f_anno.value   = str(info["anno"])
                    f_desc.value   = info.get("trama", "")

                    if info.get("poster"):
                        f_poster_url.value  = info["poster"]
                        preview_poster.src  = info["poster"]

                    # tipo → cambia navbar
                    nuovo_tipo = info["tipo"] if info["tipo"] in ("film","serie") else "film"
                    tipo_corrente["valore"] = nuovo_tipo
                    build_nav()

                    if nuovo_tipo == "film":
                        dur = info.get("durata", 0)
                        f_durata.value = str(dur) if dur else ""
                    else:
                        num_stagioni_dd.value = str(info.get("stagioni", 1))
                        build_tab_stagioni()
                        build_lista_episodi()

                    # generi
                    generi_sel_set.clear()
                    for g in (info.get("genere") or "").split(", "):
                        g = g.strip()
                        if g and g in GENERI_LISTA:
                            generi_sel_set.add(g)
                    build_generi()
                    build_form()

                    caricamento_label.value = f"✅ Compilato automaticamente da TMDB"
                    caricamento_label.color = "#22c55e"
                except Exception as ex:
                    caricamento_label.value = f"⚠️ Errore: {str(ex)[:50]}"
                    caricamento_label.color = "#f59e0b"
                try: page.update()
                except: pass

            threading.Thread(target=carica, daemon=True).start()

        def on_titolo_change(e):
            query = (f_titolo.value or "").strip()

            # reset
            suggerimenti_col.controls.clear()
            suggerimenti_col.visible = False

            if not query or len(query) < 2:
                caricamento_label.value = ""
                page.update()
                return

            # debounce 500ms
            if timer_tmdb["t"]:
                timer_tmdb["t"].cancel()

            caricamento_label.value = "🔍 Cercando su TMDB..."
            caricamento_label.color = "#f5c518"
            page.update()

            def esegui():
                try:
                    risultati = cerca_tmdb_suggerimenti(query)
                    suggerimenti_col.controls.clear()
                    if risultati:
                        suggerimenti_col.controls.append(
                            ft.Text("Seleziona per compilare automaticamente:", size=11,
                                color="#888888", italic=True)
                        )
                        for s in risultati:
                            suggerimenti_col.controls.append(chip_tmdb(s))
                        suggerimenti_col.visible  = True
                        caricamento_label.value   = f"{len(risultati)} risultati trovati su TMDB"
                        caricamento_label.color   = "#f5c518"
                    else:
                        caricamento_label.value = "Nessun risultato su TMDB"
                        caricamento_label.color = "#666666"
                        suggerimenti_col.visible = False
                except:
                    caricamento_label.value = ""
                    suggerimenti_col.visible = False
                try: page.update()
                except: pass

            t = threading.Timer(0.5, esegui)
            timer_tmdb["t"] = t
            t.start()

        f_titolo.on_change = on_titolo_change

        # ── BUILD FORM DINAMICO ──
        def build_form():
            form_body.controls.clear()
            tipo = tipo_corrente["valore"]
            is_serie = tipo == "serie"

            form_body.controls.extend([
                # titolo + ricerca TMDB
                ft.Text("📋 Informazioni principali", size=14, weight="bold", color="#cccccc"),
                ft.Row(spacing=10, vertical_alignment="center", controls=[f_titolo]),
                caricamento_label,
                suggerimenti_col,
                ft.Row(spacing=10, controls=[f_anno, anno_stato]),
                f_regista, f_cast, f_desc,

                # generi
                ft.Divider(color="#333333"),
                ft.Text("🎭 Generi", size=14, weight="bold", color="#cccccc"),
                generi_chips,
                ft.Row(spacing=10, controls=[paese_dd, eta_dd]),

                # immagini
                ft.Divider(color="#333333"),
                ft.Text("🖼 Immagini", size=14, weight="bold", color="#cccccc"),
                ft.Row(spacing=20, vertical_alignment="start", controls=[
                    ft.Column(horizontal_alignment="center", spacing=6, controls=[
                        ft.Text("Poster", size=11, color="#888888"),
                        preview_poster,
                        f_poster_url,
                    ]),
                    ft.Column(spacing=6, controls=[
                        ft.Text("Banner", size=11, color="#888888"),
                        preview_banner,
                        f_banner_url,
                    ]),
                ]),

                # streaming — URL video solo per film/doc/short, non per serie
                ft.Divider(color="#333333"),
                ft.Text("🎬 Streaming & Tecnico", size=14, weight="bold", color="#cccccc"),
                *([f_video_url, video_status, ft.Row(spacing=10, controls=[risoluzione_dd, lingua_dd])] if not is_serie else
                  [ft.Text("Il video si imposta per ogni episodio nelle stagioni qui sotto.", size=12, color="#666666", italic=True)]),
            ])

            # campi specifici tipo
            if is_serie:
                form_body.controls.extend([
                    ft.Divider(color="#333333"),
                    ft.Text("📺 Stagioni ed Episodi", size=14, weight="bold", color="#cccccc"),
                    num_stagioni_dd,
                    tab_stagioni,
                    lista_episodi_col,
                ])
                build_tab_stagioni()
                build_lista_episodi()
            else:
                form_body.controls.append(f_durata)

            # tag
            form_body.controls.extend([
                ft.Divider(color="#333333"),
                ft.Text("🏷 Tag", size=14, weight="bold", color="#cccccc"),
                f_tag_input, tag_chips,
                ft.Divider(color="#333333"),
                errore, esito,
                ft.ElevatedButton("➕ Aggiungi al catalogo", icon=ft.Icons.ADD,
                    width=420, height=48, bgcolor="#f5c518", color="#000000", on_click=aggiungi),
            ])

        # ── SALVA ──
        def aggiungi(e):
            errore.value = ""
            esito.value  = ""
            t = (f_titolo.value or "").strip()
            a = (f_anno.value or "").strip()
            if not t or not a:
                errore.value = "titolo e anno sono obbligatori"
                page.update()
                return
            for c in catalogo:
                if c.titolo.lower() == t.lower():
                    errore.value = "titolo già presente nel catalogo"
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
            kwargs = dict(
                descrizione = (f_desc.value or "").strip(),
                regista     = (f_regista.value or "").strip(),
                cast        = (f_cast.value or "").strip(),
                paese       = paese_dd.value or "Italia",
                eta         = eta_dd.value or "Per tutti",
                poster_url  = (f_poster_url.value or "").strip(),
                banner_url  = (f_banner_url.value or "").strip(),
                video_url   = (f_video_url.value or "").strip(),
                risoluzione = risoluzione_dd.value or "1080p",
                lingua      = lingua_dd.value or "Italiano",
                tag         = list(tag_list),
            )

            if tipo != "serie":
                try:
                    d = int((f_durata.value or "").strip()) if (f_durata.value or "").strip() else 0
                    if d <= 0: raise ValueError
                except:
                    errore.value = "durata non valida"
                    page.update()
                    return
                nuovo = Film(t, anno_int, genere, d, sottotipo=tipo, **kwargs)
            else:
                n_stag = int(num_stagioni_dd.value or "1")
                tot_ep = sum(len(eps) for eps in stagioni_dati.values())
                nuovo  = SerieTV(t, anno_int, genere, n_stag, tot_ep, **kwargs)
                for ns in range(1, n_stag + 1):
                    stag = Stagione(ns)
                    for idx, ep in enumerate(stagioni_dati.get(ns, []), 1):
                        stag.aggiungi_episodio(Episodio(idx, ep["titolo"], ep["durata"], ep["descrizione"], ep.get("video_url", "")))
                    nuovo.stagioni.append(stag)

            catalogo.append(nuovo)
            salva_catalogo(catalogo)

            # reset completo
            for campo in [f_titolo, f_anno, f_regista, f_cast, f_desc, f_poster_url, f_banner_url, f_video_url, f_durata, f_tag_input]:
                campo.value = ""
            generi_sel_set.clear()
            tag_list.clear()
            stagioni_dati.clear()
            stagione_attiva["n"]    = 1
            tipo_corrente["valore"] = "film"
            caricamento_label.value = ""
            suggerimenti_col.visible = False
            preview_poster.src = "https://via.placeholder.com/140x200.png?text=Poster"
            preview_banner.src = "https://via.placeholder.com/420x80.png?text=Banner"
            build_generi()
            build_tags()
            build_nav()
            build_form()
            esito.value = f"✅ '{t}' aggiunto al catalogo!"
            page.update()

        # ── INIT ──
        build_nav()
        build_form()

        return ft.Container(
            expand=True,
            bgcolor="#1a1a1a",
            content=ft.Column(
                spacing=0,
                controls=[
                    # header
                    ft.Container(
                        padding=ft.Padding(25, 20, 25, 0),
                        bgcolor="#1a1a1a",
                        content=ft.Column(spacing=4, controls=[
                            ft.Text("➕ Aggiungi contenuto", size=26, weight="bold", color="#ffffff"),
                            ft.Text("Digita il titolo per compilazione automatica da TMDB.", size=13, color="#888888"),
                        ])
                    ),
                    # navbar tipi
                    ft.Container(
                        padding=ft.Padding(25, 10, 25, 0),
                        border=ft.border.only(bottom=ft.BorderSide(1, "#333333")),
                        content=nav_tabs,
                    ),
                    # form scrollabile
                    ft.Container(
                        expand=True,
                        padding=ft.Padding(25, 15, 25, 25),
                        bgcolor="#1a1a1a",
                        content=ft.Column(
                            expand=True,
                            scroll="auto",
                            controls=[form_body]
                        )
                    )
                ]
            )
        )

    # ─── SEZIONE UTENTI ─────────────────────────────────────────────
    # Lista di tutti i clienti registrati con statistiche base.
    def sezione_utenti():
        rows = []
        for u in utenti:
            preferiti_count = len(u.preferiti)
            rows.append(
                ft.Container(
                    padding=14,
                    border_radius=10,
                    bgcolor="#242424",
                    content=ft.Row(
                        alignment="spaceBetween",
                        controls=[
                            ft.Row(
                                spacing=14,
                                controls=[
                                    ft.Icon(ft.Icons.PERSON, color="grey", size=30),
                                    ft.Column(
                                        spacing=2,
                                        controls=[
                                            ft.Text(u.username, weight="bold", size=15),
                                            ft.Text(u._email,   size=12, color="#aaaaaa"),
                                        ]
                                    )
                                ]
                            ),
                            ft.Row(
                                spacing=20,
                                controls=[
                                    ft.Column(
                                        horizontal_alignment="center",
                                        spacing=2,
                                        controls=[
                                            ft.Text(str(preferiti_count), size=18, weight="bold", color="#f5c518"),
                                            ft.Text("preferiti", size=11, color="#666666"),
                                        ]
                                    ),
                                    ft.Column(
                                        horizontal_alignment="center",
                                        spacing=2,
                                        controls=[
                                            ft.Text(
                                                str(getattr(u, "tentativi_falliti", 0)),
                                                size=18, weight="bold",
                                                color="#d97706"
                                            ),
                                            ft.Text("tentativi", size=11, color="#666666"),
                                        ]
                                    ),
                                ]
                            )
                        ]
                    )
                )
            )

        if not rows:
            rows.append(ft.Text("Nessun utente registrato", color="#666666", italic=True))

        return ft.Container(
            bgcolor="#1a1a1a",
            padding=25,
            content=ft.Column(
                spacing=15,
                controls=[
                    ft.Text("👥 Utenti registrati", size=26, weight="bold"),
                    ft.Text(f"{len(utenti)} utenti totali", size=13, color="#aaaaaa"),
                    ft.Divider(color="#333333"),
                    *rows,
                ]
            )
        )

    # ─────────────────────────────────────────
    #  SEZIONE STATISTICHE
    # ─────────────────────────────────────────
    # ─── SEZIONE STATISTICHE ────────────────────────────────────────
    # Card con contatori: film, serie, utenti, proposte in attesa.
    def sezione_statistiche():
        film  = sum(1 for c in catalogo if isinstance(c, Film))
        serie = sum(1 for c in catalogo if isinstance(c, SerieTV))
        totale = film + serie
        in_att = len(contenuti_in_attesa)

        def stat_card(valore, etichetta, colore, icona):
            return ft.Container(
                width=180, height=110,
                border_radius=15,
                bgcolor="#242424",
                padding=18,
                content=ft.Column(
                    alignment="center",
                    horizontal_alignment="center",
                    spacing=6,
                    controls=[
                        ft.Icon(icona, color=colore, size=30),
                        ft.Text(str(valore), size=32, weight="bold", color=colore),
                        ft.Text(etichetta, size=12, color="#aaaaaa"),
                    ]
                )
            )

        return ft.Container(
            bgcolor="#1a1a1a",
            padding=25,
            content=ft.Column(
                spacing=20,
                controls=[
                    ft.Text("📊 Statistiche", size=26, weight="bold"),
                    ft.Divider(color="#333333"),
                    ft.Row(
                        wrap=True,
                        spacing=15,
                        run_spacing=15,
                        controls=[
                            stat_card(totale,  "Contenuti totali",  "white",  ft.Icons.INVENTORY),
                            stat_card(film,    "Film",              "blue",   ft.Icons.MOVIE),
                            stat_card(serie,   "Serie TV",          "green",  ft.Icons.TV),
                            stat_card(len(utenti), "Utenti",        "#d97706", ft.Icons.PEOPLE),
                            stat_card(in_att,  "Proposte in attesa","red",   ft.Icons.PENDING_ACTIONS),
                        ]
                    )
                ]
            )
        )

    # ─────────────────────────────────────────
    #  SEZIONE PROPOSTE
    # ─────────────────────────────────────────
    # ─── SEZIONE PROPOSTE ───────────────────────────────────────────
    # Gestisce le proposte inviate dai clienti.
    # Approva → aggiunge al catalogo + invia notifica al cliente.
    # Rifiuta → rimuove la proposta + invia notifica al cliente.
    def sezione_proposte():
        lista = ft.Column(spacing=12)

        def approva(i):
            film = contenuti_in_attesa.pop(i)
            catalogo.append(film)
            salva_catalogo(catalogo)
            salva_contenuti_in_attesa(contenuti_in_attesa)

            proposto_da = getattr(film, "proposto_da", "")
            if proposto_da:
                for ut in utenti:
                    if ut.username == proposto_da:
                        ut.notifiche.append({
                            "tipo":   "approvata",
                            "titolo": film.titolo,
                            "letto":  False,
                        })
                        salva_utenti(utenti)
                        break

            aggiorna_badge()
            build()
            page.snack_bar = ft.SnackBar(
                ft.Text(f"'{film.titolo}' approvato e aggiunto al catalogo!"),
                bgcolor="#22c55e"
            )
            page.snack_bar.open = True
            page.update()

        def rifiuta(i):
            film = contenuti_in_attesa.pop(i)
            salva_contenuti_in_attesa(contenuti_in_attesa)

            proposto_da = getattr(film, "proposto_da", "")
            if proposto_da:
                for ut in utenti:
                    if ut.username == proposto_da:
                        ut.notifiche.append({
                            "tipo":   "rifiutata",
                            "titolo": film.titolo,
                            "letto":  False,
                        })
                        salva_utenti(utenti)
                        break

            aggiorna_badge()
            build()
            page.snack_bar = ft.SnackBar(
                ft.Text(f"'{film.titolo}' rifiutato"),
                bgcolor="#f5c518"
            )
            page.snack_bar.open = True
            page.update()

        def build():
            lista.controls.clear()
            if not contenuti_in_attesa:
                lista.controls.append(
                    ft.Container(
                        padding=20,
                        border_radius=12,
                        bgcolor="#242424",
                        content=ft.Column(
                            horizontal_alignment="center",
                            spacing=10,
                            controls=[
                                ft.Icon(ft.Icons.PENDING_ACTIONS, size=50, color="#555555"),
                                ft.Text("Nessuna proposta in attesa", color="#666666", italic=True),
                            ]
                        )
                    )
                )
            else:
                for i, c in enumerate(contenuti_in_attesa):
                    icone_tipo3 = {"film":"🎬 Film","documentario":"🎥 Documentario","cortometraggio":"🎞 Cortometraggio"}
                    tipo = icone_tipo3.get(getattr(c,"sottotipo","film"), "🎬 Film") if isinstance(c, Film) else "📺 Serie"
                    lista.controls.append(
                        ft.Container(
                            padding=14,
                            border_radius=12,
                            bgcolor="#242424",
                            border=ft.border.all(1, "#333333"),
                            content=ft.Row(
                                alignment="spaceBetween",
                                controls=[
                                    ft.Column(
                                        spacing=3,
                                        controls=[
                                            ft.Text(f"{tipo}  {c.titolo}", weight="bold", size=15),
                                            ft.Text(f"{c.genere}  ·  {c.anno}", size=12, color="#aaaaaa"),
                                            ft.Text(
                                                f"⏱ {c.durata} min" if isinstance(c, Film) else f"📺 {getattr(c, 'stagioni', '?')} stagioni",
                                                size=11, color="#f5c518"
                                            ),
                                            ft.Text(
                                                f"proposto da: {getattr(c, 'proposto_da', 'sconosciuto')}",
                                                size=11, color="#555555"
                                            ),
                                        ]
                                    ),
                                    ft.Row(
                                        spacing=10,
                                        controls=[
                                            ft.ElevatedButton(
                                                "✅ Approva",
                                                bgcolor="#22c55e", color="white",
                                                on_click=lambda e, i=i: approva(i)
                                            ),
                                            ft.ElevatedButton(
                                                "❌ Rifiuta",
                                                bgcolor="#f5c518", color="#000000",
                                                on_click=lambda e, i=i: rifiuta(i)
                                            ),
                                        ]
                                    )
                                ]
                            )
                        )
                    )

        build()

        return ft.Container(
            bgcolor="#1a1a1a",
            padding=25,
            content=ft.Column(
                spacing=15,
                controls=[
                    ft.Row(
                        alignment="spaceBetween",
                        controls=[
                            ft.Text("⏳ Proposte in attesa", size=26, weight="bold"),
                            ft.Text(f"{len(contenuti_in_attesa)} in attesa", size=13, color="#aaaaaa"),
                        ]
                    ),
                    ft.Divider(color="#333333"),
                    lista,
                ]
            )
        )

    # ─────────────────────────────────────────
    #  LAYOUT
    # ─────────────────────────────────────────
    mostra("catalogo")
    aggiorna_badge()

    return [
        ft.Column(
            expand=True,
            spacing=0,
            controls=[
                navbar,
                ft.Container(expand=True, bgcolor="#1a1a1a", content=corpo)
            ]
        )
    ]