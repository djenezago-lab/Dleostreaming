import flet as ft
from streaming import Utente, salva_utenti, hash_password, ADMIN_USERNAME, verifica_admin
import bcrypt


def view_home(page, go):
    return [
        ft.Container(
            expand=True,
            alignment=ft.Alignment(0, 0),
            bgcolor="#1a1a1a",
            content=ft.Column(
                alignment="center",
                horizontal_alignment="center",
                spacing=25,
                controls=[
                    ft.Icon(ft.Icons.PLAY_CIRCLE_FILLED, size=90, color="#f5c518"),

                    ft.Text(
                        "DleoStreaming",
                        size=42,
                        weight="bold",
                        color="#ffffff"
                    ),

                    ft.Text(
                        "La tua piattaforma streaming",
                        size=15,
                        color="#aaaaaa"
                    ),

                    ft.ElevatedButton(
                        "Login",
                        icon=ft.Icons.LOGIN,
                        width=220,
                        height=45,
                        bgcolor="#f5c518",
                        color="#ffffff",
                        on_click=lambda e: go("login")
                    ),

                    ft.ElevatedButton(
                        "Registrati",
                        icon=ft.Icons.PERSON_ADD,
                        width=220,
                        height=45,
                        bgcolor="#2d2d2d",
                        color="#f5c518",
                        on_click=lambda e: go("register")
                    ),
                ]
            )
        )
    ]


def view_login(page, utenti, stato, go):
    import time

    username = ft.TextField(
        label="Username",
        prefix_icon=ft.Icons.PERSON,
        width=320,
        bgcolor="#2d2d2d",
        border_color="#444444",
        focused_border_color="#f5c518", color="#ffffff")

    password = ft.TextField(
        label="Password",
        prefix_icon=ft.Icons.LOCK,
        password=True,
        can_reveal_password=True,
        width=320,
        bgcolor="#2d2d2d",
        border_color="#444444",
        focused_border_color="#f5c518", color="#ffffff")

    errore = ft.Text("", color="#ef4444", size=13)

    def fai_login(e):
        errore.value = ""
        page.update()

        u_val = username.value.strip()
        p_val = password.value.strip()

        if not u_val or not p_val:
            errore.value = "compila tutti i campi"
            page.update()
            return

        # ── controlla admin ──
        if u_val == ADMIN_USERNAME:
            if verifica_admin(p_val):
                stato["utente"] = "admin"
                go("admin")
            else:
                errore.value = "credenziali errate"
                page.update()
            return

        # ── controlla clienti ──
        for u in utenti:
            if u.username == u_val:

                # account bloccato?
                if time.time() < u.bloccato_fino:
                    secondi = int(u.bloccato_fino - time.time())
                    errore.value = f"account bloccato per altri {secondi} secondi"
                    page.update()
                    return

                # verifica password
                if bcrypt.checkpw(p_val.encode(), u._Utente__password.encode()):
                    u.tentativi_falliti = 0
                    u.bloccato_fino     = 0
                    u.livello_blocco    = 0
                    stato["utente"]     = u
                    from streaming import salva_utenti
                    salva_utenti(utenti)
                    go("cliente")
                    return
                else:
                    u.tentativi_falliti += 1
                    if u.tentativi_falliti >= 5:
                        u.livello_blocco += 1
                        tempo = 60 * (2 ** (u.livello_blocco - 1))
                        u.bloccato_fino      = time.time() + tempo
                        u.tentativi_falliti  = 0
                        errore.value = f"troppi tentativi, account bloccato per {tempo} secondi"
                    else:
                        rimasti = 5 - u.tentativi_falliti
                        errore.value = f"password errata — tentativi rimasti: {rimasti}"
                    from streaming import salva_utenti
                    salva_utenti(utenti)
                    page.update()
                    return

        errore.value = "utente non trovato"
        page.update()

    return [
        ft.Container(
            expand=True,
            alignment=ft.Alignment(0, 0),
            bgcolor="#1a1a1a",
            content=ft.Container(
                width=370,
                padding=30,
                border_radius=20,
                bgcolor="#242424",
                border=ft.border.all(1, "#333333"),
                content=ft.Column(
                    horizontal_alignment="center",
                    spacing=18,
                    controls=[
                        ft.Icon(ft.Icons.LOCK, size=50, color="#f5c518"),

                        ft.Text("Accedi", size=26, weight="bold"),

                        username,
                        password,
                        errore,

                        ft.ElevatedButton(
                            "Accedi",
                            icon=ft.Icons.ARROW_FORWARD,
                            width=320,
                            height=45,
                            bgcolor="#f5c518",
                            color="#ffffff",
                            on_click=fai_login
                        ),

                        ft.Divider(color="#333333"),

                        ft.Row(
                            alignment="center",
                            controls=[
                                ft.Text("Non hai un account?", color="#aaaaaa", size=13),
                                ft.TextButton(
                                    "Registrati",
                                    style=ft.ButtonStyle(color="#f5c518"),
                                    on_click=lambda e: go("register")
                                )
                            ]
                        ),

                        ft.TextButton(
                            "← Torna alla home",
                            style=ft.ButtonStyle(color="#888888"),
                            on_click=lambda e: go("home")
                        )
                    ]
                )
            )
        )
    ]


