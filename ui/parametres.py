import customtkinter as ctk
import tkinter.messagebox as mb
from database.db_manager import (
    get_parametre, set_parametre, get_all_users, create_user,
    toggle_user_actif, delete_user, backup_database
)


class Parametres(ctk.CTkFrame):
    def __init__(self, master, app, user_role="consultation"):
        super().__init__(master, fg_color="transparent")
        self.app = app
        self.user_role = user_role
        self._build()

    def _build(self):
        # Scrollable pour tout le contenu
        self.scroll = ctk.CTkScrollableFrame(self, fg_color="transparent")
        self.scroll.pack(fill="both", expand=True)

        ctk.CTkLabel(
            self.scroll, text="Paramètres",
            font=ctk.CTkFont("Helvetica", 24, "bold"),
            text_color="#1a3a5c"
        ).pack(anchor="w", padx=20, pady=(20, 15))

        self._build_params()
        self._build_backup()
        if self.user_role == "administrateur":
            self._build_users_section()

    def _build_params(self):
        gen_card = ctk.CTkFrame(self.scroll, fg_color="white", corner_radius=12)
        gen_card.pack(fill="x", padx=20, pady=(0, 12))

        ctk.CTkLabel(gen_card, text="Paramètres généraux",
                     font=ctk.CTkFont("Helvetica", 14, "bold"),
                     text_color="#1a3a5c").pack(anchor="w", padx=20, pady=(15, 5))

        fields = ctk.CTkFrame(gen_card, fg_color="transparent")
        fields.pack(fill="x", padx=20, pady=5)
        fields.columnconfigure((0, 1), weight=1)

        ctk.CTkLabel(fields, text="Nom de l'entreprise",
                     text_color="#555", anchor="w").grid(row=0, column=0, sticky="w")
        self.e_nom = ctk.CTkEntry(fields, height=36)
        self.e_nom.insert(0, get_parametre("nom_entreprise") or "")
        self.e_nom.grid(row=1, column=0, sticky="ew", padx=(0, 8), pady=(2, 8))

        ctk.CTkLabel(fields, text="Unité de mesure",
                     text_color="#555", anchor="w").grid(row=0, column=1, sticky="w")
        self.e_unite = ctk.CTkEntry(fields, height=36)
        self.e_unite.insert(0, get_parametre("unite") or "litres")
        self.e_unite.grid(row=1, column=1, sticky="ew", pady=(2, 8))

        ctk.CTkLabel(fields, text="Seuil d'alerte stock (L)",
                     text_color="#555", anchor="w").grid(row=2, column=0, sticky="w")
        self.e_seuil = ctk.CTkEntry(fields, height=36)
        self.e_seuil.insert(0, get_parametre("seuil_alerte") or "500")
        self.e_seuil.grid(row=3, column=0, sticky="ew", padx=(0, 8), pady=(2, 12))

        ctk.CTkButton(
            gen_card, text="💾 Sauvegarder",
            height=38, fg_color="#2d7dd2", hover_color="#1a5fa8",
            command=self._save_params
        ).pack(anchor="w", padx=20, pady=(0, 15))

    def _build_backup(self):
        bk = ctk.CTkFrame(self.scroll, fg_color="white", corner_radius=12)
        bk.pack(fill="x", padx=20, pady=(0, 12))

        ctk.CTkLabel(bk, text="Sauvegarde de la base de données",
                     font=ctk.CTkFont("Helvetica", 14, "bold"),
                     text_color="#1a3a5c").pack(anchor="w", padx=20, pady=(15, 5))
        ctk.CTkLabel(
            bk, text="Crée une copie dans /backups. Les 10 dernières sont conservées.",
            text_color="#666", anchor="w"
        ).pack(anchor="w", padx=20)

        self.lbl_backup = ctk.CTkLabel(bk, text="", text_color="#28a745")
        self.lbl_backup.pack(anchor="w", padx=20, pady=4)

        ctk.CTkButton(
            bk, text="💾 Créer une sauvegarde maintenant",
            height=38, fg_color="#6c757d", hover_color="#545b62",
            command=self._do_backup
        ).pack(anchor="w", padx=20, pady=(0, 15))

    # ──────────────────────────────────────────────────────────────
    #  SECTION UTILISATEURS
    # ──────────────────────────────────────────────────────────────

    def _build_users_section(self):
        self.users_card = ctk.CTkFrame(self.scroll, fg_color="white", corner_radius=12)
        self.users_card.pack(fill="x", padx=20, pady=(0, 24))

        ctk.CTkLabel(self.users_card, text="Gestion des utilisateurs",
                     font=ctk.CTkFont("Helvetica", 14, "bold"),
                     text_color="#1a3a5c").pack(anchor="w", padx=20, pady=(15, 8))

        # ── Formulaire ajout ──────────────────────────────────────
        add_frame = ctk.CTkFrame(self.users_card, fg_color="#f0f6ff", corner_radius=8)
        add_frame.pack(fill="x", padx=20, pady=(0, 12))

        ctk.CTkLabel(add_frame, text="Ajouter un utilisateur",
                     font=ctk.CTkFont("Helvetica", 12, "bold"),
                     text_color="#1a3a5c").pack(anchor="w", padx=14, pady=(10, 4))

        inner = ctk.CTkFrame(add_frame, fg_color="transparent")
        inner.pack(fill="x", padx=14, pady=(0, 6))
        inner.columnconfigure((0, 1, 2, 3), weight=1)

        ctk.CTkLabel(inner, text="Nom complet *", anchor="w",
                     font=ctk.CTkFont("Helvetica", 11)).grid(row=0, column=0, sticky="w")
        self.e_u_nom = ctk.CTkEntry(inner, height=36,
                                     fg_color="#f8f9fa", border_color="#ced4da")
        self.e_u_nom.grid(row=1, column=0, sticky="ew", padx=(0, 6), pady=(2, 0))

        ctk.CTkLabel(inner, text="Login *", anchor="w",
                     font=ctk.CTkFont("Helvetica", 11)).grid(row=0, column=1, sticky="w")
        self.e_u_login = ctk.CTkEntry(inner, height=36,
                                       fg_color="#f8f9fa", border_color="#ced4da")
        self.e_u_login.grid(row=1, column=1, sticky="ew", padx=(0, 6), pady=(2, 0))

        ctk.CTkLabel(inner, text="Mot de passe *", anchor="w",
                     font=ctk.CTkFont("Helvetica", 11)).grid(row=0, column=2, sticky="w")
        self.e_u_pwd = ctk.CTkEntry(inner, height=36, show="•",
                                     fg_color="#f8f9fa", border_color="#ced4da")
        self.e_u_pwd.grid(row=1, column=2, sticky="ew", padx=(0, 6), pady=(2, 0))

        ctk.CTkLabel(inner, text="Rôle", anchor="w",
                     font=ctk.CTkFont("Helvetica", 11)).grid(row=0, column=3, sticky="w")
        self.role_var = ctk.StringVar(value="operateur")
        ctk.CTkComboBox(
            inner, values=["administrateur", "operateur", "consultation"],
            variable=self.role_var, height=36
        ).grid(row=1, column=3, sticky="ew", pady=(2, 0))

        btn_row = ctk.CTkFrame(add_frame, fg_color="transparent")
        btn_row.pack(fill="x", padx=14, pady=(8, 10))

        ctk.CTkButton(
            btn_row, text="➕ Ajouter",
            height=36, width=140,
            fg_color="#28a745", hover_color="#1e7e34",
            font=ctk.CTkFont("Helvetica", 12, "bold"),
            command=self._add_user
        ).pack(side="left")

        self.lbl_user_msg = ctk.CTkLabel(btn_row, text="",
                                          font=ctk.CTkFont("Helvetica", 11))
        self.lbl_user_msg.pack(side="left", padx=12)

        # ── Liste utilisateurs ────────────────────────────────────
        self.users_list_frame = ctk.CTkFrame(self.users_card, fg_color="transparent")
        self.users_list_frame.pack(fill="x", padx=20, pady=(0, 16))
        self._refresh_users_list()

    def _refresh_users_list(self):
        for w in self.users_list_frame.winfo_children():
            w.destroy()

        users = get_all_users()
        if not users:
            ctk.CTkLabel(
                self.users_list_frame, text="Aucun utilisateur.",
                text_color="#aaa"
            ).pack(pady=8)
            return

        # En-tête
        hdr = ctk.CTkFrame(self.users_list_frame, fg_color="#1a3a5c", corner_radius=6)
        hdr.pack(fill="x", pady=(0, 2))
        hdr.columnconfigure((0, 1, 2, 3, 4), weight=1)
        for i, h in enumerate(["Nom", "Login", "Rôle", "Statut", "Actions"]):
            ctk.CTkLabel(hdr, text=h,
                         font=ctk.CTkFont("Helvetica", 11, "bold"),
                         text_color="white").grid(row=0, column=i, padx=8, pady=6)

        for i, u in enumerate(users):
            bg = "#f8f9fa" if i % 2 == 0 else "white"
            row = ctk.CTkFrame(self.users_list_frame, fg_color=bg, corner_radius=4)
            row.pack(fill="x", pady=1)
            row.columnconfigure((0, 1, 2, 3, 4), weight=1)

            actif = u["actif"]
            statut_txt = "✅ Actif" if actif else "🔴 Inactif"
            statut_col = "#28a745" if actif else "#dc3545"

            for j, (val, col) in enumerate([
                (u["nom"],   "#1a3a5c"),
                (f"@{u['login']}", "#555"),
                (u["role"],  "#2d7dd2"),
                (statut_txt, statut_col),
            ]):
                ctk.CTkLabel(row, text=val,
                             font=ctk.CTkFont("Helvetica", 11),
                             text_color=col).grid(row=0, column=j, padx=8, pady=6)

            # Boutons actions
            acts = ctk.CTkFrame(row, fg_color="transparent")
            acts.grid(row=0, column=4, padx=4, pady=4)

            # Modifier
            ctk.CTkButton(
                acts, text="✏",
                width=30, height=28,
                fg_color="#ffc107", hover_color="#e0a800",
                text_color="black",
                command=lambda uid=u["id"]: self._edit_user(uid)
            ).pack(side="left", padx=2)

            # Activer / Désactiver
            tog_txt = "🔴" if actif else "✅"
            tog_col = "#6c757d" if actif else "#28a745"
            ctk.CTkButton(
                acts, text=tog_txt,
                width=30, height=28,
                fg_color=tog_col, hover_color="#545b62",
                command=lambda uid=u["id"], a=actif: self._toggle_user(uid, a)
            ).pack(side="left", padx=2)

            # Supprimer (pas soi-même, pas le dernier admin)
            ctk.CTkButton(
                acts, text="🗑",
                width=30, height=28,
                fg_color="#dc3545", hover_color="#b02a37",
                command=lambda uid=u["id"], uname=u["login"]: self._delete_user(uid, uname)
            ).pack(side="left", padx=2)

    def _add_user(self):
        nom   = self.e_u_nom.get().strip()
        login = self.e_u_login.get().strip()
        pwd   = self.e_u_pwd.get().strip()
        role  = self.role_var.get()

        if not nom or not login or not pwd:
            self._msg("⚠️  Tous les champs sont requis.", error=True)
            return
        if len(pwd) < 4:
            self._msg("⚠️  Mot de passe trop court (4 caractères min).", error=True)
            return

        if create_user(nom, login, pwd, role):
            self._msg(f"✅ Utilisateur '{login}' créé avec succès.")
            self.e_u_nom.delete(0, "end")
            self.e_u_login.delete(0, "end")
            self.e_u_pwd.delete(0, "end")
            self._refresh_users_list()
        else:
            self._msg(f"❌ Login '{login}' déjà existant.", error=True)

    def _toggle_user(self, user_id, actif_actuel):
        action = "désactiver" if actif_actuel else "activer"
        if mb.askyesno("Confirmer", f"Voulez-vous {action} cet utilisateur ?"):
            toggle_user_actif(user_id)
            self._refresh_users_list()

    def _delete_user(self, user_id, login):
        if mb.askyesno(
            "Confirmer suppression",
            f"Supprimer définitivement l'utilisateur '@{login}' ?\n\nCette action est irréversible."
        ):
            delete_user(user_id)
            self._refresh_users_list()
            self._msg(f"✅ Utilisateur '@{login}' supprimé.")

    def _edit_user(self, user_id):
        from database.db_manager import get_connection
        conn = get_connection()
        u = conn.execute(
            "SELECT * FROM utilisateurs WHERE id=?", (user_id,)
        ).fetchone()
        conn.close()
        if u:
            EditUserDialog(self, dict(u), on_save=self._refresh_users_list)

    def _msg(self, txt, error=False):
        self.lbl_user_msg.configure(
            text=txt,
            text_color="#dc3545" if error else "#28a745"
        )
        self.after(5000, lambda: self.lbl_user_msg.configure(text=""))

    def _save_params(self):
        try:
            seuil = float(self.e_seuil.get())
        except ValueError:
            mb.showerror("Erreur", "Seuil invalide.")
            return
        set_parametre("nom_entreprise", self.e_nom.get().strip() or "Mon Entreprise")
        set_parametre("unite", self.e_unite.get().strip() or "litres")
        set_parametre("seuil_alerte", str(seuil))
        mb.showinfo("Succès", "Paramètres sauvegardés.")

    def _do_backup(self):
        try:
            path = backup_database()
            self.lbl_backup.configure(text=f"✓ Sauvegarde : {path}")
        except Exception as e:
            self.lbl_backup.configure(text=f"Erreur : {e}", text_color="#dc3545")


