import flet as ft
from streaming import carica_utenti, carica_catalogo, carica_contenuti_in_attesa
from views.home import view_home, view_login, view_register
from views.cliente import view_cliente
from views.admin import view_admin


def main(page: ft.Page):
    page.title       = "DleoStreaming"
    page.theme_mode  = ft.ThemeMode.DARK
    page.bgcolor     = "#1a1a1a"
    page.padding     = 0
    page.window_width  = 1200
    page.window_height = 750

    stato = {"utente": None}
    utenti              = carica_utenti()
    catalogo            = carica_catalogo()
    contenuti_in_attesa = carica_contenuti_in_attesa()
    def go(route):
        page.controls.clear()
        page.overlay.clear()

        if route == "home":
            v = view_home(page, go)
            for c in v:
                page.add(c)

        elif route == "login":
            v = view_login(page, utenti, stato, go)
            for c in v:
                page.add(c)

        elif route == "register":
            v = view_register(page, utenti, go)
            for c in v:
                page.add(c)

        elif route == "cliente":
            v = view_cliente(page, stato, catalogo, contenuti_in_attesa, utenti, go)
            for c in v:
                page.add(c)

        elif route == "admin":
            v = view_admin(page, catalogo, utenti, contenuti_in_attesa, go)
            for c in v:
                page.add(c)

        page.update()

    go("home")


if __name__ == "__main__":
    #ft.app(target=main)
    ft.app(target=main, view=ft.AppView.WEB_BROWSER)
    #  ft.app(target=main, view=ft.AppView.WEB_BROWSER, host="0.0.0.0", port=8550)