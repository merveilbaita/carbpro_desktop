"""
Approvisionnement Engins — 3 modes de ravitaillement :

  MODE A — avec_index  : camions (km) et machines (h)
            → index précédent auto-rempli
            → vérification consommation en temps réel
            → basculer "compteur en panne" si index indisponible

  MODE B — sans_index  : Water Tank, Land Cruiser, Porte-char, etc.
            → juste date + quantité + description
            → pas de vérification

  MODE C — panne_index (bascule sur MODE A)
            → compteur cassé, engin roule quand même
            → index masqués, commentaire obligatoire, statut 'panne_index'

Onglet 2 — Consommations Diverses :
            Garage, Groupe élec, Bidon, Fuel Tank, Land Cruiser Direction…
            → catégorie + quantité + motif → déduit du stock
"""

import customtkinter as ctk
from datetime import datetime
import tkinter.messagebox as mb

from database.db_manager import (
    get_all_engins, get_engin, get_dernier_rav_engin,
    get_stock_actuel, get_parametre,
    insert_consommation_diverse, get_consommations_diverses,
    NORMES_CONSOMMATION, LABELS_TYPES, MODES_APPRO, CATEGORIES_DIVERSES
)
from services.engin_service import verifier_consommation, enregistrer_ravitaillement_engin

ICONES_ENGINS = {
    "camion_benne":    "🚛",
    "excavatrice":     "🏗",
    "chargeur":        "🚜",
    "bulldozer":       "🚧",
    "niveleuse":       "🛣",
    "compacteur":      "⚙",
    "vehicule":        "🚗",
    "equipement_fixe": "🛢",
    "autre":           "🔧",
}

COULEURS_STATUT = {
    "normal":       ("#e8f5e9", "#28a745", "✅ Normal"),
    "anomalie":     ("#fce4e4", "#dc3545", "🚨 Anomalie"),
    "non_verifie":  ("#fff8e1", "#856404", "⚠️ Non vérifié"),
    "panne_index":  ("#f3e5f5", "#7b1fa2", "🔧 Panne d'index"),
    "premier":      ("#e3f2fd", "#2d7dd2", "ℹ️ Premier plein"),
}


