import customtkinter as ctk
import tkinter.filedialog as fd
import tkinter.messagebox as mb
import threading
from services.import_service import analyser_fichier, importer_donnees


class ImportExcel(ctk.CTkFrame):
    def __init__(self, master, app, user=None):
        super().__init__(master, fg_color="transparent")
        self.app = app
        self.user = user or {}
        self._filepath = None
        self._analyse = None
        self._build()

    def _build(self):
        # En-tête
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=20, pady=(20, 0))

        ctk.CTkLabel(
            header, text="Import depuis Excel",
            font=ctk.CTkFont("Helvetica", 24, "bold"),
            text_color="#1a3a5c"
        ).pack(side="left")

        ctk.CTkButton(
            header, text="← Tableau de Bord",
            fg_color="#6c757d", hover_color="#545b62",
            width=150, height=34,
            command=lambda: self.app.show_dashboard()
        ).pack(side="right")

        # Étape 1 : sélection fichier
        step1 = ctk.CTkFrame(self, fg_color="white", corner_radius=12)
        step1.pack(fill="x", padx=20, pady=(14, 0))

        ctk.CTkLabel(
            step1, text="① Sélectionner le fichier Excel",
            font=ctk.CTkFont("Helvetica", 13, "bold"), text_color="#1a3a5c"
        ).pack(anchor="w", padx=16, pady=(12, 4))

        row_file = ctk.CTkFrame(step1, fg_color="transparent")
        row_file.pack(fill="x", padx=16, pady=(0, 12))

        self.lbl_filepath = ctk.CTkLabel(
            row_file, text="Aucun fichier sélectionné",
            font=ctk.CTkFont("Helvetica", 11), text_color="#888"
        )
        self.lbl_filepath.pack(side="left", fill="x", expand=True)

        ctk.CTkButton(
            row_file, text="📂  Parcourir…",
            width=140, height=36,
            fg_color="#2d7dd2", hover_color="#1a5fa8",
            command=self._browse
        ).pack(side="right")

        # Étape 2 : options
        step2 = ctk.CTkFrame(self, fg_color="white", corner_radius=12)
        step2.pack(fill="x", padx=20, pady=(10, 0))

        ctk.CTkLabel(
            step2, text="② Options d'import",
            font=ctk.CTkFont("Helvetica", 13, "bold"), text_color="#1a3a5c"
        ).pack(anchor="w", padx=16, pady=(12, 6))

        opts = ctk.CTkFrame(step2, fg_color="transparent")
        opts.pack(fill="x", padx=16, pady=(0, 12))

        self.var_stock  = ctk.BooleanVar(value=True)
        self.var_engins = ctk.BooleanVar(value=True)
        self.var_div    = ctk.BooleanVar(value=True)

        ctk.CTkCheckBox(
            opts, text="Entrées de stock (livraisons carburant)",
            variable=self.var_stock,
            font=ctk.CTkFont("Helvetica", 12), text_color="#333"
        ).pack(anchor="w", pady=3)

        ctk.CTkCheckBox(
            opts, text="Ravitaillements engins (avec/sans index, pannes d'index)",
            variable=self.var_engins,
            font=ctk.CTkFont("Helvetica", 12), text_color="#333"
        ).pack(anchor="w", pady=3)

        ctk.CTkCheckBox(
            opts, text="Consommations diverses (Garage, Groupe élec, Bidon, Fuel Tank…)",
            variable=self.var_div,
            font=ctk.CTkFont("Helvetica", 12), text_color="#333"
        ).pack(anchor="w", pady=3)

        # Étape 3 : aperçu
        step3 = ctk.CTkFrame(self, fg_color="white", corner_radius=12)
        step3.pack(fill="both", expand=True, padx=20, pady=(10, 0))

        header3 = ctk.CTkFrame(step3, fg_color="transparent")
        header3.pack(fill="x", padx=16, pady=(12, 4))

        ctk.CTkLabel(
            header3, text="③ Aperçu et confirmation",
            font=ctk.CTkFont("Helvetica", 13, "bold"), text_color="#1a3a5c"
        ).pack(side="left")

        self.btn_importer = ctk.CTkButton(
            header3, text="✓  Importer",
            width=150, height=34,
            fg_color="#28a745", hover_color="#1e7e34",
            font=ctk.CTkFont("Helvetica", 12, "bold"),
            command=self._importer,
            state="disabled"
        )
        self.btn_importer.pack(side="right")

        self.btn_analyser = ctk.CTkButton(
            header3, text="🔍 Analyser",
            width=130, height=34,
            fg_color="#6c757d", hover_color="#545b62",
            command=self._analyser,
            state="disabled"
        )
        self.btn_analyser.pack(side="right", padx=(0, 6))

        self.apercu_scroll = ctk.CTkScrollableFrame(step3, fg_color="transparent")
        self.apercu_scroll.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        self._show_placeholder()

    def _show_placeholder(self):
        for w in self.apercu_scroll.winfo_children():
            w.destroy()
        ctk.CTkLabel(
            self.apercu_scroll,
            text="Sélectionnez un fichier Excel puis cliquez sur 'Analyser'.",
            text_color="#aaa", font=ctk.CTkFont("Helvetica", 12)
        ).pack(pady=30)

    def _browse(self):
        path = fd.askopenfilename(
            title="Sélectionner le fichier Excel",
            filetypes=[("Fichiers Excel", "*.xlsx *.xls"), ("Tous les fichiers", "*.*")]
        )
        if path:
            self._filepath = path
            import os
            self.lbl_filepath.configure(
                text=os.path.basename(path), text_color="#1a3a5c"
            )
            self.btn_analyser.configure(state="normal")
            self.btn_importer.configure(state="disabled")
            self._analyse = None
            self._show_placeholder()

    def _analyser(self):
        if not self._filepath:
            return
        self.btn_analyser.configure(state="disabled", text="⏳ Analyse…")
        self._show_placeholder()

        def run():
            try:
                analyse = analyser_fichier(self._filepath)
                self.after(0, lambda: self._show_apercu(analyse))
            except Exception as e:
                self.after(0, lambda: mb.showerror("Erreur d'analyse", str(e)))
                self.after(0, lambda: self.btn_analyser.configure(
                    state="normal", text="🔍 Analyser"))

        threading.Thread(target=run, daemon=True).start()

    def _show_apercu(self, analyse):
        self._analyse = analyse
        for w in self.apercu_scroll.winfo_children():
            w.destroy()

        # Résumé chiffres
        cards = ctk.CTkFrame(self.apercu_scroll, fg_color="transparent")
        cards.pack(fill="x", pady=(0, 10))
        cards.columnconfigure((0, 1, 2, 3), weight=1, uniform="c")

        # Décomposer rav_engins par mode
        rav_avec   = sum(1 for r in analyse["rav_engins"]
                         if not r["panne_index"] and r["mode_appro"] == "avec_index")
        rav_panne  = sum(1 for r in analyse["rav_engins"] if r["panne_index"])
        rav_sans   = sum(1 for r in analyse["rav_engins"]
                         if r["mode_appro"] == "sans_index")

        for i, (label, val, color) in enumerate([
            ("Entrées stock",       len(analyse["entrees_stock"]),          "#2d7dd2"),
            ("Ravit. engins",       len(analyse["rav_engins"]),             "#28a745"),
            ("Consomm. diverses",   len(analyse["consommations_diverses"]), "#856404"),
            ("Erreurs/avert.",      len(analyse["erreurs"]),                "#dc3545"),
        ]):
            card = ctk.CTkFrame(cards, fg_color=color, corner_radius=10)
            card.grid(row=0, column=i, padx=5, pady=5, sticky="ew", ipady=8)
            ctk.CTkLabel(card, text=str(val),
                         font=ctk.CTkFont("Helvetica", 22, "bold"),
                         text_color="white").pack()
            ctk.CTkLabel(card, text=label,
                         font=ctk.CTkFont("Helvetica", 10),
                         text_color="white").pack(pady=(0, 4))

        # Sous-détail engins
        if analyse["rav_engins"]:
            sub = ctk.CTkFrame(self.apercu_scroll, fg_color="#e8f5e9", corner_radius=8)
            sub.pack(fill="x", pady=(0, 8))
            ctk.CTkLabel(
                sub,
                text=f"  🚛 Avec suivi d'index : {rav_avec}   "
                     f"🔧 Panne d'index : {rav_panne}   "
                     f"🛢 Sans index : {rav_sans}",
                font=ctk.CTkFont("Helvetica", 11),
                text_color="#1a3a5c"
            ).pack(anchor="w", padx=12, pady=6)

        # Tableau entrées stock
        if analyse["entrees_stock"]:
            self._section(
                "📦 Entrées de stock",
                ["Date", "Quantité (L)", "Source"],
                [[e["date"], f"{e['quantite']:.0f} L", e["source"]]
                 for e in analyse["entrees_stock"]],
                "#2d7dd2"
            )

        # Tableau ravitaillements engins
        if analyse["rav_engins"]:
            rows = []
            for r in analyse["rav_engins"]:
                if r["panne_index"]:
                    statut = "🔧 Panne index"
                elif r["mode_appro"] == "sans_index":
                    statut = "🛢 Sans index"
                elif r["premier_plein"]:
                    statut = "ℹ️ 1er plein"
                else:
                    statut = "✅ Normal"
                idx_prec = f"{r['index_prec']:.1f}" if r["index_prec"] else "—"
                idx_act  = f"{r['index_act']:.1f}"  if r["index_act"]  else "—"
                rows.append([
                    r["date"], r["id_engin"], r["type_excel"],
                    idx_prec, idx_act, f"{r['qte']:.0f} L", statut
                ])
            self._section(
                "🚛 Ravitaillements engins",
                ["Date", "ID", "Type", "Index Préc.", "Index Act.", "Qté", "Statut"],
                rows, "#28a745", max_rows=60
            )

        # Tableau consommations diverses
        if analyse["consommations_diverses"]:
            self._section(
                "⛽ Consommations diverses (Garage, Bidon, Groupe élec…)",
                ["Date", "Catégorie", "Quantité (L)", "Motif"],
                [[d["date"], d["categorie"], f"{d['qte']:.0f} L",
                  d.get("motif", "")]
                 for d in analyse["consommations_diverses"]],
                "#856404"
            )

        # Erreurs
        if analyse["erreurs"]:
            err_frame = ctk.CTkFrame(self.apercu_scroll, fg_color="#fce4e4", corner_radius=8)
            err_frame.pack(fill="x", pady=4)
            ctk.CTkLabel(err_frame, text="⚠️ Avertissements",
                         font=ctk.CTkFont("Helvetica", 12, "bold"),
                         text_color="#dc3545").pack(anchor="w", padx=12, pady=(8, 4))
            for e in analyse["erreurs"][:10]:
                ctk.CTkLabel(err_frame, text=f"  • {e}",
                             font=ctk.CTkFont("Helvetica", 10),
                             text_color="#333", anchor="w").pack(anchor="w", padx=12)
            ctk.CTkLabel(err_frame, text="").pack(pady=4)

        self.btn_analyser.configure(state="normal", text="🔍 Analyser")
        self.btn_importer.configure(state="normal")

    def _section(self, title, headers, rows, color, max_rows=None):
        frame = ctk.CTkFrame(self.apercu_scroll, fg_color="white", corner_radius=10)
        frame.pack(fill="x", pady=(0, 8))

        ctk.CTkLabel(frame, text=f"{title}  ({len(rows)} lignes)",
                     font=ctk.CTkFont("Helvetica", 12, "bold"),
                     text_color=color).pack(anchor="w", padx=14, pady=(10, 4))

        hdr = ctk.CTkFrame(frame, fg_color=color, corner_radius=6)
        hdr.pack(fill="x", padx=10, pady=(0, 2))
        n = len(headers)
        hdr.columnconfigure(list(range(n)), weight=1)
        for j, h in enumerate(headers):
            ctk.CTkLabel(hdr, text=h,
                         font=ctk.CTkFont("Helvetica", 10, "bold"),
                         text_color="white").grid(row=0, column=j, padx=6, pady=4)

        display = rows[:max_rows] if max_rows else rows
        for i, row in enumerate(display):
            bg = "#f8faff" if i % 2 == 0 else "white"
            r = ctk.CTkFrame(frame, fg_color=bg, corner_radius=0)
            r.pack(fill="x", padx=10)
            r.columnconfigure(list(range(n)), weight=1)
            for j, val in enumerate(row):
                ctk.CTkLabel(r, text=str(val),
                             font=ctk.CTkFont("Helvetica", 10),
                             text_color="#333").grid(row=0, column=j, padx=6, pady=3)

        if max_rows and len(rows) > max_rows:
            ctk.CTkLabel(frame,
                         text=f"  … et {len(rows) - max_rows} lignes supplémentaires",
                         font=ctk.CTkFont("Helvetica", 10),
                         text_color="#888").pack(anchor="w", padx=14, pady=(0, 8))
        else:
            ctk.CTkLabel(frame, text="").pack(pady=2)

    def _importer(self):
        if not self._filepath or not self._analyse:
            return

        nb_entrees = len(self._analyse["entrees_stock"])
        nb_engins  = len(self._analyse["rav_engins"])
        nb_div     = len(self._analyse["consommations_diverses"])

        if not mb.askyesno(
            "Confirmer l'import",
            f"Vous allez importer :\n\n"
            f"  • {nb_entrees} entrées de stock\n"
            f"  • {nb_engins} ravitaillements engins\n"
            f"  • {nb_div} consommations diverses\n\n"
            f"⚠️  Les doublons de stock seront ignorés.\n\n"
            f"Confirmer ?"
        ):
            return

        self.btn_importer.configure(state="disabled", text="⏳ Import en cours…")

        def run():
            try:
                rapport = importer_donnees(
                    self._filepath,
                    importer_stock=self.var_stock.get(),
                    importer_engins=self.var_engins.get(),
                    importer_diverses=self.var_div.get(),
                    operateur=self.user.get("nom", "import")
                )
                self.after(0, lambda: self._show_rapport(rapport))
            except Exception as e:
                self.after(0, lambda: mb.showerror("Erreur d'import", str(e)))
            finally:
                self.after(0, lambda: self.btn_importer.configure(
                    state="normal", text="✓  Importer"))

        threading.Thread(target=run, daemon=True).start()

    def _show_rapport(self, rapport):
        nb_err = len(rapport["erreurs"])
        engins_str = (
            ", ".join(rapport["engins_crees"][:10])
            + ("…" if len(rapport["engins_crees"]) > 10 else "")
        ) if rapport["engins_crees"] else "Aucun"

        msg = (
            f"✅ Import terminé !\n\n"
            f"Entrées stock importées   : {rapport['entrees_stock_ok']}\n"
            f"Entrées stock ignorées    : {rapport['entrees_stock_skip']} (doublons)\n"
            f"Ravit. avec index         : {rapport['rav_avec_index_ok']}\n"
            f"Ravit. panne d'index      : {rapport['rav_panne_index_ok']}\n"
            f"Ravit. sans index         : {rapport['rav_sans_index_ok']}\n"
            f"Consommations diverses    : {rapport['diverses_ok']}\n"
            f"Engins créés auto         : {len(rapport['engins_crees'])}\n"
            f"  → {engins_str}\n"
        )
        if nb_err:
            msg += f"\n⚠️  {nb_err} erreur(s) — vérifiez les données manuellement."

        if nb_err == 0:
            mb.showinfo("Import réussi", msg)
        else:
            mb.showwarning("Import terminé avec avertissements", msg)

        self.app.show_dashboard()