class EditUserDialog(ctk.CTkToplevel):
    def __init__(self, parent, user, on_save):
        super().__init__(parent)
        self.user = user
        self.on_save = on_save
        self.title("Modifier l'utilisateur")
        self.geometry("400x370")
        self.resizable(False, False)
        self.grab_set()
        self._build()

    def _build(self):
        ctk.CTkLabel(self, text="Modifier l'utilisateur",
                     font=ctk.CTkFont("Helvetica", 16, "bold"),
                     text_color="#1a3a5c").pack(pady=(20, 10))

        frame = ctk.CTkFrame(self, fg_color="transparent")
        frame.pack(fill="x", padx=20)

        ctk.CTkLabel(frame, text="Nom complet", anchor="w").pack(fill="x")
        self.e_nom = ctk.CTkEntry(frame, height=36)
        self.e_nom.insert(0, self.user["nom"])
        self.e_nom.pack(fill="x", pady=(2, 8))

        ctk.CTkLabel(frame, text="Rôle", anchor="w").pack(fill="x")
        self.role_var = ctk.StringVar(value=self.user["role"])
        ctk.CTkComboBox(
            frame, values=["administrateur", "operateur", "consultation"],
            variable=self.role_var, height=36
        ).pack(fill="x", pady=(2, 8))

        ctk.CTkLabel(frame, text="Nouveau mot de passe (laisser vide = inchangé)",
                     anchor="w").pack(fill="x")
        self.e_pwd = ctk.CTkEntry(frame, height=36, show="•")
        self.e_pwd.pack(fill="x", pady=(2, 12))

        self.lbl_err = ctk.CTkLabel(self, text="", text_color="#dc3545",
                                     font=ctk.CTkFont("Helvetica", 11))
        self.lbl_err.pack(pady=(4, 0))

        btn_row = ctk.CTkFrame(self, fg_color="transparent")
        btn_row.pack(fill="x", padx=20, pady=12)
        btn_row.columnconfigure((0, 1), weight=1)

        ctk.CTkButton(
            btn_row, text="✓ Enregistrer",
            height=42, fg_color="#2d7dd2", hover_color="#1a5fa8",
            font=ctk.CTkFont("Helvetica", 13, "bold"),
            command=self._save
        ).grid(row=0, column=0, sticky="ew", padx=(0, 6))

        ctk.CTkButton(
            btn_row, text="✕ Annuler",
            height=42, fg_color="#6c757d", hover_color="#545b62",
            font=ctk.CTkFont("Helvetica", 13),
            command=self.destroy
        ).grid(row=0, column=1, sticky="ew")

    def _save(self):
        import hashlib
        from database.db_manager import get_connection
        nom  = self.e_nom.get().strip()
        role = self.role_var.get()
        pwd  = self.e_pwd.get().strip()

        if not nom:
            self.lbl_err.configure(text="Le nom est requis.")
            return

        conn = get_connection()
        if pwd:
            if len(pwd) < 4:
                self.lbl_err.configure(text="Mot de passe trop court.")
                conn.close()
                return
            h = hashlib.sha256(pwd.encode()).hexdigest()
            conn.execute(
                "UPDATE utilisateurs SET nom=?, role=?, mot_de_passe=? WHERE id=?",
                (nom, role, h, self.user["id"])
            )
        else:
            conn.execute(
                "UPDATE utilisateurs SET nom=?, role=? WHERE id=?",
                (nom, role, self.user["id"])
            )
        conn.commit()
        conn.close()
        self.destroy()
        self.on_save()