class ApprovisionnementEngins(ctk.CTkFrame):
    def __init__(self, master, app, user=None):
        super().__init__(master, fg_color="transparent")
        self.app = app
        self.user = user or {}
        self._engin_map = {}
        self._verif_result = None
        self._selected_engin = None
        self._is_premier_plein = False
        self._mode = "avec_index"      # avec_index | sans_index
        self._panne_index = False      # bascule temporaire sur le formulaire
        self._build()

    # ══════════════════════════════════════════════════════════════
    #  CONSTRUCTION
    # ══════════════════════════════════════════════════════════════

    def _build(self):
        # En-tête
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=20, pady=(20, 0))
        ctk.CTkLabel(
            header, text="Approvisionnement Engins",
            font=ctk.CTkFont("Helvetica", 24, "bold"), text_color="#1a3a5c"
        ).pack(side="left")
        ctk.CTkButton(
            header, text="← Tableau de Bord",
            fg_color="#6c757d", hover_color="#545b62", width=150, height=34,
            command=lambda: self.app.show_dashboard()
        ).pack(side="right")

        # Bannière stock
        banner = ctk.CTkFrame(self, fg_color="#1a3a5c", corner_radius=10)
        banner.pack(fill="x", padx=20, pady=(10, 0))
        inner = ctk.CTkFrame(banner, fg_color="transparent")
        inner.pack(fill="x", padx=20, pady=10)
        ctk.CTkLabel(
            inner, text="Stock principal disponible",
            font=ctk.CTkFont("Helvetica", 12), text_color="#aac8e0"
        ).pack(side="left")
        self.lbl_stock = ctk.CTkLabel(
            inner, text="...",
            font=ctk.CTkFont("Helvetica", 20, "bold"), text_color="white"
        )
        self.lbl_stock.pack(side="right")
        self._refresh_stock_banner()

        # Onglets
        self.tabs = ctk.CTkTabview(self, height=500)
        self.tabs.pack(fill="both", expand=True, padx=20, pady=10)
        self.tabs.add("🚛  Ravitaillement Engin")
        self.tabs.add("⛽  Consommations Diverses")

        self._build_tab_engin(self.tabs.tab("🚛  Ravitaillement Engin"))
        self._build_tab_diverses(self.tabs.tab("⛽  Consommations Diverses"))

    # ──────────────────────────────────────────────────────────────
    #  ONGLET 1 — Ravitaillement engin
    # ──────────────────────────────────────────────────────────────

    def _build_tab_engin(self, parent):
        parent.columnconfigure(0, weight=2, uniform="col")
        parent.columnconfigure(1, weight=3, uniform="col")
        parent.rowconfigure(0, weight=1)

        # Colonne gauche
        left = ctk.CTkScrollableFrame(parent, fg_color="white", corner_radius=12)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 8))

        ctk.CTkLabel(
            left, text="Sélection de l'engin",
            font=ctk.CTkFont("Helvetica", 14, "bold"), text_color="#1a3a5c"
        ).pack(anchor="w", padx=16, pady=(14, 6))

        engins = get_all_engins()
        if not engins:
            ctk.CTkLabel(
                left,
                text="Aucun engin enregistré.\nAllez dans Gestion Engins pour en ajouter.",
                text_color="#888", wraplength=200
            ).pack(pady=20)
        else:
            labels = [
                f"{ICONES_ENGINS.get(e['type_engin'], '⚙')}  {e['id_engin']} — "
                f"{LABELS_TYPES.get(e['type_engin'], e['type_engin'])}"
                for e in engins
            ]
            self._engin_map = {l: e for l, e in zip(labels, engins)}
            self._initial_label = labels[0]
            self.combo_engin = ctk.CTkComboBox(
                left, values=labels, height=40,
                font=ctk.CTkFont("Helvetica", 12),
                command=self._on_engin_selected
            )
            self.combo_engin.pack(fill="x", padx=16, pady=(0, 8))
            self.combo_engin.set(labels[0])

        # Badge mode (affiché dynamiquement)
        self.badge_mode = ctk.CTkFrame(left, fg_color="#e3f2fd", corner_radius=8)
        self.lbl_badge_mode = ctk.CTkLabel(
            self.badge_mode, text="",
            font=ctk.CTkFont("Helvetica", 11, "bold"), text_color="#2d7dd2"
        )
        self.lbl_badge_mode.pack(padx=12, pady=8)

        # ── Date ─────────────────────────────────────────────────
        ctk.CTkLabel(
            left, text="Données du ravitaillement",
            font=ctk.CTkFont("Helvetica", 14, "bold"), text_color="#1a3a5c"
        ).pack(anchor="w", padx=16, pady=(8, 4))

        ctk.CTkLabel(left, text="Date *", text_color="#555",
                     font=ctk.CTkFont("Helvetica", 11, "bold"), anchor="w"
                     ).pack(anchor="w", padx=16)
        self.e_date = ctk.CTkEntry(
            left, height=38, font=ctk.CTkFont("Helvetica", 12),
            fg_color="#f8f9fa", border_color="#ced4da"
        )
        self.e_date.insert(0, datetime.now().strftime("%Y-%m-%d"))
        self.e_date.pack(fill="x", padx=16, pady=(2, 8))

        # ── Bouton panne d'index (visible seulement pour avec_index) ─
        self.frame_panne = ctk.CTkFrame(left, fg_color="transparent")
        self.frame_panne.pack(fill="x", padx=16, pady=(0, 6))
        self.var_panne = ctk.BooleanVar(value=False)
        self.chk_panne = ctk.CTkCheckBox(
            self.frame_panne,
            text="⚠️  Compteur en panne (index non disponible)",
            variable=self.var_panne,
            font=ctk.CTkFont("Helvetica", 11),
            text_color="#7b1fa2",
            fg_color="#7b1fa2", hover_color="#6a1a9a",
            command=self._on_panne_toggle
        )
        self.chk_panne.pack(anchor="w")

        # ── Index précédent ───────────────────────────────────────
        self.frame_index_prec = ctk.CTkFrame(left, fg_color="transparent")
        self.frame_index_prec.pack(fill="x", padx=16)
        self.lbl_index_prec_title = ctk.CTkLabel(
            self.frame_index_prec, text="Index précédent (km)",
            text_color="#555", font=ctk.CTkFont("Helvetica", 11, "bold"), anchor="w"
        )
        self.lbl_index_prec_title.pack(anchor="w")
        self.e_index_prec = ctk.CTkEntry(
            self.frame_index_prec, height=38,
            font=ctk.CTkFont("Helvetica", 12),
            fg_color="#eef5ff", border_color="#aac8e0"
        )
        self.e_index_prec.pack(fill="x", pady=(2, 2))
        self.lbl_last_info = ctk.CTkLabel(
            self.frame_index_prec, text="",
            font=ctk.CTkFont("Helvetica", 10), text_color="#666"
        )
        self.lbl_last_info.pack(anchor="w", pady=(0, 6))

        # ── Index actuel ──────────────────────────────────────────
        self.lbl_index_act_title = ctk.CTkLabel(
            left, text="Index actuel (km) *",
            text_color="#555", font=ctk.CTkFont("Helvetica", 11, "bold"), anchor="w"
        )
        self.lbl_index_act_title.pack(anchor="w", padx=16)
        self.e_index_act = ctk.CTkEntry(
            left, height=38, placeholder_text="Entrez l'index actuel",
            font=ctk.CTkFont("Helvetica", 12),
            fg_color="#f8f9fa", border_color="#ced4da"
        )
        self.e_index_act.pack(fill="x", padx=16, pady=(2, 4))
        self.e_index_act.bind("<FocusOut>", self._on_index_changed)
        self.e_index_act.bind("<Return>", self._on_index_changed)

        # ── Quantité ──────────────────────────────────────────────
        ctk.CTkLabel(
            left, text="Quantité à servir (L) *",
            text_color="#555", font=ctk.CTkFont("Helvetica", 11, "bold"), anchor="w"
        ).pack(anchor="w", padx=16, pady=(8, 0))
        self.e_qte = ctk.CTkEntry(
            left, height=38, placeholder_text="Ex: 150",
            font=ctk.CTkFont("Helvetica", 13, "bold"),
            fg_color="#f8f9fa", border_color="#ced4da"
        )
        self.e_qte.pack(fill="x", padx=16, pady=(2, 2))
        self.lbl_theo = ctk.CTkLabel(
            left, text="", font=ctk.CTkFont("Helvetica", 10), text_color="#2d7dd2"
        )
        self.lbl_theo.pack(anchor="w", padx=16)

        # ── Commentaire ───────────────────────────────────────────
        self.lbl_comment_title = ctk.CTkLabel(
            left, text="Commentaire",
            text_color="#555", font=ctk.CTkFont("Helvetica", 11, "bold"), anchor="w"
        )
        self.lbl_comment_title.pack(anchor="w", padx=16, pady=(8, 0))
        self.e_comment = ctk.CTkEntry(
            left, height=38, placeholder_text="Optionnel",
            font=ctk.CTkFont("Helvetica", 12),
            fg_color="#f8f9fa", border_color="#ced4da"
        )
        self.e_comment.pack(fill="x", padx=16, pady=(2, 10))

        # ── Bouton ────────────────────────────────────────────────
        ctk.CTkButton(
            left, text="✓  Enregistrer le ravitaillement",
            height=46, fg_color="#2d7dd2", hover_color="#1a5fa8",
            font=ctk.CTkFont("Helvetica", 13, "bold"),
            command=self._submit_engin
        ).pack(fill="x", padx=16, pady=(0, 6))

        self.lbl_msg = ctk.CTkLabel(left, text="", font=ctk.CTkFont("Helvetica", 11))
        self.lbl_msg.pack(pady=4)

        # Colonne droite
        right = ctk.CTkFrame(parent, fg_color="transparent")
        right.grid(row=0, column=1, sticky="nsew")
        right.rowconfigure(1, weight=1)
        right.columnconfigure(0, weight=1)

        self.verif_card = ctk.CTkFrame(right, fg_color="white", corner_radius=12)
        self.verif_card.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        self._build_verif_card()

        hist_card = ctk.CTkFrame(right, fg_color="white", corner_radius=12)
        hist_card.grid(row=1, column=0, sticky="nsew")
        ctk.CTkLabel(
            hist_card, text="Historique de l'engin",
            font=ctk.CTkFont("Helvetica", 13, "bold"), text_color="#1a3a5c"
        ).pack(anchor="w", padx=16, pady=(12, 4))
        self.hist_scroll = ctk.CTkScrollableFrame(hist_card, fg_color="transparent")
        self.hist_scroll.pack(fill="both", expand=True, padx=8, pady=(0, 10))

        if hasattr(self, '_initial_label'):
            self.after(50, lambda: self._on_engin_selected(self._initial_label))

    # ──────────────────────────────────────────────────────────────
    #  ONGLET 2 — Consommations diverses
    # ──────────────────────────────────────────────────────────────

    def _build_tab_diverses(self, parent):
        parent.columnconfigure(0, weight=2, uniform="col")
        parent.columnconfigure(1, weight=3, uniform="col")
        parent.rowconfigure(0, weight=1)

        # Formulaire
        left = ctk.CTkScrollableFrame(parent, fg_color="white", corner_radius=12)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 8))

        ctk.CTkLabel(
            left,
            text="Saisie d'une consommation\nen dehors du suivi engins",
            font=ctk.CTkFont("Helvetica", 13, "bold"), text_color="#1a3a5c",
            justify="left"
        ).pack(anchor="w", padx=16, pady=(14, 2))

        ctk.CTkLabel(
            left,
            text="Garage, groupe élec, bidon, Land Cruiser direction…",
            font=ctk.CTkFont("Helvetica", 10), text_color="#888"
        ).pack(anchor="w", padx=16, pady=(0, 10))

        # Date
        ctk.CTkLabel(left, text="Date *", text_color="#555",
                     font=ctk.CTkFont("Helvetica", 11, "bold"), anchor="w"
                     ).pack(anchor="w", padx=16)
        self.d_date = ctk.CTkEntry(
            left, height=38, font=ctk.CTkFont("Helvetica", 12),
            fg_color="#f8f9fa", border_color="#ced4da"
        )
        self.d_date.insert(0, datetime.now().strftime("%Y-%m-%d"))
        self.d_date.pack(fill="x", padx=16, pady=(2, 10))

        # Catégorie
        ctk.CTkLabel(left, text="Catégorie *", text_color="#555",
                     font=ctk.CTkFont("Helvetica", 11, "bold"), anchor="w"
                     ).pack(anchor="w", padx=16)
        self.combo_cat = ctk.CTkComboBox(
            left, values=CATEGORIES_DIVERSES, height=38,
            font=ctk.CTkFont("Helvetica", 12)
        )
        self.combo_cat.set(CATEGORIES_DIVERSES[0])
        self.combo_cat.pack(fill="x", padx=16, pady=(2, 10))

        # Quantité
        ctk.CTkLabel(left, text="Quantité (L) *", text_color="#555",
                     font=ctk.CTkFont("Helvetica", 11, "bold"), anchor="w"
                     ).pack(anchor="w", padx=16)
        self.d_qte = ctk.CTkEntry(
            left, height=38, placeholder_text="Ex: 30",
            font=ctk.CTkFont("Helvetica", 13, "bold"),
            fg_color="#f8f9fa", border_color="#ced4da"
        )
        self.d_qte.pack(fill="x", padx=16, pady=(2, 10))

        # Motif
        ctk.CTkLabel(left, text="Motif / Détail", text_color="#555",
                     font=ctk.CTkFont("Helvetica", 11, "bold"), anchor="w"
                     ).pack(anchor="w", padx=16)
        self.d_motif = ctk.CTkEntry(
            left, height=38, placeholder_text="Optionnel",
            font=ctk.CTkFont("Helvetica", 12),
            fg_color="#f8f9fa", border_color="#ced4da"
        )
        self.d_motif.pack(fill="x", padx=16, pady=(2, 12))

        ctk.CTkButton(
            left, text="✓  Enregistrer la consommation",
            height=46, fg_color="#856404", hover_color="#6d5204",
            font=ctk.CTkFont("Helvetica", 13, "bold"),
            command=self._submit_diverse
        ).pack(fill="x", padx=16, pady=(0, 6))

        self.lbl_msg_d = ctk.CTkLabel(left, text="", font=ctk.CTkFont("Helvetica", 11))
        self.lbl_msg_d.pack(pady=4)

        # Historique consommations diverses
        right = ctk.CTkFrame(parent, fg_color="white", corner_radius=12)
        right.grid(row=0, column=1, sticky="nsew")

        ctk.CTkLabel(
            right, text="Historique des consommations diverses",
            font=ctk.CTkFont("Helvetica", 13, "bold"), text_color="#1a3a5c"
        ).pack(anchor="w", padx=16, pady=(12, 4))

        self.hist_diverses = ctk.CTkScrollableFrame(right, fg_color="transparent")
        self.hist_diverses.pack(fill="both", expand=True, padx=8, pady=(0, 10))
        self._refresh_hist_diverses()

    # ══════════════════════════════════════════════════════════════
    #  LOGIQUE ONGLET 1
    # ══════════════════════════════════════════════════════════════

    def _refresh_stock_banner(self):
        unite = get_parametre("unite") or "L"
        stock = get_stock_actuel()
        seuil = float(get_parametre("seuil_alerte") or 500)
        if stock < 0:
            self.lbl_stock.configure(
                text=f"{stock:.2f} {unite}  ⚠️ DETTE",
                text_color="#ffcc00"
            )
        elif stock <= seuil:
            self.lbl_stock.configure(
                text=f"{stock:.2f} {unite}",
                text_color="#ff6b6b"
            )
        else:
            self.lbl_stock.configure(
                text=f"{stock:.2f} {unite}",
                text_color="white"
            )

    def _on_engin_selected(self, label):
        engin = self._engin_map.get(label)
        if not engin:
            return
        self._selected_engin = engin["id_engin"]
        type_engin = engin["type_engin"]
        self._mode = engin.get("mode_appro") or MODES_APPRO.get(type_engin, "avec_index")

        # Réinitialiser panne d'index
        self._panne_index = False
        self.var_panne.set(False)

        # Mettre à jour labels d'index
        unite_label = "km" if type_engin == "camion_benne" else "h (heures)"
        self.lbl_index_prec_title.configure(text=f"Index précédent ({unite_label})")
        self.lbl_index_act_title.configure(text=f"Index actuel ({unite_label}) *")

        # Reset champs
        self.e_index_prec.delete(0, "end")
        self.e_index_act.delete(0, "end")
        self.lbl_theo.configure(text="")
        self._verif_result = None

        # Déterminer premier plein
        dernier = get_dernier_rav_engin(engin["id_engin"])
        self._is_premier_plein = (dernier is None)

        self._apply_mode_ui(dernier)
        self._build_verif_card()
        self._refresh_historique()

    def _apply_mode_ui(self, dernier=None):
        """Adapte l'interface selon le mode et l'état panne."""

        if self._mode == "sans_index":
            # ── MODE sans_index ───────────────────────────────────
            # Masquer tout ce qui concerne les index
            self.badge_mode.pack(fill="x", padx=16, pady=(0, 8))
            self.lbl_badge_mode.configure(
                text="🛢  Engin sans suivi d'index — saisissez uniquement la quantité",
                text_color="#2d7dd2"
            )
            self.badge_mode.configure(fg_color="#e3f2fd")
            self.frame_panne.pack_forget()
            self.frame_index_prec.pack_forget()
            self.lbl_index_act_title.pack_forget()
            self.e_index_act.pack_forget()
            self.lbl_theo.pack_forget()
            self.lbl_comment_title.configure(text="Description")
            self.e_comment.configure(placeholder_text="Optionnel")

        elif self._panne_index:
            # ── MODE panne_index ──────────────────────────────────
            self.badge_mode.pack(fill="x", padx=16, pady=(0, 8),
                                 before=self.e_date)
            self.lbl_badge_mode.configure(
                text="🔧  Compteur en panne — ravitaillement sans suivi d'index",
                text_color="#7b1fa2"
            )
            self.badge_mode.configure(fg_color="#f3e5f5")
            self.frame_panne.pack(fill="x", padx=16, pady=(0, 6))
            self.frame_index_prec.pack_forget()
            self.lbl_index_act_title.pack_forget()
            self.e_index_act.pack_forget()
            self.lbl_theo.pack_forget()
            self.lbl_comment_title.configure(text="Motif / Description panne *")
            self.e_comment.configure(placeholder_text="Décrivez la situation (obligatoire)")

        else:
            # ── MODE avec_index ───────────────────────────────────
            self.frame_panne.pack(fill="x", padx=16, pady=(0, 6))

            if self._is_premier_plein:
                self.badge_mode.pack(fill="x", padx=16, pady=(0, 8))
                self.lbl_badge_mode.configure(
                    text="ℹ️  Premier plein — saisissez uniquement l'index actuel",
                    text_color="#2d7dd2"
                )
                self.badge_mode.configure(fg_color="#e3f2fd")
                self.frame_index_prec.pack_forget()
            else:
                self.badge_mode.pack_forget()
                # Afficher index précédent
                self.frame_index_prec.pack(fill="x", padx=16)
                if dernier:
                    self.e_index_prec.delete(0, "end")
                    self.e_index_prec.insert(0, str(dernier["index_actuel"]))
                    self.lbl_last_info.configure(
                        text=f"Dernier : {dernier['date']}  —  "
                             f"{dernier['qte_donnee']:.0f} L  —  "
                             f"Index : {dernier['index_actuel']:.1f}"
                    )

            # Afficher index actuel
            self.lbl_index_act_title.pack(anchor="w", padx=16)
            self.e_index_act.pack(fill="x", padx=16, pady=(2, 4))
            self.lbl_theo.pack(anchor="w", padx=16)
            self.lbl_comment_title.configure(text="Commentaire / Motif anomalie")
            self.e_comment.configure(placeholder_text="Optionnel")

    def _on_panne_toggle(self):
        self._panne_index = self.var_panne.get()
        dernier = get_dernier_rav_engin(self._selected_engin) if self._selected_engin else None
        self._verif_result = None
        self._apply_mode_ui(dernier)
        self._build_verif_card()

    def _on_index_changed(self, event=None):
        if self._mode != "avec_index" or self._panne_index:
            return
        engin_label = self.combo_engin.get() if hasattr(self, 'combo_engin') else ""
        engin = self._engin_map.get(engin_label)
        if not engin:
            return
        try:
            index_actuel = float(self.e_index_act.get().replace(",", "."))
        except ValueError:
            return

        if self._is_premier_plein:
            self._build_verif_card()
            return

        self._verif_result = verifier_consommation(
            engin["id_engin"], engin["type_engin"], index_actuel
        )
        self._build_verif_card()

        try:
            index_prec = float(self.e_index_prec.get().replace(",", "."))
            diff = index_actuel - index_prec
            if diff > 0:
                from services.engin_service import calculer_quantite_theorique
                qte_theo = calculer_quantite_theorique(engin["type_engin"], diff)
                unite = NORMES_CONSOMMATION.get(engin["type_engin"], {}).get("unite_index", "h")
                self.lbl_theo.configure(
                    text=f"Quantité théorique pour {diff:.1f} {unite} : ~{qte_theo:.1f} L"
                )
        except ValueError:
            pass

    def _build_verif_card(self):
        for w in self.verif_card.winfo_children():
            w.destroy()

        ctk.CTkLabel(
            self.verif_card, text="Contrôle de consommation",
            font=ctk.CTkFont("Helvetica", 13, "bold"), text_color="#1a3a5c"
        ).pack(anchor="w", padx=16, pady=(12, 4))

        # Mode sans index
        if self._mode == "sans_index":
            badge = ctk.CTkFrame(self.verif_card, fg_color="#e3f2fd", corner_radius=8)
            badge.pack(fill="x", padx=16, pady=(4, 14))
            ctk.CTkLabel(
                badge,
                text="🛢  Ravitaillement direct\nAucun suivi d'index pour cet équipement.\n"
                     "La quantité sera déduite du stock.",
                font=ctk.CTkFont("Helvetica", 11), text_color="#2d7dd2", justify="left"
            ).pack(anchor="w", padx=12, pady=10)
            return

        # Panne d'index
        if self._panne_index:
            badge = ctk.CTkFrame(self.verif_card, fg_color="#f3e5f5", corner_radius=8)
            badge.pack(fill="x", padx=16, pady=(4, 14))
            ctk.CTkLabel(
                badge,
                text="🔧  Compteur en panne\nRavitaillement enregistré sans vérification.\n"
                     "Le statut sera marqué 'panne_index'.\n"
                     "⚠️  Le commentaire est obligatoire.",
                font=ctk.CTkFont("Helvetica", 11), text_color="#7b1fa2", justify="left"
            ).pack(anchor="w", padx=12, pady=10)
            return

        # Premier plein
        if self._is_premier_plein:
            badge = ctk.CTkFrame(self.verif_card, fg_color="#e3f2fd", corner_radius=8)
            badge.pack(fill="x", padx=16, pady=(4, 14))
            ctk.CTkLabel(
                badge,
                text="ℹ️  Premier plein\nAucun contrôle de consommation.\n"
                     "L'index saisi sera la référence de départ.",
                font=ctk.CTkFont("Helvetica", 11), text_color="#2d7dd2", justify="left"
            ).pack(anchor="w", padx=12, pady=10)
            return

        if not self._verif_result:
            ctk.CTkLabel(
                self.verif_card,
                text="Saisissez l'index actuel\npour voir le résultat du contrôle.",
                text_color="#aaa", font=ctk.CTkFont("Helvetica", 11), wraplength=350
            ).pack(padx=16, pady=(4, 14))
            return

        v = self._verif_result
        statut = v.get("statut", "non_verifie")
        if v.get("erreur"):
            bg, fg, label = "#fce4e4", "#dc3545", "❌ Erreur de saisie"
        else:
            bg, fg, label = COULEURS_STATUT.get(statut, COULEURS_STATUT["non_verifie"])

        badge = ctk.CTkFrame(self.verif_card, fg_color=bg, corner_radius=8)
        badge.pack(fill="x", padx=16, pady=(4, 8))
        ctk.CTkLabel(
            badge, text=label,
            font=ctk.CTkFont("Helvetica", 13, "bold"), text_color=fg
        ).pack(anchor="w", padx=12, pady=(8, 2))
        ctk.CTkLabel(
            badge, text=v.get("detail") or v.get("message", ""),
            font=ctk.CTkFont("Helvetica", 11), text_color="#333",
            wraplength=370, anchor="w", justify="left"
        ).pack(anchor="w", padx=12, pady=(0, 10))

        if v.get("verifie"):
            metrics = ctk.CTkFrame(self.verif_card, fg_color="#f8f9fa", corner_radius=8)
            metrics.pack(fill="x", padx=16, pady=(0, 8))
            metrics.columnconfigure((0, 1, 2), weight=1)
            for i, (lbl, val, col) in enumerate([
                ("Différence", f"{v['difference']:.1f} {v.get('unite_index','')}", "#1a3a5c"),
                ("Taux réel",  f"{v['taux_reel']:.2f} {v.get('unite_taux','')}", fg),
                ("Norme",      f"{v['norme_ref']:.1f} {v.get('unite_taux','')}", "#555"),
            ]):
                f = ctk.CTkFrame(metrics, fg_color="transparent")
                f.grid(row=0, column=i, padx=8, pady=8, sticky="ew")
                ctk.CTkLabel(f, text=val,
                             font=ctk.CTkFont("Helvetica", 16, "bold"),
                             text_color=col).pack()
                ctk.CTkLabel(f, text=lbl,
                             font=ctk.CTkFont("Helvetica", 9),
                             text_color="#888").pack()

        if statut == "anomalie":
            alerte = ctk.CTkFrame(self.verif_card, fg_color="#dc3545", corner_radius=8)
            alerte.pack(fill="x", padx=16, pady=(0, 12))
            ctk.CTkLabel(
                alerte, text="⚠️  Anomalie ! Ajoutez un commentaire.",
                text_color="white", font=ctk.CTkFont("Helvetica", 11, "bold")
            ).pack(padx=12, pady=8)

    def _submit_engin(self):
        engin_label = self.combo_engin.get() if hasattr(self, 'combo_engin') else ""
        engin = self._engin_map.get(engin_label)
        if not engin:
            self._show_msg("Sélectionnez un engin.", error=True)
            return

        date_str = self.e_date.get().strip()
        try:
            datetime.strptime(date_str, "%Y-%m-%d")
        except ValueError:
            self._show_msg("Date invalide (YYYY-MM-DD).", error=True)
            return

        try:
            qte = float(self.e_qte.get().strip().replace(",", "."))
            if qte <= 0:
                raise ValueError
        except ValueError:
            self._show_msg("Quantité invalide.", error=True)
            return

        comment = self.e_comment.get().strip()

        # ── CAS sans_index ────────────────────────────────────────
        if self._mode == "sans_index":
            stock_dispo = get_stock_actuel()
            if qte > stock_dispo:
                if not mb.askyesno(
                    "Stock insuffisant — Débit fournisseur",
                    f"Stock actuel : {stock_dispo:.2f} L\n"
                    f"Quantité demandée : {qte:.2f} L\n\n"
                    f"Le stock deviendra négatif ({stock_dispo - qte:.2f} L).\n"
                    f"Cela correspond à un débit fournisseur direct.\n"
                    f"Enregistrez l'entrée stock dès réception de la facture.\n\n"
                    f"Confirmer ?"
                ):
                    return
            result = enregistrer_ravitaillement_engin(
                date=date_str, id_engin=engin["id_engin"],
                type_engin=engin["type_engin"],
                index_precedent=0, index_actuel=0,
                qte_donnee=qte, premier_plein=True,
                commentaire=comment or "Sans index",
                operateur=self.user.get("nom", "")
            )
            self._fin_submit(result, engin_label)
            return

        # ── CAS panne_index ───────────────────────────────────────
        if self._panne_index:
            if not comment:
                self._show_msg("Le commentaire est obligatoire (panne d'index).", error=True)
                return
            stock_dispo = get_stock_actuel()
            if qte > stock_dispo:
                if not mb.askyesno(
                    "Stock insuffisant — Débit fournisseur",
                    f"Stock actuel : {stock_dispo:.2f} L\n"
                    f"Quantité demandée : {qte:.2f} L\n\n"
                    f"Le stock deviendra négatif ({stock_dispo - qte:.2f} L).\n"
                    f"Débit fournisseur direct — facture à venir.\n\n"
                    f"Confirmer ?"
                ):
                    return
            result = enregistrer_ravitaillement_engin(
                date=date_str, id_engin=engin["id_engin"],
                type_engin=engin["type_engin"],
                index_precedent=0, index_actuel=0,
                qte_donnee=qte, premier_plein=True,
                commentaire=f"[PANNE INDEX] {comment}",
                operateur=self.user.get("nom", "")
            )
            # Forcer le statut panne_index
            self._fin_submit(result, engin_label, statut_override="panne_index")
            return

        # ── CAS avec_index ────────────────────────────────────────
        try:
            index_act = float(self.e_index_act.get().replace(",", "."))
        except ValueError:
            self._show_msg("Index actuel invalide.", error=True)
            return

        if self._is_premier_plein:
            index_prec = index_act
        else:
            try:
                index_prec = float(self.e_index_prec.get().replace(",", "."))
            except ValueError:
                self._show_msg("Index précédent invalide.", error=True)
                return
            if index_act < index_prec:
                self._show_msg("L'index actuel doit être ≥ à l'index précédent.", error=True)
                return

        if (not self._is_premier_plein and self._verif_result
                and self._verif_result.get("statut") == "anomalie" and not comment):
            if not mb.askyesno(
                "Anomalie sans commentaire",
                "Une anomalie a été détectée mais aucun commentaire fourni.\n"
                "Voulez-vous enregistrer quand même ?"
            ):
                return

        stock_dispo = get_stock_actuel()
        if qte > stock_dispo:
            if not mb.askyesno(
                "Stock insuffisant — Débit fournisseur",
                f"Stock actuel : {stock_dispo:.2f} L\n"
                f"Quantité demandée : {qte:.2f} L\n\n"
                f"Le stock deviendra négatif ({stock_dispo - qte:.2f} L).\n"
                f"Cela correspond à un débit fournisseur direct.\n"
                f"Enregistrez l'entrée stock dès réception de la facture.\n\n"
                f"Confirmer ?"
            ):
                return

        result = enregistrer_ravitaillement_engin(
            date=date_str, id_engin=engin["id_engin"],
            type_engin=engin["type_engin"],
            index_precedent=index_prec, index_actuel=index_act,
            qte_donnee=qte, premier_plein=self._is_premier_plein,
            commentaire=comment, operateur=self.user.get("nom", "")
        )
        self._fin_submit(result, engin_label)

    def _fin_submit(self, result, engin_label, statut_override=None):
        if result["success"]:
            unite = get_parametre("unite") or "L"
            stock = result.get("stock_apres", 0)
            statut = statut_override or result["statut"]
            negatif = result.get("stock_negatif", False)

            stock_txt = f"{stock:.2f} {unite}"
            if negatif:
                stock_txt += "  ⚠️ DETTE FOURNISSEUR"

            if statut == "anomalie":
                self._show_msg(f"⚠️ Enregistré avec anomalie. Stock : {stock_txt}", error=True)
                mb.showwarning("Anomalie",
                               f"{result['message']}\n\nStock : {stock_txt}")
            elif statut == "panne_index":
                self._show_msg(f"🔧 Enregistré (panne d'index). Stock : {stock_txt}",
                               error=negatif)
            elif self._is_premier_plein:
                self._show_msg(f"✅ Premier plein. Stock : {stock_txt}", error=negatif)
            else:
                self._show_msg(f"✅ Enregistré. Stock : {stock_txt}", error=negatif)

            self._refresh_stock_banner()
            self.e_index_act.delete(0, "end")
            self.e_qte.delete(0, "end")
            self.e_comment.delete(0, "end")
            self.lbl_theo.configure(text="")
            self._verif_result = None
            self._panne_index = False
            self.var_panne.set(False)
            self._on_engin_selected(engin_label)
        else:
            self._show_msg(result["message"], error=True)

    def _show_msg(self, msg, error=False):
        color = "#dc3545" if error else "#28a745"
        self.lbl_msg.configure(text=msg, text_color=color)
        self.after(6000, lambda: self.lbl_msg.configure(text=""))

    def _refresh_historique(self):
        for w in self.hist_scroll.winfo_children():
            w.destroy()
        if not self._selected_engin:
            return

        from database.db_manager import get_rav_engins
        ops = get_rav_engins(id_engin=self._selected_engin)[:15]
        if not ops:
            ctk.CTkLabel(
                self.hist_scroll, text="Aucun historique.",
                text_color="#aaa"
            ).pack(pady=10)
            return

        engin = get_engin(self._selected_engin)
        type_engin = engin["type_engin"] if engin else ""
        unite = NORMES_CONSOMMATION.get(type_engin, {}).get("unite_index", "")
        unite_taux = "km/L" if type_engin == "camion_benne" else "L/h"

        hdr = ctk.CTkFrame(self.hist_scroll, fg_color="#e8f0fe", corner_radius=6)
        hdr.pack(fill="x", pady=(0, 2))
        hdr.columnconfigure((0, 1, 2, 3, 4, 5), weight=1)
        for i, h in enumerate(["Date", f"Δ {unite}", "Q (L)",
                                f"Taux", "Norme", "Statut"]):
            ctk.CTkLabel(hdr, text=h,
                         font=ctk.CTkFont("Helvetica", 10, "bold"),
                         text_color="#1a3a5c").grid(row=0, column=i, padx=4, pady=4)

        for i, op in enumerate(ops):
            st = op["statut"]
            bg_col, _, _ = COULEURS_STATUT.get(st, COULEURS_STATUT["non_verifie"])
            bg = bg_col if st in ("anomalie", "panne_index") else (
                "#f8f8f8" if i % 2 == 0 else "white")
            row = ctk.CTkFrame(self.hist_scroll, fg_color=bg, corner_radius=4)
            row.pack(fill="x", pady=1)
            row.columnconfigure((0, 1, 2, 3, 4, 5), weight=1)

            taux_str = f"{op['taux_reel']:.2f}" if op.get("taux_reel") else "—"
            norme_str = f"{op['norme_ref']:.1f}" if op.get("norme_ref") else "—"
            _, sc, sl = COULEURS_STATUT.get(st, COULEURS_STATUT["non_verifie"])

            for j, v in enumerate([op["date"], f"{op['difference_index']:.1f}",
                                    f"{op['qte_donnee']:.0f}", taux_str, norme_str, sl]):
                ctk.CTkLabel(
                    row, text=v,
                    font=ctk.CTkFont("Helvetica", 10, "bold" if j == 5 else "normal"),
                    text_color=sc if j == 5 else "#333"
                ).grid(row=0, column=j, padx=4, pady=4)

            if op.get("commentaire"):
                ctk.CTkLabel(
                    self.hist_scroll,
                    text=f"  💬 {op['commentaire']}",
                    font=ctk.CTkFont("Helvetica", 9), text_color="#666", anchor="w"
                ).pack(fill="x", padx=8)

    # ══════════════════════════════════════════════════════════════
    #  LOGIQUE ONGLET 2
    # ══════════════════════════════════════════════════════════════

    def _submit_diverse(self):
        date_str = self.d_date.get().strip()
        try:
            datetime.strptime(date_str, "%Y-%m-%d")
        except ValueError:
            self._show_msg_d("Date invalide (YYYY-MM-DD).", error=True)
            return

        try:
            qte = float(self.d_qte.get().strip().replace(",", "."))
            if qte <= 0:
                raise ValueError
        except ValueError:
            self._show_msg_d("Quantité invalide.", error=True)
            return

        stock_dispo = get_stock_actuel()
        if qte > stock_dispo:
            if not mb.askyesno(
                "Stock insuffisant — Débit fournisseur",
                f"Stock actuel : {stock_dispo:.2f} L\n"
                f"Quantité demandée : {qte:.2f} L\n\n"
                f"Le stock deviendra négatif ({stock_dispo - qte:.2f} L).\n"
                f"Cela correspond à un débit fournisseur direct.\n"
                f"Enregistrez l'entrée stock dès réception de la facture.\n\n"
                f"Confirmer quand même ?"
            ):
                return

        categorie = self.combo_cat.get()
        motif = self.d_motif.get().strip()

        stock_apres = insert_consommation_diverse(
            date=date_str,
            categorie=categorie,
            quantite=qte,
            motif=motif,
            operateur=self.user.get("nom", "")
        )

        unite = get_parametre("unite") or "L"
        self._show_msg_d(
            f"✅ {qte:.0f} L enregistré. Stock : {stock_apres:.2f} {unite}"
        )
        self._refresh_stock_banner()
        self.d_qte.delete(0, "end")
        self.d_motif.delete(0, "end")
        self._refresh_hist_diverses()

    def _refresh_hist_diverses(self):
        for w in self.hist_diverses.winfo_children():
            w.destroy()
        ops = get_consommations_diverses()[:30]
        if not ops:
            ctk.CTkLabel(
                self.hist_diverses, text="Aucune consommation diverse enregistrée.",
                text_color="#aaa"
            ).pack(pady=10)
            return

        hdr = ctk.CTkFrame(self.hist_diverses, fg_color="#f5e6c8", corner_radius=6)
        hdr.pack(fill="x", pady=(0, 2))
        hdr.columnconfigure((0, 1, 2, 3), weight=1)
        for i, h in enumerate(["Date", "Catégorie", "Q (L)", "Motif"]):
            ctk.CTkLabel(hdr, text=h,
                         font=ctk.CTkFont("Helvetica", 10, "bold"),
                         text_color="#5a3e00").grid(row=0, column=i, padx=6, pady=4)

        for i, op in enumerate(ops):
            bg = "#fffaf0" if i % 2 == 0 else "white"
            row = ctk.CTkFrame(self.hist_diverses, fg_color=bg, corner_radius=4)
            row.pack(fill="x", pady=1)
            row.columnconfigure((0, 1, 2, 3), weight=1)
            for j, v in enumerate([
                op["date"],
                op["categorie"],
                f"{op['quantite']:.0f} L",
                op.get("motif") or "—"
            ]):
                ctk.CTkLabel(
                    row, text=v,
                    font=ctk.CTkFont("Helvetica", 10), text_color="#333"
                ).grid(row=0, column=j, padx=6, pady=3)

    def _show_msg_d(self, msg, error=False):
        color = "#dc3545" if error else "#28a745"
        self.lbl_msg_d.configure(text=msg, text_color=color)
        self.after(6000, lambda: self.lbl_msg_d.configure(text=""))
