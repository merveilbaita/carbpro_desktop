import customtkinter as ctk
from database.db_manager import init_db, backup_database
from ui.login import LoginWindow
import threading, time

ctk.set_appearance_mode("light")
ctk.set_default_color_theme("blue")


class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("GestionCarburantPro")
        self.geometry("1100x720")
        self.minsize(900, 600)
        self._center()
        self.current_user = None
        self._current_view = None

        init_db()
        self._build_skeleton()
        self._show_login()
        self._start_auto_backup()

    def _center(self):
        self.update_idletasks()
        w, h = 1100, 720
        x = (self.winfo_screenwidth() - w) // 2
        y = (self.winfo_screenheight() - h) // 2
        self.geometry(f"{w}x{h}+{x}+{y}")

    def _build_skeleton(self):
        # Conteneur principal
        self.main_container = ctk.CTkFrame(self, fg_color="#f4f7fb", corner_radius=0)
        self.main_container.pack(fill="both", expand=True)
        self.main_container.columnconfigure(1, weight=1)
        self.main_container.rowconfigure(0, weight=1)

        # Sidebar
        self.sidebar = ctk.CTkFrame(
            self.main_container, fg_color="#1a3a5c",
            width=220, corner_radius=0
        )
        self.sidebar.grid(row=0, column=0, sticky="nsew")
        self.sidebar.grid_propagate(False)

        # Logo sidebar
        logo_frame = ctk.CTkFrame(self.sidebar, fg_color="#0f2337", corner_radius=0)
        logo_frame.pack(fill="x")

        ctk.CTkLabel(
            logo_frame, text="⛽",
            font=("Segoe UI Emoji", 32), text_color="white"
        ).pack(pady=(20, 2))

        ctk.CTkLabel(
            logo_frame, text="GestionCarburant",
            font=ctk.CTkFont("Helvetica", 14, "bold"),
            text_color="white"
        ).pack()

        ctk.CTkLabel(
            logo_frame, text="Pro",
            font=ctk.CTkFont("Helvetica", 13),
            text_color="#4a9edd"
        ).pack(pady=(0, 18))

        # Nav buttons
        self.nav_buttons = {}
        nav_items = [
            ("dashboard", "🏠", "Tableau de Bord"),
            ("ravitaillement", "⛽", "Ravitaillement Stock"),
            ("historique", "📋", "Historique Stock"),
            ("sep1", "", "─────────────"),
            ("appro_engins", "🚛", "Appro. Engins"),
            ("gestion_engins", "🔧", "Gestion Engins"),
            ("sep2", "", "─────────────"),
            ("import_excel", "📥", "Import Excel"),
            ("sep3", "", "─────────────"),
            ("parametres", "⚙", "Paramètres"),
        ]
        self.nav_frame = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        self.nav_frame.pack(fill="x", pady=10)

        for key, icon, label in nav_items:
            if key.startswith("sep"):
                ctk.CTkLabel(
                    self.nav_frame, text=label,
                    font=ctk.CTkFont("Helvetica", 9),
                    text_color="#3a6080"
                ).pack(fill="x", padx=10, pady=(4, 0))
                continue
            btn = ctk.CTkButton(
                self.nav_frame,
                text=f"  {icon}  {label}",
                anchor="w",
                height=46,
                corner_radius=0,
                fg_color="transparent",
                hover_color="#2d5a7a",
                text_color="#cde0f0",
                font=ctk.CTkFont("Helvetica", 13),
                command=lambda k=key: self._nav(k)
            )
            btn.pack(fill="x", pady=1)
            self.nav_buttons[key] = btn

        # User info en bas sidebar
        self.user_info = ctk.CTkFrame(self.sidebar, fg_color="#0f2337", corner_radius=8)
        self.user_info.pack(side="bottom", fill="x", padx=10, pady=10)

        self.lbl_user = ctk.CTkLabel(
            self.user_info, text="Non connecté",
            font=ctk.CTkFont("Helvetica", 11),
            text_color="#aac8e0"
        )
        self.lbl_user.pack(padx=10, pady=6)

        self.lbl_role = ctk.CTkLabel(
            self.user_info, text="",
            font=ctk.CTkFont("Helvetica", 10),
            text_color="#4a9edd"
        )
        self.lbl_role.pack(pady=(0, 6))

        ctk.CTkButton(
            self.sidebar, text="Déconnexion",
            height=32, fg_color="#dc3545", hover_color="#b02a37",
            font=ctk.CTkFont("Helvetica", 11),
            command=self._logout
        ).pack(side="bottom", fill="x", padx=10, pady=(0, 5))

        # Zone contenu
        self.content = ctk.CTkFrame(
            self.main_container, fg_color="#f4f7fb", corner_radius=0
        )
        self.content.grid(row=0, column=1, sticky="nsew")

        # Cacher la sidebar jusqu'à la connexion
        self.sidebar.grid_remove()

    def _show_login(self):
        LoginWindow(self, on_success=self._on_login)

    def _on_login(self, user):
        self.current_user = user
        self.sidebar.grid()
        role_labels = {
            "administrateur": "👑 Administrateur",
            "operateur": "🔧 Opérateur",
            "consultation": "👁 Consultation"
        }
        self.lbl_user.configure(text=user["nom"])
        self.lbl_role.configure(text=role_labels.get(user["role"], user["role"]))
        self.show_dashboard()

    def _nav(self, key):
        # Mettre en surbrillance le bouton actif
        for k, btn in self.nav_buttons.items():
            btn.configure(
                fg_color="#2d6da3" if k == key else "transparent"
            )
        if key == "dashboard":
            self.show_dashboard()
        elif key == "ravitaillement":
            self.show_ravitaillement()
        elif key == "historique":
            self.show_historique()
        elif key == "appro_engins":
            self.show_appro_engins()
        elif key == "gestion_engins":
            self.show_gestion_engins()
        elif key == "import_excel":
            self.show_import_excel()
        elif key == "parametres":
            self.show_parametres()

    def _clear_content(self):
        for w in self.content.winfo_children():
            w.destroy()
        self._current_view = None

    def show_dashboard(self):
        self._clear_content()
        self._nav_highlight("dashboard")
        from ui.dashboard import Dashboard
        view = Dashboard(self.content, self)
        view.pack(fill="both", expand=True)
        self._current_view = view

    def show_ravitaillement(self):
        if self.current_user and self.current_user["role"] == "consultation":
            import tkinter.messagebox as mb
            mb.showwarning("Accès refusé", "Votre rôle ne permet pas d'enregistrer des opérations.")
            return
        self._clear_content()
        self._nav_highlight("ravitaillement")
        from ui.ravitaillement import Ravitaillement
        view = Ravitaillement(self.content, self)
        view.pack(fill="both", expand=True)
        self._current_view = view

    def show_historique(self):
        self._clear_content()
        self._nav_highlight("historique")
        from ui.historique import Historique
        role = self.current_user["role"] if self.current_user else "consultation"
        view = Historique(self.content, self, user_role=role)
        view.pack(fill="both", expand=True)
        self._current_view = view

    def show_import_excel(self):
        if self.current_user and self.current_user["role"] not in ("administrateur", "operateur"):
            import tkinter.messagebox as mb
            mb.showwarning("Accès refusé", "Import réservé aux administrateurs et opérateurs.")
            return
        self._clear_content()
        self._nav_highlight("import_excel")
        from ui.import_excel import ImportExcel
        view = ImportExcel(self.content, self, user=self.current_user)
        view.pack(fill="both", expand=True)
        self._current_view = view

    def show_appro_engins(self):
        if self.current_user and self.current_user["role"] == "consultation":
            import tkinter.messagebox as mb
            mb.showwarning("Accès refusé", "Votre rôle ne permet pas d'enregistrer des opérations.")
            return
        self._clear_content()
        self._nav_highlight("appro_engins")
        from ui.approvisionnement_engins import ApprovisionnementEngins
        view = ApprovisionnementEngins(self.content, self, user=self.current_user)
        view.pack(fill="both", expand=True)
        self._current_view = view

    def show_gestion_engins(self):
        self._clear_content()
        self._nav_highlight("gestion_engins")
        from ui.gestion_engins import GestionEngins
        role = self.current_user["role"] if self.current_user else "consultation"
        view = GestionEngins(self.content, self, user_role=role)
        view.pack(fill="both", expand=True)
        self._current_view = view

    def show_parametres(self):
        if self.current_user and self.current_user["role"] not in ("administrateur", "operateur"):
            import tkinter.messagebox as mb
            mb.showwarning("Accès refusé", "Accès aux paramètres réservé aux administrateurs et opérateurs.")
            return
        self._clear_content()
        self._nav_highlight("parametres")
        from ui.parametres import Parametres
        role = self.current_user["role"] if self.current_user else "consultation"
        view = Parametres(self.content, self, user_role=role)
        view.pack(fill="both", expand=True)
        self._current_view = view

    def _nav_highlight(self, key):
        for k, btn in self.nav_buttons.items():
            btn.configure(fg_color="#2d6da3" if k == key else "transparent")

    def _logout(self):
        self.current_user = None
        self.sidebar.grid_remove()
        self._clear_content()
        self._show_login()

    def _start_auto_backup(self):
        def auto_backup_loop():
            while True:
                time.sleep(3600)  # Toutes les heures
                try:
                    backup_database()
                except Exception:
                    pass
        t = threading.Thread(target=auto_backup_loop, daemon=True)
        t.start()


def main():
    app = App()
    app.mainloop()


if __name__ == "__main__":
    main()
