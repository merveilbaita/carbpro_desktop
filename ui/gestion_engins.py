import customtkinter as ctk
from datetime import datetime
import tkinter.messagebox as mb
from database.db_manager import (
    get_all_engins, add_engin, toggle_engin_actif, delete_engin,
    get_anomalies_engins, get_stats_engins_mois,
    get_rav_engins, LABELS_TYPES, NORMES_CONSOMMATION,
    update_norme_engin, get_norme_engin, TYPES_ENGINS
)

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
}


class GestionEngins(ctk.CTkFrame):
    def __init__(self, master, app, user_role="consultation"):
        super().__init__(master, fg_color="transparent")
        self.app = app
        self.user_role = user_role
        self._build()

    def _build(self):
        # En-tête avec onglets
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=20, pady=(20, 0))

        ctk.CTkLabel(
            header, text="Gestion des Engins",
            font=ctk.CTkFont("Helvetica", 24, "bold"),
            text_color="#1a3a5c"
        ).pack(side="left")

        ctk.CTkButton(
            header, text="← Tableau de Bord",
            fg_color="#6c757d", hover_color="#545b62",
            width=150, height=34,
            command=lambda: self.app.show_dashboard()
        ).pack(side="right")

        # Onglets
        tab_frame = ctk.CTkFrame(self, fg_color="transparent")
        tab_frame.pack(fill="x", padx=20, pady=(10, 0))

        self._active_tab = "engins"
        self.tab_btns = {}
        tabs = [
            ("engins", "🚛 Liste des Engins"),
            ("anomalies", "🚨 Anomalies"),
            ("stats", "📊 Statistiques Mensuelles"),
            ("normes", "⚙ Normes de Consommation"),
        ]
        for key, label in tabs:
            btn = ctk.CTkButton(
                tab_frame, text=label,
                height=36,
                fg_color="#1a3a5c" if key == self._active_tab else "#e9ecef",
                hover_color="#2d5a7a",
                text_color="white" if key == self._active_tab else "#333",
                font=ctk.CTkFont("Helvetica", 12),
                command=lambda k=key: self._switch_tab(k)
            )
            btn.pack(side="left", padx=(0, 4))
            self.tab_btns[key] = btn

        # Zone de contenu
        self.tab_content = ctk.CTkFrame(self, fg_color="transparent")
        self.tab_content.pack(fill="both", expand=True, padx=20, pady=10)

        self._show_engins()

    def _switch_tab(self, key):
        self._active_tab = key
        for k, btn in self.tab_btns.items():
            btn.configure(
                fg_color="#1a3a5c" if k == key else "#e9ecef",
                text_color="white" if k == key else "#333"
            )
        for w in self.tab_content.winfo_children():
            w.destroy()
        if key == "engins":
            self._show_engins()
        elif key == "anomalies":
            self._show_anomalies()
        elif key == "stats":
            self._show_stats()
        elif key == "normes":
            self._show_normes()

    # ── Onglet 1 : Liste des engins ──────────────────────────────
    def _show_engins(self):
        content = self.tab_content

        if self.user_role in ("administrateur", "operateur"):
            # Formulaire ajout
            add_card = ctk.CTkFrame(content, fg_color="white", corner_radius=10)
            add_card.pack(fill="x", pady=(0, 10))

            ctk.CTkLabel(add_card, text="Ajouter un engin",
                         font=ctk.CTkFont("Helvetica", 13, "bold"),
                         text_color="#1a3a5c").pack(anchor="w", padx=16, pady=(12, 4))

            form = ctk.CTkFrame(add_card, fg_color="transparent")
            form.pack(fill="x", padx=16, pady=(0, 12))
            form.columnconfigure((0, 1, 2, 3), weight=1)

            ctk.CTkLabel(form, text="ID (ex: MG13)", anchor="w").grid(row=0, column=0, sticky="w")
            self.e_id = ctk.CTkEntry(form, height=36)
            self.e_id.grid(row=1, column=0, sticky="ew", padx=(0, 6), pady=(2, 0))

            ctk.CTkLabel(form, text="Type", anchor="w").grid(row=0, column=1, sticky="w")
            self.type_add_var = ctk.StringVar(value=TYPES_ENGINS[0])
            ctk.CTkComboBox(
                form,
                values=[LABELS_TYPES.get(t, t) for t in TYPES_ENGINS],
                height=36,
                command=lambda v: self.type_add_var.set(
                    TYPES_ENGINS[[LABELS_TYPES.get(t, t) for t in TYPES_ENGINS].index(v)]
                )
            ).grid(row=1, column=1, sticky="ew", padx=(0, 6), pady=(2, 0))

            ctk.CTkLabel(form, text="Description", anchor="w").grid(row=0, column=2, sticky="w")
            self.e_desc_engin = ctk.CTkEntry(form, height=36)
            self.e_desc_engin.grid(row=1, column=2, sticky="ew", padx=(0, 6), pady=(2, 0))

            self.lbl_add_msg = ctk.CTkLabel(add_card, text="", text_color="#28a745")
            self.lbl_add_msg.pack()

            ctk.CTkButton(
                form, text="➕ Ajouter",
                height=36, fg_color="#28a745", hover_color="#1e7e34",
                command=self._add_engin
            ).grid(row=1, column=3, sticky="ew", pady=(2, 0))

        # Liste
        list_card = ctk.CTkFrame(content, fg_color="white", corner_radius=10)
        list_card.pack(fill="both", expand=True)

        ctk.CTkLabel(list_card, text="Parc d'engins",
                     font=ctk.CTkFont("Helvetica", 13, "bold"),
                     text_color="#1a3a5c").pack(anchor="w", padx=16, pady=(12, 4))

        scroll = ctk.CTkScrollableFrame(list_card, fg_color="transparent")
        scroll.pack(fill="both", expand=True, padx=10, pady=(0, 10))

        engins = get_all_engins(actif_only=False)
        if not engins:
            ctk.CTkLabel(scroll, text="Aucun engin enregistré.", text_color="#aaa").pack(pady=20)
            return

        # En-têtes
        hdr = ctk.CTkFrame(scroll, fg_color="#1a3a5c", corner_radius=6)
        hdr.pack(fill="x", pady=(0, 2))
        hdr.columnconfigure((0, 1, 2, 3, 4), weight=1)
        for i, h in enumerate(["ID", "Type", "Description", "Statut", "Actions"]):
            ctk.CTkLabel(hdr, text=h, font=ctk.CTkFont("Helvetica", 11, "bold"),
                         text_color="white").grid(row=0, column=i, padx=8, pady=6)

        for i, e in enumerate(engins):
            bg = "#f8faff" if i % 2 == 0 else "white"
            row = ctk.CTkFrame(scroll, fg_color=bg, corner_radius=4)
            row.pack(fill="x", pady=1)
            row.columnconfigure((0, 1, 2, 3, 4), weight=1)

            icon = ICONES_ENGINS.get(e["type_engin"], "⚙")
            actif_label = "✅ Actif" if e["actif"] else "❌ Inactif"
            actif_color = "#28a745" if e["actif"] else "#dc3545"

            for j, (val, col) in enumerate([
                (f"{icon}  {e['id_engin']}", "#1a3a5c"),
                (LABELS_TYPES.get(e["type_engin"], e["type_engin"]), "#333"),
                (e.get("description", "—"), "#666"),
                (actif_label, actif_color),
            ]):
                ctk.CTkLabel(row, text=val,
                             font=ctk.CTkFont("Helvetica", 11, "bold" if j in (0, 3) else "normal"),
                             text_color=col).grid(row=0, column=j, padx=8, pady=6)

            if self.user_role == "administrateur":
                acts = ctk.CTkFrame(row, fg_color="transparent")
                acts.grid(row=0, column=4, padx=6, pady=4)

                toggle_text  = "🔴 Désactiver" if e["actif"] else "✅ Réactiver"
                toggle_color = "#6c757d" if e["actif"] else "#28a745"
                ctk.CTkButton(
                    acts, text=toggle_text,
                    width=105, height=28,
                    fg_color=toggle_color, hover_color="#555",
                    font=ctk.CTkFont("Helvetica", 10),
                    command=lambda eid=e["id_engin"]: self._toggle(eid)
                ).pack(side="left", padx=(0, 4))

                ctk.CTkButton(
                    acts, text="🗑 Supprimer",
                    width=95, height=28,
                    fg_color="#dc3545", hover_color="#b02a37",
                    font=ctk.CTkFont("Helvetica", 10),
                    command=lambda eid=e["id_engin"]: self._delete_engin(eid)
                ).pack(side="left")

    def _add_engin(self):
        id_val = self.e_id.get().strip().upper()
        type_val = self.type_add_var.get()
        desc = self.e_desc_engin.get().strip()
        if not id_val:
            self.lbl_add_msg.configure(text="ID obligatoire.", text_color="#dc3545")
            return
        if add_engin(id_val, type_val, desc):
            self.lbl_add_msg.configure(text=f"✓ Engin {id_val} ajouté.", text_color="#28a745")
            self.e_id.delete(0, "end")
            self.e_desc_engin.delete(0, "end")
            for w in self.tab_content.winfo_children():
                w.destroy()
            self._show_engins()
        else:
            self.lbl_add_msg.configure(text=f"ID '{id_val}' déjà existant.", text_color="#dc3545")

    def _toggle(self, id_engin):
        toggle_engin_actif(id_engin)
        for w in self.tab_content.winfo_children():
            w.destroy()
        self._show_engins()

    def _delete_engin(self, id_engin):
        # Compter les ravitaillements liés pour avertir l'utilisateur
        from database.db_manager import get_rav_engins
        nb_ravs = len(get_rav_engins(id_engin=id_engin))
        msg = (
            f"Supprimer définitivement l'engin  « {id_engin} » ?\n\n"
            f"⚠️  Cela supprimera également :\n"
            f"  • {nb_ravs} ravitaillement(s) associé(s)\n"
            f"  • Les sorties stock correspondantes\n"
            f"  • Les statistiques mensuelles de cet engin\n\n"
            f"Cette action est IRRÉVERSIBLE."
        )
        if not mb.askyesno("Confirmer la suppression", msg):
            return
        delete_engin(id_engin)
        for w in self.tab_content.winfo_children():
            w.destroy()
        self._show_engins()
        mb.showinfo("Supprimé", f"Engin {id_engin} et son historique ont été supprimés.")

    # ── Onglet 2 : Anomalies ─────────────────────────────────────
    def _show_anomalies(self):
        content = self.tab_content

        filter_frame = ctk.CTkFrame(content, fg_color="white", corner_radius=10)
        filter_frame.pack(fill="x", pady=(0, 8))

        inner = ctk.CTkFrame(filter_frame, fg_color="transparent")
        inner.pack(fill="x", padx=16, pady=10)

        ctk.CTkLabel(inner, text="Mois :", font=ctk.CTkFont("Helvetica", 12)).pack(side="left")
        mois_list = ["Tous"] + [f"{i:02d}" for i in range(1, 13)]
        self.ano_mois = ctk.StringVar(value=f"{datetime.now().month:02d}")
        ctk.CTkComboBox(inner, values=mois_list, variable=self.ano_mois, width=80,
                        command=lambda v: self._refresh_anomalies(scroll)
                        ).pack(side="left", padx=4)

        annees = [str(y) for y in range(datetime.now().year - 2, datetime.now().year + 1)]
        annees.reverse()
        self.ano_annee = ctk.StringVar(value=str(datetime.now().year))
        ctk.CTkComboBox(inner, values=annees, variable=self.ano_annee, width=90,
                        command=lambda v: self._refresh_anomalies(scroll)
                        ).pack(side="left", padx=4)

        self.lbl_nb_anomalies = ctk.CTkLabel(
            inner, text="",
            font=ctk.CTkFont("Helvetica", 12, "bold"),
            text_color="#dc3545"
        )
        self.lbl_nb_anomalies.pack(side="right")

        # Tableau anomalies
        ano_card = ctk.CTkFrame(content, fg_color="white", corner_radius=10)
        ano_card.pack(fill="both", expand=True)

        scroll = ctk.CTkScrollableFrame(ano_card, fg_color="transparent")
        scroll.pack(fill="both", expand=True, padx=10, pady=10)

        self._refresh_anomalies(scroll)

    def _refresh_anomalies(self, scroll):
        for w in scroll.winfo_children():
            w.destroy()

        mois = self.ano_mois.get()
        annee = self.ano_annee.get()
        m = None if mois == "Tous" else mois
        a = None if mois == "Tous" else annee

        anomalies = get_rav_engins(statut="anomalie", mois=m, annee=a)
        self.lbl_nb_anomalies.configure(
            text=f"{len(anomalies)} anomalie(s) trouvée(s)"
        )

        if not anomalies:
            ctk.CTkLabel(scroll, text="✅ Aucune anomalie sur cette période.",
                         text_color="#28a745",
                         font=ctk.CTkFont("Helvetica", 13)).pack(pady=30)
            return

        # En-têtes
        hdr = ctk.CTkFrame(scroll, fg_color="#dc3545", corner_radius=6)
        hdr.pack(fill="x", pady=(0, 2))
        for i, h in enumerate(["Date", "Engin", "Type", "Δ Index", "Q (L)", "Taux réel", "Norme", "Commentaire"]):
            ctk.CTkLabel(hdr, text=h, font=ctk.CTkFont("Helvetica", 10, "bold"),
                         text_color="white").grid(row=0, column=i, padx=6, pady=5, sticky="w")
        hdr.columnconfigure(list(range(8)), weight=1)

        for i, op in enumerate(anomalies):
            bg = "#fff5f5" if i % 2 == 0 else "white"
            row = ctk.CTkFrame(scroll, fg_color=bg, corner_radius=4)
            row.pack(fill="x", pady=1)
            row.columnconfigure(list(range(8)), weight=1)

            unite = NORMES_CONSOMMATION.get(op["type_engin"], {}).get("unite_index", "h")
            unite_taux = "km/L" if op["type_engin"] == "camion_benne" else "L/h"
            taux_str = f"{op['taux_reel']:.2f} {unite_taux}" if op.get("taux_reel") else "—"
            norme_str = f"{op['norme_ref']:.1f} {unite_taux}" if op.get("norme_ref") else "—"

            vals = [
                op["date"], op["id_engin"],
                LABELS_TYPES.get(op["type_engin"], op["type_engin"]),
                f"{op['difference_index']:.1f} {unite}",
                f"{op['qte_donnee']:.0f} L",
                taux_str, norme_str,
                (op.get("commentaire") or "—")[:40]
            ]
            for j, v in enumerate(vals):
                col = "#dc3545" if j in (5, 6) else "#333"
                ctk.CTkLabel(row, text=v,
                             font=ctk.CTkFont("Helvetica", 10),
                             text_color=col, anchor="w"
                             ).grid(row=0, column=j, padx=6, pady=5, sticky="w")

    # ── Onglet 3 : Stats mensuelles ──────────────────────────────
    def _show_stats(self):
        content = self.tab_content

        filter_f = ctk.CTkFrame(content, fg_color="white", corner_radius=10)
        filter_f.pack(fill="x", pady=(0, 8))
        inner = ctk.CTkFrame(filter_f, fg_color="transparent")
        inner.pack(fill="x", padx=16, pady=10)

        ctk.CTkLabel(inner, text="Mois :").pack(side="left")
        self.st_mois = ctk.StringVar(value=f"{datetime.now().month:02d}")
        ctk.CTkComboBox(inner, values=[f"{i:02d}" for i in range(1, 13)],
                        variable=self.st_mois, width=80).pack(side="left", padx=4)
        annees = [str(y) for y in range(datetime.now().year - 2, datetime.now().year + 1)]
        annees.reverse()
        self.st_annee = ctk.StringVar(value=str(datetime.now().year))
        ctk.CTkComboBox(inner, values=annees, variable=self.st_annee, width=90).pack(side="left", padx=4)

        ctk.CTkButton(inner, text="Actualiser", height=34,
                      fg_color="#2d7dd2", hover_color="#1a5fa8",
                      command=self._do_refresh_stats
                      ).pack(side="left", padx=8)

        # Canvas graphique
        graph_card = ctk.CTkFrame(content, fg_color="white", corner_radius=10)
        graph_card.pack(fill="x", pady=(0, 8))
        ctk.CTkLabel(graph_card, text="Litres consommés par engin",
                     font=ctk.CTkFont("Helvetica", 13, "bold"),
                     text_color="#1a3a5c").pack(anchor="w", padx=16, pady=(12, 4))
        self.canvas_stats = ctk.CTkCanvas(graph_card, bg="white",
                                           highlightthickness=0, height=160)
        self.canvas_stats.pack(fill="x", padx=16, pady=(0, 12))

        # Tableau détaillé
        stats_card = ctk.CTkFrame(content, fg_color="white", corner_radius=10)
        stats_card.pack(fill="both", expand=True)

        self.stats_scroll = ctk.CTkScrollableFrame(stats_card, fg_color="transparent")
        self.stats_scroll.pack(fill="both", expand=True, padx=10, pady=10)

        self._refresh_stats(self.stats_scroll)

    def _do_refresh_stats(self):
        if hasattr(self, "stats_scroll"):
            self._refresh_stats(self.stats_scroll)

    def _refresh_stats(self, scroll):
        for w in scroll.winfo_children():
            w.destroy()

        mois = self.st_mois.get()
        annee = self.st_annee.get()
        stats = get_stats_engins_mois(mois, annee)

        # Graphique barres
        self.canvas_stats.delete("all")
        if stats:
            self._draw_stats_chart(stats)

        if not stats:
            ctk.CTkLabel(scroll, text="Aucune donnée ce mois.", text_color="#aaa").pack(pady=20)
            return

        # En-têtes
        hdr = ctk.CTkFrame(scroll, fg_color="#1a3a5c", corner_radius=6)
        hdr.pack(fill="x", pady=(0, 2))
        hdr.columnconfigure(list(range(6)), weight=1)
        for j, h in enumerate(["Engin", "Type", "Nb Pleins", "Total (L)", "Total Index", "Anomalies"]):
            ctk.CTkLabel(hdr, text=h, font=ctk.CTkFont("Helvetica", 10, "bold"),
                         text_color="white").grid(row=0, column=j, padx=8, pady=6)

        for i, s in enumerate(stats):
            bg = "#f8faff" if i % 2 == 0 else "white"
            row = ctk.CTkFrame(scroll, fg_color=bg, corner_radius=4)
            row.pack(fill="x", pady=1)
            row.columnconfigure(list(range(6)), weight=1)

            unite = NORMES_CONSOMMATION.get(s["type_engin"], {}).get("unite_index", "h")
            icon = ICONES_ENGINS.get(s["type_engin"], "⚙")
            ano_col = "#dc3545" if s["nb_anomalies"] > 0 else "#28a745"

            vals = [
                f"{icon}  {s['id_engin']}",
                LABELS_TYPES.get(s["type_engin"], s["type_engin"]),
                str(s["nb_pleins"]),
                f"{s['total_litres']:.1f} L",
                f"{s['total_index']:.1f} {unite}",
                str(s["nb_anomalies"]),
            ]
            for j, v in enumerate(vals):
                col = ano_col if j == 5 else ("#1a3a5c" if j == 0 else "#333")
                ctk.CTkLabel(row, text=v,
                             font=ctk.CTkFont("Helvetica", 11, "bold" if j in (0, 5) else "normal"),
                             text_color=col).grid(row=0, column=j, padx=8, pady=6)

    def _draw_stats_chart(self, stats):
        c = self.canvas_stats
        c.update_idletasks()
        w = c.winfo_width() or 600
        h = 160
        pad_l, pad_r, pad_t, pad_b = 50, 20, 10, 35

        max_val = max((s["total_litres"] for s in stats), default=1)
        n = len(stats)
        bar_area = w - pad_l - pad_r
        bw = max(20, (bar_area / n) * 0.55)

        for i, s in enumerate(stats):
            x_c = pad_l + (i + 0.5) * (bar_area / n)
            bar_h = (h - pad_t - pad_b) * (s["total_litres"] / max_val)
            color = "#dc3545" if s["nb_anomalies"] > 0 else "#2d7dd2"
            c.create_rectangle(x_c - bw/2, h - pad_b - bar_h,
                                x_c + bw/2, h - pad_b,
                                fill=color, outline="")
            c.create_text(x_c, h - pad_b + 6, text=s["id_engin"],
                          fill="#333", font=("Helvetica", 8), anchor="n")
            c.create_text(x_c, h - pad_b - bar_h - 5,
                          text=f"{s['total_litres']:.0f}L",
                          fill="#333", font=("Helvetica", 8))

    # ── Onglet 4 : Normes de consommation ───────────────────────
    def _show_normes(self):
        if self.user_role != "administrateur":
            ctk.CTkLabel(
                self.tab_content,
                text="Accès réservé à l'administrateur.",
                text_color="#dc3545"
            ).pack(pady=30)
            return

        content = self.tab_content

        card = ctk.CTkFrame(content, fg_color="white", corner_radius=10)
        card.pack(fill="x", pady=(0, 10))

        ctk.CTkLabel(card, text="Modifier les normes de consommation",
                     font=ctk.CTkFont("Helvetica", 13, "bold"),
                     text_color="#1a3a5c").pack(anchor="w", padx=16, pady=(12, 4))

        ctk.CTkLabel(
            card,
            text="Camion Benne : km/L (ex: 2.0)\nAutres engins : L/h (ex: 14.0)",
            font=ctk.CTkFont("Helvetica", 10),
            text_color="#666"
        ).pack(anchor="w", padx=16, pady=(0, 8))

        self.norme_entries = {}
        for t in TYPES_ENGINS:
            row = ctk.CTkFrame(card, fg_color="#f8f9fa", corner_radius=6)
            row.pack(fill="x", padx=16, pady=2)
            row.columnconfigure((0, 1, 2, 3), weight=1)

            icon = ICONES_ENGINS.get(t, "⚙")
            unite_taux = "km/L" if t == "camion_benne" else "L/h"
            cfg = get_norme_engin(t)

            ctk.CTkLabel(row, text=f"{icon}  {LABELS_TYPES.get(t, t)}",
                         font=ctk.CTkFont("Helvetica", 12, "bold"),
                         text_color="#1a3a5c").grid(row=0, column=0, padx=10, pady=8, sticky="w")

            ctk.CTkLabel(row, text=f"Norme ({unite_taux})",
                         text_color="#555").grid(row=0, column=1, padx=4, sticky="e")

            e_norme = ctk.CTkEntry(row, width=80, height=32)
            e_norme.insert(0, str(cfg["norme"]))
            e_norme.grid(row=0, column=2, padx=4)

            ctk.CTkLabel(row, text="Tolérance %",
                         text_color="#555").grid(row=0, column=3, padx=(20, 4), sticky="e")
            e_tol = ctk.CTkEntry(row, width=60, height=32)
            e_tol.insert(0, str(cfg.get("tolerance_pct", 10)))
            e_tol.grid(row=0, column=4, padx=(0, 10))

            self.norme_entries[t] = (e_norme, e_tol)

        self.lbl_norme_msg = ctk.CTkLabel(card, text="", text_color="#28a745")
        self.lbl_norme_msg.pack(pady=4)

        ctk.CTkButton(
            card, text="💾 Sauvegarder les normes",
            height=40, fg_color="#2d7dd2", hover_color="#1a5fa8",
            command=self._save_normes
        ).pack(anchor="w", padx=16, pady=(0, 16))

    def _save_normes(self):
        errors = []
        for t, (e_n, e_t) in self.norme_entries.items():
            try:
                norme = float(e_n.get().replace(",", "."))
                tol = float(e_t.get().replace(",", "."))
                cfg = get_norme_engin(t)
                min_km = cfg.get("min_km_L")
                update_norme_engin(t, norme, tol, min_km)
            except ValueError:
                errors.append(LABELS_TYPES.get(t, t))
        if errors:
            self.lbl_norme_msg.configure(
                text=f"Valeurs invalides : {', '.join(errors)}", text_color="#dc3545")
        else:
            self.lbl_norme_msg.configure(text="✅ Normes sauvegardées.", text_color="#28a745")