def view_register(page, utenti, go):

    username = ft.TextField(
        label="Username",
        prefix_icon=ft.Icons.PERSON,
        width=320,
        bgcolor="#2d2d2d",
        border_color="#444444",
        focused_border_color="#f5c518", color="#ffffff")

    email = ft.TextField(
        label="Email",
        prefix_icon=ft.Icons.EMAIL,
        width=320,
        bgcolor="#2d2d2d",
        border_color="#444444",
        focused_border_color="#f5c518", color="#ffffff")

    password = ft.TextField(
        label="Password",
        prefix_icon=ft.Icons.LOCK,
        password=True,
        can_reveal_password=True,
        width=320,
        bgcolor="#2d2d2d",
        border_color="#444444",
        focused_border_color="#f5c518", color="#ffffff")

    conferma = ft.TextField(
        label="Conferma password",
        prefix_icon=ft.Icons.LOCK_OUTLINE,
        password=True,
        can_reveal_password=True,
        width=320,
        bgcolor="#2d2d2d",
        border_color="#444444",
        focused_border_color="#f5c518", color="#ffffff")

    errore = ft.Text("", color="#ef4444", size=13)

    def registra(e):
        errore.value = ""
        page.update()

        u_val  = username.value.strip()
        em_val = email.value.strip()
        p_val  = password.value.strip()
        c_val  = conferma.value.strip()

        # validazioni
        if not u_val or not em_val or not p_val or not c_val:
            errore.value = "compila tutti i campi"
            page.update()
            return

        if u_val == ADMIN_USERNAME:
            errore.value = "username non disponibile"
            page.update()
            return

        for u in utenti:
            if u.username == u_val:
                errore.value = "username già esistente"
                page.update()
                return

        if "@" not in em_val or "." not in em_val:
            errore.value = "email non valida"
            page.update()
            return

        if len(p_val) < 6:
            errore.value = "password troppo corta (minimo 6 caratteri)"
            page.update()
            return

        if p_val != c_val:
            errore.value = "le password non coincidono"
            page.update()
            return

        hashed = hash_password(p_val)
        nuovo  = Utente(u_val, em_val, hashed)
        utenti.append(nuovo)
        salva_utenti(utenti)

        page.snack_bar = ft.SnackBar(
            ft.Text(f"benvenuto {u_val}! ora puoi fare il login"),
            bgcolor="#22c55e"
        )
        page.snack_bar.open = True
        go("login")

    return [
        ft.Container(
            expand=True,
            alignment=ft.Alignment(0, 0),
            bgcolor="#1a1a1a",
            content=ft.Container(
                width=370,
                padding=30,
                border_radius=20,
                bgcolor="#242424",
                border=ft.border.all(1, "#333333"),
                content=ft.Column(
                    horizontal_alignment="center",
                    spacing=18,
                    controls=[
                        ft.Icon(ft.Icons.PERSON_ADD, size=50, color="#f5c518"),

                        ft.Text("Registrazione", size=26, weight="bold"),

                        username,
                        email,
                        password,
                        conferma,
                        errore,

                        ft.ElevatedButton(
                            "Registrati",
                            icon=ft.Icons.CHECK,
                            width=320,
                            height=45,
                            bgcolor="#f5c518",
                            color="#ffffff",
                            on_click=registra
                        ),

                        ft.Divider(color="#333333"),

                        ft.Row(
                            alignment="center",
                            controls=[
                                ft.Text("Hai già un account?", color="#aaaaaa", size=13),
                                ft.TextButton(
                                    "Accedi",
                                    style=ft.ButtonStyle(color="#f5c518"),
                                    on_click=lambda e: go("login")
                                )
                            ]
                        ),

                        ft.TextButton(
                            "← Torna alla home",
                            style=ft.ButtonStyle(color="#888888"),
                            on_click=lambda e: go("home")
                        )
                    ]
                )
            )
        )
    ]