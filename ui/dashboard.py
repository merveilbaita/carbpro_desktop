import customtkinter as ctk
from datetime import datetime, date
from database.db_manager import (
    get_stock_actuel, get_parametre, get_stats_12_mois,
    get_totaux_mensuels, get_all_operations, get_anomalies_engins,
    get_stats_engins_mois, get_all_engins, get_consommations_diverses,
    LABELS_TYPES
)
from services.stock_service import verifier_alerte_stock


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
    "normal":       "#28a745",
    "anomalie":     "#dc3545",
    "non_verifie":  "#856404",
    "panne_index":  "#7b1fa2",
    "premier":      "#2d7dd2",
}


class Dashboard(ctk.CTkFrame):
    def __init__(self, master, app):
        super().__init__(master, fg_color="transparent")
        self.app = app
        self._build()
        self.refresh()

    # ══════════════════════════════════════════════════════════════
    #  CONSTRUCTION
    # ══════════════════════════════════════════════════════════════

    def _build(self):
        # ── En-tête ───────────────────────────────────────────────
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=20, pady=(18, 6))

        ctk.CTkLabel(
            header, text="Tableau de Bord",
            font=ctk.CTkFont("Helvetica", 24, "bold"),
            text_color="#1a3a5c"
        ).pack(side="left")

        right_header = ctk.CTkFrame(header, fg_color="transparent")
        right_header.pack(side="right")

        ctk.CTkButton(
            right_header, text="🔄  Actualiser",
            height=34, width=120,
            fg_color="#2d7dd2", hover_color="#1a5fa8",
            font=ctk.CTkFont("Helvetica", 12),
            command=self.refresh
        ).pack(side="right", padx=(6, 0))

        self.lbl_date = ctk.CTkLabel(
            right_header, text="",
            font=ctk.CTkFont("Helvetica", 11),
            text_color="#888"
        )
        self.lbl_date.pack(side="right")

        # ── Bannière alerte stock ─────────────────────────────────
        self.alerte_frame = ctk.CTkFrame(self, fg_color="#fff3cd", corner_radius=8)
        self.lbl_alerte = ctk.CTkLabel(
            self.alerte_frame, text="",
            font=ctk.CTkFont("Helvetica", 12, "bold"),
            text_color="#856404"
        )
        self.lbl_alerte.pack(padx=15, pady=10)

        # ── Ligne 1 : 4 grandes cartes KPI ───────────────────────
        kpi_row = ctk.CTkFrame(self, fg_color="transparent")
        kpi_row.pack(fill="x", padx=20, pady=(0, 8))
        kpi_row.columnconfigure((0, 1, 2, 3), weight=1, uniform="kpi")

        self.kpi_stock    = self._kpi_card(kpi_row, "⛽", "Stock Actuel",      "—",  "#2d7dd2", 0)
        self.kpi_entrees  = self._kpi_card(kpi_row, "📥", "Entrées (mois)",    "—",  "#28a745", 1)
        self.kpi_sorties  = self._kpi_card(kpi_row, "📤", "Sorties (mois)",    "—",  "#dc3545", 2)
        self.kpi_anomalies= self._kpi_card(kpi_row, "🚨", "Anomalies (mois)",  "—",  "#e65100", 3)

        # ── Ligne 2 : graphique + infos engins ────────────────────
        mid = ctk.CTkFrame(self, fg_color="transparent")
        mid.pack(fill="both", expand=True, padx=20, pady=(0, 8))
        mid.columnconfigure(0, weight=3)
        mid.columnconfigure(1, weight=2)
        mid.rowconfigure(0, weight=1)

        # Graphique 12 mois
        graph_card = ctk.CTkFrame(mid, fg_color="white", corner_radius=12)
        graph_card.grid(row=0, column=0, sticky="nsew", padx=(0, 8))

        graph_header = ctk.CTkFrame(graph_card, fg_color="transparent")
        graph_header.pack(fill="x", padx=16, pady=(14, 4))
        ctk.CTkLabel(
            graph_header, text="Évolution du stock — 12 derniers mois",
            font=ctk.CTkFont("Helvetica", 13, "bold"), text_color="#1a3a5c"
        ).pack(side="left")

        # Légende
        leg = ctk.CTkFrame(graph_header, fg_color="transparent")
        leg.pack(side="right")
        for color, label in [("#2d7dd2", "Entrées"), ("#dc3545", "Sorties")]:
            dot = ctk.CTkFrame(leg, fg_color=color, width=12, height=12, corner_radius=3)
            dot.pack(side="left", padx=(6, 2))
            ctk.CTkLabel(leg, text=label,
                         font=ctk.CTkFont("Helvetica", 10),
                         text_color="#555").pack(side="left")

        self.canvas_graph = ctk.CTkCanvas(
            graph_card, bg="white", highlightthickness=0, height=180
        )
        self.canvas_graph.pack(fill="both", expand=True, padx=16, pady=(0, 14))
        self.canvas_graph.bind("<Configure>", lambda e: self._draw_graph())

        # Panneau droit : résumé engins + dernières opérations
        right_panel = ctk.CTkFrame(mid, fg_color="transparent")
        right_panel.grid(row=0, column=1, sticky="nsew")
        right_panel.rowconfigure(0, weight=1)
        right_panel.rowconfigure(1, weight=1)
        right_panel.columnconfigure(0, weight=1)

        # Résumé engins du mois
        engins_card = ctk.CTkFrame(right_panel, fg_color="white", corner_radius=12)
        engins_card.grid(row=0, column=0, sticky="nsew", pady=(0, 8))
        ctk.CTkLabel(
            engins_card, text="Engins — consommation du mois",
            font=ctk.CTkFont("Helvetica", 12, "bold"), text_color="#1a3a5c"
        ).pack(anchor="w", padx=14, pady=(12, 4))
        self.engins_scroll = ctk.CTkScrollableFrame(
            engins_card, fg_color="transparent", height=120
        )
        self.engins_scroll.pack(fill="both", expand=True, padx=8, pady=(0, 8))

        # Dernières opérations stock
        ops_card = ctk.CTkFrame(right_panel, fg_color="white", corner_radius=12)
        ops_card.grid(row=1, column=0, sticky="nsew")
        ctk.CTkLabel(
            ops_card, text="Dernières opérations stock",
            font=ctk.CTkFont("Helvetica", 12, "bold"), text_color="#1a3a5c"
        ).pack(anchor="w", padx=14, pady=(12, 4))
        self.ops_scroll = ctk.CTkScrollableFrame(
            ops_card, fg_color="transparent", height=120
        )
        self.ops_scroll.pack(fill="both", expand=True, padx=8, pady=(0, 8))

        # ── Ligne 3 : anomalies + consommations diverses ──────────
        bot = ctk.CTkFrame(self, fg_color="transparent")
        bot.pack(fill="x", padx=20, pady=(0, 16))
        bot.columnconfigure(0, weight=1)
        bot.columnconfigure(1, weight=1)

        # Anomalies récentes
        anom_card = ctk.CTkFrame(bot, fg_color="white", corner_radius=12)
        anom_card.grid(row=0, column=0, sticky="nsew", padx=(0, 8), ipady=4)

        anom_hdr = ctk.CTkFrame(anom_card, fg_color="transparent")
        anom_hdr.pack(fill="x", padx=14, pady=(10, 4))
        ctk.CTkLabel(
            anom_hdr, text="🚨  Anomalies de consommation",
            font=ctk.CTkFont("Helvetica", 12, "bold"), text_color="#dc3545"
        ).pack(side="left")
        ctk.CTkButton(
            anom_hdr, text="Voir tout →", width=80, height=26,
            fg_color="transparent", hover_color="#f8f9fa",
            text_color="#2d7dd2", font=ctk.CTkFont("Helvetica", 10),
            command=lambda: self.app.show_gestion_engins()
        ).pack(side="right")
        self.anom_scroll = ctk.CTkScrollableFrame(
            anom_card, fg_color="transparent", height=100
        )
        self.anom_scroll.pack(fill="x", padx=8, pady=(0, 8))

        # Consommations diverses récentes
        div_card = ctk.CTkFrame(bot, fg_color="white", corner_radius=12)
        div_card.grid(row=0, column=1, sticky="nsew", ipady=4)

        div_hdr = ctk.CTkFrame(div_card, fg_color="transparent")
        div_hdr.pack(fill="x", padx=14, pady=(10, 4))
        ctk.CTkLabel(
            div_hdr, text="⛽  Consommations diverses récentes",
            font=ctk.CTkFont("Helvetica", 12, "bold"), text_color="#856404"
        ).pack(side="left")
        ctk.CTkButton(
            div_hdr, text="Saisir →", width=70, height=26,
            fg_color="transparent", hover_color="#f8f9fa",
            text_color="#2d7dd2", font=ctk.CTkFont("Helvetica", 10),
            command=lambda: self.app.show_appro_engins()
        ).pack(side="right")
        self.div_scroll = ctk.CTkScrollableFrame(
            div_card, fg_color="transparent", height=100
        )
        self.div_scroll.pack(fill="x", padx=8, pady=(0, 8))

        # ── Actions rapides ───────────────────────────────────────
        actions = ctk.CTkFrame(self, fg_color="transparent")
        actions.pack(fill="x", padx=20, pady=(0, 18))

        btns = [
            ("⛽  Ravitaillement Stock",  "#2d7dd2", "#1a5fa8", self.app.show_ravitaillement),
            ("🚛  Appro. Engins",         "#28a745", "#1e7e34", self.app.show_appro_engins),
            ("📋  Historique",            "#6c757d", "#545b62", self.app.show_historique),
            ("📥  Import Excel",          "#856404", "#6d5204", self.app.show_import_excel),
        ]
        for label, fc, hc, cmd in btns:
            ctk.CTkButton(
                actions, text=label,
                height=40, fg_color=fc, hover_color=hc,
                font=ctk.CTkFont("Helvetica", 12, "bold"),
                command=cmd
            ).pack(side="left", padx=(0, 8))

    # ══════════════════════════════════════════════════════════════
    #  REFRESH
    # ══════════════════════════════════════════════════════════════

    def refresh(self):
        unite = get_parametre("unite") or "L"
        now   = datetime.now()
        self.lbl_date.configure(text=now.strftime("%d/%m/%Y  %H:%M"))

        # ── KPI ───────────────────────────────────────────────────
        stock = get_stock_actuel()
        self.kpi_stock.configure(text=f"{stock:,.1f} {unite}")
        card_stock = self.kpi_stock.master
        if stock < 0:
            card_stock.configure(fg_color="#e65100")
            self.kpi_stock.configure(text=f"{stock:,.1f} {unite}  ⚠️")
        else:
            card_stock.configure(fg_color="#2d7dd2")

        entrees, sorties = get_totaux_mensuels(now.month, now.year)
        self.kpi_entrees.configure(text=f"{entrees:,.1f} {unite}")
        self.kpi_sorties.configure(text=f"{sorties:,.1f} {unite}")

        anomalies = get_anomalies_engins(now.month, now.year)
        nb_anom = len(anomalies)
        self.kpi_anomalies.configure(text=str(nb_anom))
        # Couleur anomalies
        parent = self.kpi_anomalies.master
        parent.configure(fg_color="#b71c1c" if nb_anom > 0 else "#e65100")

        # ── Alerte stock ──────────────────────────────────────────
        if stock < 0:
            self.alerte_frame.configure(fg_color="#ffe0b2")
            self.lbl_alerte.configure(
                text=f"⚠️  Stock négatif : {stock:,.1f} {unite} — débit fournisseur en attente"
                     f" de facturation. Enregistrez l'entrée stock dès réception de la facture.",
                text_color="#e65100"
            )
            self.alerte_frame.pack(fill="x", padx=20, pady=(0, 8))
        else:
            alerte = verifier_alerte_stock(stock)
            if alerte["active"]:
                self.alerte_frame.configure(fg_color="#fff3cd")
                self.lbl_alerte.configure(text=alerte["message"], text_color="#856404")
                self.alerte_frame.pack(fill="x", padx=20, pady=(0, 8))
            else:
                self.alerte_frame.pack_forget()

        # ── Graphique ─────────────────────────────────────────────
        self._draw_graph()

        # ── Résumé engins du mois ─────────────────────────────────
        self._refresh_engins(now.month, now.year, unite)

        # ── Dernières opérations stock ────────────────────────────
        self._refresh_ops(unite)

        # ── Anomalies ─────────────────────────────────────────────
        self._refresh_anomalies(anomalies)

        # ── Consommations diverses ────────────────────────────────
        self._refresh_diverses()

    # ══════════════════════════════════════════════════════════════
    #  SECTIONS
    # ══════════════════════════════════════════════════════════════

    def _refresh_engins(self, mois, annee, unite):
        for w in self.engins_scroll.winfo_children():
            w.destroy()

        stats = get_stats_engins_mois(mois, annee)
        if not stats:
            ctk.CTkLabel(
                self.engins_scroll,
                text="Aucune donnée engin ce mois.",
                text_color="#aaa", font=ctk.CTkFont("Helvetica", 11)
            ).pack(pady=8)
            return

        # Trier par total litres décroissant
        stats = sorted(stats, key=lambda x: x["total_litres"] or 0, reverse=True)

        for i, s in enumerate(stats[:12]):
            bg = "#f8f9fa" if i % 2 == 0 else "white"
            row = ctk.CTkFrame(self.engins_scroll, fg_color=bg, corner_radius=4)
            row.pack(fill="x", pady=1)
            row.columnconfigure(1, weight=1)

            icone = ICONES_ENGINS.get(s["type_engin"], "⚙")
            ctk.CTkLabel(
                row, text=f"{icone} {s['id_engin']}",
                font=ctk.CTkFont("Helvetica", 11, "bold"),
                text_color="#1a3a5c", width=90, anchor="w"
            ).grid(row=0, column=0, padx=(8, 4), pady=4, sticky="w")

            ctk.CTkLabel(
                row, text=f"{s['total_litres']:.0f} {unite}",
                font=ctk.CTkFont("Helvetica", 11),
                text_color="#333"
            ).grid(row=0, column=1, padx=4, pady=4)

            nb_anom = s.get("nb_anomalies", 0)
            anom_txt = f"🚨 {nb_anom}" if nb_anom else f"✅ {s['nb_pleins']} plein(s)"
            anom_col = "#dc3545" if nb_anom else "#28a745"
            ctk.CTkLabel(
                row, text=anom_txt,
                font=ctk.CTkFont("Helvetica", 10),
                text_color=anom_col, width=80, anchor="e"
            ).grid(row=0, column=2, padx=(4, 8), pady=4, sticky="e")

    def _refresh_ops(self, unite):
        for w in self.ops_scroll.winfo_children():
            w.destroy()

        ops = get_all_operations()[:10]
        if not ops:
            ctk.CTkLabel(
                self.ops_scroll, text="Aucune opération.",
                text_color="#aaa", font=ctk.CTkFont("Helvetica", 11)
            ).pack(pady=8)
            return

        for i, op in enumerate(ops):
            bg = "#f8f9fa" if i % 2 == 0 else "white"
            is_entree = op["type"] == "entree"
            row = ctk.CTkFrame(self.ops_scroll, fg_color=bg, corner_radius=4)
            row.pack(fill="x", pady=1)
            row.columnconfigure(1, weight=1)

            signe = "↑" if is_entree else "↓"
            col   = "#28a745" if is_entree else "#dc3545"
            ctk.CTkLabel(
                row, text=f"{signe} {op['date']}",
                font=ctk.CTkFont("Helvetica", 10),
                text_color=col, width=100, anchor="w"
            ).grid(row=0, column=0, padx=(8, 4), pady=3, sticky="w")

            desc = op.get("description") or ""
            ctk.CTkLabel(
                row, text=desc[:30] + ("…" if len(desc) > 30 else ""),
                font=ctk.CTkFont("Helvetica", 10),
                text_color="#555", anchor="w"
            ).grid(row=0, column=1, padx=4, pady=3, sticky="ew")

            ctk.CTkLabel(
                row, text=f"{op['quantite']:.0f} {unite}",
                font=ctk.CTkFont("Helvetica", 10, "bold"),
                text_color=col, width=70, anchor="e"
            ).grid(row=0, column=2, padx=(4, 8), pady=3, sticky="e")

    def _refresh_anomalies(self, anomalies):
        for w in self.anom_scroll.winfo_children():
            w.destroy()

        if not anomalies:
            ctk.CTkLabel(
                self.anom_scroll,
                text="✅  Aucune anomalie ce mois — consommation normale.",
                text_color="#28a745", font=ctk.CTkFont("Helvetica", 11)
            ).pack(pady=8)
            return

        for i, a in enumerate(anomalies[:8]):
            bg = "#fff8f8" if i % 2 == 0 else "white"
            row = ctk.CTkFrame(self.anom_scroll, fg_color=bg, corner_radius=4)
            row.pack(fill="x", pady=1)
            row.columnconfigure(1, weight=1)

            ctk.CTkLabel(
                row, text=f"🚨 {a['id_engin']}",
                font=ctk.CTkFont("Helvetica", 11, "bold"),
                text_color="#dc3545", width=80, anchor="w"
            ).grid(row=0, column=0, padx=(8, 4), pady=4, sticky="w")

            taux_str = f"{a['taux_reel']:.2f}" if a.get("taux_reel") else "—"
            norme_str = f"{a['norme_ref']:.1f}" if a.get("norme_ref") else "—"
            ctk.CTkLabel(
                row, text=f"{a['date']}  |  taux {taux_str} vs norme {norme_str}",
                font=ctk.CTkFont("Helvetica", 10),
                text_color="#555", anchor="w"
            ).grid(row=0, column=1, padx=4, pady=4, sticky="ew")

            comment = a.get("commentaire") or ""
            if comment:
                ctk.CTkLabel(
                    row, text=comment[:25],
                    font=ctk.CTkFont("Helvetica", 9),
                    text_color="#888", width=100, anchor="e"
                ).grid(row=0, column=2, padx=(4, 8), pady=4, sticky="e")

    def _refresh_diverses(self):
        for w in self.div_scroll.winfo_children():
            w.destroy()

        ops = get_consommations_diverses()[:8]
        if not ops:
            ctk.CTkLabel(
                self.div_scroll, text="Aucune consommation diverse enregistrée.",
                text_color="#aaa", font=ctk.CTkFont("Helvetica", 11)
            ).pack(pady=8)
            return

        unite = get_parametre("unite") or "L"
        for i, op in enumerate(ops):
            bg = "#fffcf0" if i % 2 == 0 else "white"
            row = ctk.CTkFrame(self.div_scroll, fg_color=bg, corner_radius=4)
            row.pack(fill="x", pady=1)
            row.columnconfigure(1, weight=1)

            ctk.CTkLabel(
                row, text=op["date"],
                font=ctk.CTkFont("Helvetica", 10),
                text_color="#856404", width=80, anchor="w"
            ).grid(row=0, column=0, padx=(8, 4), pady=3, sticky="w")

            cat = op["categorie"][:28]
            ctk.CTkLabel(
                row, text=cat,
                font=ctk.CTkFont("Helvetica", 10),
                text_color="#555", anchor="w"
            ).grid(row=0, column=1, padx=4, pady=3, sticky="ew")

            ctk.CTkLabel(
                row, text=f"{op['quantite']:.0f} {unite}",
                font=ctk.CTkFont("Helvetica", 10, "bold"),
                text_color="#856404", width=60, anchor="e"
            ).grid(row=0, column=2, padx=(4, 8), pady=3, sticky="e")

    # ══════════════════════════════════════════════════════════════
    #  GRAPHIQUE
    # ══════════════════════════════════════════════════════════════

    def _draw_graph(self):
        c = self.canvas_graph
        c.delete("all")
        w = c.winfo_width()
        h = c.winfo_height()
        if w < 50 or h < 30:
            return

        stats = get_stats_12_mois()
        if not stats:
            c.create_text(w // 2, h // 2, text="Pas encore de données",
                          fill="#bbb", font=("Helvetica", 12))
            return

        pad_l, pad_r, pad_t, pad_b = 54, 16, 16, 36
        max_val = max(
            max((s["entrees"] for s in stats), default=0),
            max((s["sorties"] for s in stats), default=0),
            1
        )
        n = len(stats)
        bar_area_w = w - pad_l - pad_r
        group_w    = bar_area_w / n
        bar_w      = max(5, group_w * 0.32)

        def yx(val):
            return pad_t + (h - pad_t - pad_b) * (1 - val / max_val)

        # Grille horizontale
        for i in range(5):
            y   = pad_t + (h - pad_t - pad_b) * i / 4
            val = max_val * (1 - i / 4)
            c.create_line(pad_l, y, w - pad_r, y, fill="#f0f0f0", dash=(3, 3))
            c.create_text(pad_l - 6, y, text=f"{val:,.0f}",
                          anchor="e", fill="#aaa", font=("Helvetica", 8))

        # Barres
        for i, stat in enumerate(stats):
            x_center = pad_l + (i + 0.5) * group_w

            # Entrées
            y_e = yx(stat["entrees"])
            y_b = h - pad_b
            c.create_rectangle(
                x_center - bar_w - 1, y_e,
                x_center - 1,         y_b,
                fill="#2d7dd2", outline=""
            )

            # Sorties
            y_s = yx(stat["sorties"])
            c.create_rectangle(
                x_center + 1,         y_s,
                x_center + bar_w + 1, y_b,
                fill="#dc3545", outline=""
            )

            # Mois label
            mois_label = stat["mois"][5:]   # "MM"
            mois_noms  = ["", "Jan", "Fév", "Mar", "Avr", "Mai", "Jun",
                          "Jul", "Aoû", "Sep", "Oct", "Nov", "Déc"]
            try:
                label = mois_noms[int(mois_label)]
            except Exception:
                label = mois_label

            c.create_text(
                x_center, h - pad_b + 14,
                text=label, fill="#888", font=("Helvetica", 8)
            )

        # Axe X
        c.create_line(pad_l, h - pad_b, w - pad_r, h - pad_b, fill="#ddd")

    # ══════════════════════════════════════════════════════════════
    #  HELPER : CARTE KPI
    # ══════════════════════════════════════════════════════════════

    def _kpi_card(self, parent, icon, label, value, color, col):
        card = ctk.CTkFrame(parent, fg_color=color, corner_radius=14)
        card.grid(row=0, column=col, padx=6, pady=6, sticky="ew", ipady=8)

        ctk.CTkLabel(
            card, text=icon,
            font=("Segoe UI Emoji", 26),
            text_color="white"
        ).pack(pady=(14, 2))

        lbl_val = ctk.CTkLabel(
            card, text=value,
            font=ctk.CTkFont("Helvetica", 20, "bold"),
            text_color="white"
        )
        lbl_val.pack()

        ctk.CTkLabel(
            card, text=label,
            font=ctk.CTkFont("Helvetica", 10),
            text_color="#ffffffcc"
        ).pack(pady=(2, 14))

        return lbl_val
