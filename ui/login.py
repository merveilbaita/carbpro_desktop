import customtkinter as ctk
from database.db_manager import authenticate_user


class LoginWindow(ctk.CTkToplevel):
    def __init__(self, master, on_success):
        super().__init__(master)
        self.on_success = on_success
        self.title("GestionCarburantPro — Connexion")
        self.geometry("420x500")
        self.resizable(False, False)
        self.grab_set()
        self._center()
        self._build()

    def _center(self):
        self.update_idletasks()
        w, h = 420, 500
        x = (self.winfo_screenwidth() - w) // 2
        y = (self.winfo_screenheight() - h) // 2
        self.geometry(f"{w}x{h}+{x}+{y}")

    def _build(self):
        # Background frame
        main = ctk.CTkFrame(self, fg_color="#0f1e2d", corner_radius=0)
        main.pack(fill="both", expand=True)

        # Logo/Title zone
        top_frame = ctk.CTkFrame(main, fg_color="#1a3a5c", corner_radius=0)
        top_frame.pack(fill="x")

        ctk.CTkLabel(
            top_frame,
            text="⛽",
            font=("Segoe UI Emoji", 48),
            text_color="white"
        ).pack(pady=(30, 5))

        ctk.CTkLabel(
            top_frame,
            text="GestionCarburantPro",
            font=ctk.CTkFont("Helvetica", 20, "bold"),
            text_color="white"
        ).pack()

        ctk.CTkLabel(
            top_frame,
            text="Système de gestion du carburant",
            font=ctk.CTkFont("Helvetica", 11),
            text_color="#aac8e0"
        ).pack(pady=(0, 20))

        # Form
        form = ctk.CTkFrame(main, fg_color="transparent")
        form.pack(fill="x", padx=40, pady=30)

        ctk.CTkLabel(form, text="Login", font=ctk.CTkFont("Helvetica", 12),
                     text_color="#aac8e0", anchor="w").pack(fill="x")
        self.entry_login = ctk.CTkEntry(
            form, placeholder_text="Votre identifiant",
            height=42, font=ctk.CTkFont("Helvetica", 13),
            fg_color="#162d42", border_color="#2d6da3", text_color="white"
        )
        self.entry_login.pack(fill="x", pady=(4, 14))

        ctk.CTkLabel(form, text="Mot de passe", font=ctk.CTkFont("Helvetica", 12),
                     text_color="#aac8e0", anchor="w").pack(fill="x")
        self.entry_pwd = ctk.CTkEntry(
            form, placeholder_text="Votre mot de passe", show="•",
            height=42, font=ctk.CTkFont("Helvetica", 13),
            fg_color="#162d42", border_color="#2d6da3", text_color="white"
        )
        self.entry_pwd.pack(fill="x", pady=(4, 20))

        self.lbl_erreur = ctk.CTkLabel(
            form, text="", text_color="#ff6b6b",
            font=ctk.CTkFont("Helvetica", 11)
        )
        self.lbl_erreur.pack()

        self.btn_connect = ctk.CTkButton(
            form, text="Se connecter",
            height=44, font=ctk.CTkFont("Helvetica", 13, "bold"),
            fg_color="#2d7dd2", hover_color="#1a5fa8",
            command=self._login
        )
        self.btn_connect.pack(fill="x", pady=(4, 0))

        # Hint
        ctk.CTkLabel(
            main,
            text="Compte par défaut : admin / admin123",
            font=ctk.CTkFont("Helvetica", 10),
            text_color="#4a6a80"
        ).pack(pady=8)

        # Bind Enter
        self.entry_pwd.bind("<Return>", lambda e: self._login())
        self.entry_login.bind("<Return>", lambda e: self.entry_pwd.focus())
        self.entry_login.focus()

    def _login(self):
        login = self.entry_login.get().strip()
        pwd = self.entry_pwd.get()
        if not login or not pwd:
            self.lbl_erreur.configure(text="Veuillez remplir tous les champs.")
            return
        user = authenticate_user(login, pwd)
        if user:
            self.destroy()
            self.on_success(user)
        else:
            self.lbl_erreur.configure(text="Identifiants incorrects. Réessayez.")
            self.entry_pwd.delete(0, "end")
