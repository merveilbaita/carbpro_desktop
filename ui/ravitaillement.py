import customtkinter as ctk
from datetime import datetime
from services.stock_service import ajouter_entree, ajouter_sortie, get_stock
from database.db_manager import get_parametre
import tkinter.messagebox as mb


class Ravitaillement(ctk.CTkFrame):
    def __init__(self, master, app):
        super().__init__(master, fg_color="transparent")
        self.app = app
        self._build()
        self.refresh_stock()

    def _build(self):
        # En-tête
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=20, pady=(20, 0))

        ctk.CTkLabel(
            header, text="Ravitaillement",
            font=ctk.CTkFont("Helvetica", 24, "bold"),
            text_color="#1a3a5c"
        ).pack(side="left")

        ctk.CTkButton(
            header, text="← Tableau de Bord",
            font=ctk.CTkFont("Helvetica", 12),
            fg_color="#6c757d", hover_color="#545b62",
            width=150, height=34,
            command=lambda: self.app.show_dashboard()
        ).pack(side="right")

        # Carte stock actuel
        stock_card = ctk.CTkFrame(self, fg_color="#1a3a5c", corner_radius=12)
        stock_card.pack(fill="x", padx=20, pady=15)

        inner = ctk.CTkFrame(stock_card, fg_color="transparent")
        inner.pack(padx=20, pady=15, fill="x")

        ctk.CTkLabel(
            inner, text="Stock actuel disponible",
            font=ctk.CTkFont("Helvetica", 12),
            text_color="#aac8e0"
        ).pack(side="left")

        self.lbl_stock = ctk.CTkLabel(
            inner, text="...",
            font=ctk.CTkFont("Helvetica", 22, "bold"),
            text_color="white"
        )
        self.lbl_stock.pack(side="right")

        # Formulaire
        form_card = ctk.CTkFrame(self, fg_color="white", corner_radius=12)
        form_card.pack(fill="x", padx=20, pady=5)

        ctk.CTkLabel(
            form_card, text="Nouvelle Opération",
            font=ctk.CTkFont("Helvetica", 15, "bold"),
            text_color="#1a3a5c"
        ).pack(anchor="w", padx=20, pady=(15, 10))

        # Type
        type_frame = ctk.CTkFrame(form_card, fg_color="transparent")
        type_frame.pack(fill="x", padx=20, pady=(0, 10))

        ctk.CTkLabel(
            type_frame, text="Type d'opération",
            font=ctk.CTkFont("Helvetica", 12, "bold"),
            text_color="#333"
        ).pack(anchor="w")

        self.type_var = ctk.StringVar(value="entree")
        btns = ctk.CTkFrame(type_frame, fg_color="transparent")
        btns.pack(fill="x", pady=6)

        self.btn_entree = ctk.CTkButton(
            btns, text="⬆ Entrée",
            font=ctk.CTkFont("Helvetica", 13, "bold"),
            height=42, fg_color="#28a745", hover_color="#1e7e34",
            command=lambda: self._set_type("entree")
        )
        self.btn_entree.pack(side="left", padx=(0, 8), fill="x", expand=True)

        self.btn_sortie = ctk.CTkButton(
            btns, text="⬇ Sortie",
            font=ctk.CTkFont("Helvetica", 13, "bold"),
            height=42, fg_color="#e9ecef", hover_color="#dee2e6", text_color="#666",
            command=lambda: self._set_type("sortie")
        )
        self.btn_sortie.pack(side="left", fill="x", expand=True)

        # Grid de champs
        fields = ctk.CTkFrame(form_card, fg_color="transparent")
        fields.pack(fill="x", padx=20)
        fields.columnconfigure((0, 1), weight=1, uniform="col")

        # Quantité
        ctk.CTkLabel(
            fields, text="Quantité (L) *",
            font=ctk.CTkFont("Helvetica", 12, "bold"),
            text_color="#333", anchor="w"
        ).grid(row=0, column=0, sticky="w", pady=(8, 2))

        self.entry_qte = ctk.CTkEntry(
            fields, placeholder_text="Ex : 500",
            height=40, font=ctk.CTkFont("Helvetica", 13),
            fg_color="#f8f9fa", border_color="#ced4da"
        )
        self.entry_qte.grid(row=1, column=0, sticky="ew", padx=(0, 8))

        # Date
        ctk.CTkLabel(
            fields, text="Date *",
            font=ctk.CTkFont("Helvetica", 12, "bold"),
            text_color="#333", anchor="w"
        ).grid(row=0, column=1, sticky="w", pady=(8, 2))

        self.entry_date = ctk.CTkEntry(
            fields, placeholder_text="YYYY-MM-DD",
            height=40, font=ctk.CTkFont("Helvetica", 13),
            fg_color="#f8f9fa", border_color="#ced4da"
        )
        self.entry_date.grid(row=1, column=1, sticky="ew")
        self.entry_date.insert(0, datetime.now().strftime("%Y-%m-%d"))

        # Description
        ctk.CTkLabel(
            form_card, text="Description / Motif",
            font=ctk.CTkFont("Helvetica", 12, "bold"),
            text_color="#333", anchor="w"
        ).pack(anchor="w", padx=20, pady=(10, 2))

        self.entry_desc = ctk.CTkEntry(
            form_card, placeholder_text="Ex : Livraison fournisseur XYZ, véhicule N°...",
            height=40, font=ctk.CTkFont("Helvetica", 13),
            fg_color="#f8f9fa", border_color="#ced4da"
        )
        self.entry_desc.pack(fill="x", padx=20, pady=(0, 5))

        # Message d'erreur/succès
        self.lbl_msg = ctk.CTkLabel(
            form_card, text="",
            font=ctk.CTkFont("Helvetica", 12)
        )
        self.lbl_msg.pack(padx=20, pady=5)

        # Bouton valider
        ctk.CTkButton(
            form_card,
            text="✓  Enregistrer l'opération",
            font=ctk.CTkFont("Helvetica", 14, "bold"),
            height=48, fg_color="#2d7dd2", hover_color="#1a5fa8",
            command=self._submit
        ).pack(fill="x", padx=20, pady=(5, 20))

        # Historique rapide
        quick_hist = ctk.CTkFrame(self, fg_color="white", corner_radius=12)
        quick_hist.pack(fill="both", expand=True, padx=20, pady=10)

        ctk.CTkLabel(
            quick_hist, text="5 dernières opérations",
            font=ctk.CTkFont("Helvetica", 14, "bold"),
            text_color="#1a3a5c"
        ).pack(anchor="w", padx=20, pady=(12, 5))

        self.recent_frame = ctk.CTkScrollableFrame(
            quick_hist, fg_color="transparent", height=120
        )
        self.recent_frame.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        self._refresh_recent()

    def _set_type(self, t):
        self.type_var.set(t)
        if t == "entree":
            self.btn_entree.configure(fg_color="#28a745", text_color="white")
            self.btn_sortie.configure(fg_color="#e9ecef", text_color="#666")
        else:
            self.btn_sortie.configure(fg_color="#dc3545", text_color="white")
            self.btn_entree.configure(fg_color="#e9ecef", text_color="#666")

    def _submit(self):
        # Validation
        qte_str = self.entry_qte.get().strip().replace(",", ".")
        date_str = self.entry_date.get().strip()
        desc = self.entry_desc.get().strip()

        if not qte_str:
            self._show_msg("Veuillez saisir une quantité.", error=True)
            return
        try:
            qte = float(qte_str)
        except ValueError:
            self._show_msg("Quantité invalide.", error=True)
            return

        try:
            datetime.strptime(date_str, "%Y-%m-%d")
        except ValueError:
            self._show_msg("Date invalide. Format : YYYY-MM-DD", error=True)
            return

        type_op = self.type_var.get()
        if type_op == "entree":
            result = ajouter_entree(qte, desc, date_str)
        else:
            result = ajouter_sortie(qte, desc, date_str)

        if result["success"]:
            self._show_msg(result["message"], error=False)
            self.entry_qte.delete(0, "end")
            self.entry_desc.delete(0, "end")
            self.entry_date.delete(0, "end")
            self.entry_date.insert(0, datetime.now().strftime("%Y-%m-%d"))
            self.refresh_stock()
            self._refresh_recent()
            # Alerte stock
            if result.get("alerte", {}).get("active"):
                mb.showwarning("Alerte Stock", result["alerte"]["message"])
        else:
            self._show_msg(result["message"], error=True)

    def _show_msg(self, msg, error=False):
        color = "#dc3545" if error else "#28a745"
        self.lbl_msg.configure(text=msg, text_color=color)
        self.after(4000, lambda: self.lbl_msg.configure(text=""))

    def refresh_stock(self):
        unite = get_parametre("unite") or "L"
        stock = get_stock()
        self.lbl_stock.configure(text=f"{stock:.2f} {unite}")

    def _refresh_recent(self):
        for w in self.recent_frame.winfo_children():
            w.destroy()
        from database.db_manager import get_all_operations
        ops = get_all_operations()[:5]
        if not ops:
            ctk.CTkLabel(
                self.recent_frame, text="Aucune opération",
                text_color="#aaa"
            ).pack()
            return
        for op in ops:
            color = "#28a745" if op["type"] == "entree" else "#dc3545"
            icon = "⬆" if op["type"] == "entree" else "⬇"
            unite = get_parametre("unite") or "L"
            row = ctk.CTkFrame(self.recent_frame, fg_color="#f8f9fa", corner_radius=6)
            row.pack(fill="x", padx=5, pady=2)
            ctk.CTkLabel(
                row, text=f"{icon} {op['date']}  |  {op['quantite']:.1f} {unite}  |  Stock: {op['stock_apres']:.1f} {unite}  |  {op.get('description', '')}",
                font=ctk.CTkFont("Helvetica", 11),
                text_color=color, anchor="w"
            ).pack(anchor="w", padx=10, pady=6)
