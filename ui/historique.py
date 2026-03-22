import customtkinter as ctk
from datetime import datetime
import tkinter.messagebox as mb
import os, subprocess, sys
from database.db_manager import (
    get_all_operations, get_totaux_mensuels,
    delete_operation, update_operation, get_parametre,
    get_rav_engins, get_all_engins, delete_rav_engin, update_rav_engin,
    get_consommations_diverses, delete_consommation_diverse,
    update_consommation_diverse, CATEGORIES_DIVERSES, LABELS_TYPES
)
from services.report_service import generer_rapport_pdf, generer_rapport_excel, generer_attestation, generer_rapport_entrees_mensuel


def open_file(path):
    if sys.platform == "win32":
        os.startfile(path)
    elif sys.platform == "darwin":
        subprocess.call(["open", path])
    else:
        subprocess.call(["xdg-open", path])


MOIS_NOMS = {
    "01": "Janvier", "02": "Février", "03": "Mars", "04": "Avril",
    "05": "Mai", "06": "Juin", "07": "Juillet", "08": "Août",
    "09": "Septembre", "10": "Octobre", "11": "Novembre", "12": "Décembre"
}

COULEURS_STATUT = {
    "normal":       "#28a745",
    "anomalie":     "#dc3545",
    "non_verifie":  "#856404",
    "panne_index":  "#7b1fa2",
}


class Historique(ctk.CTkFrame):
    def __init__(self, master, app, user_role="consultation"):
        super().__init__(master, fg_color="transparent")
        self.app = app
        self.user_role = user_role
        self._unite = get_parametre("unite") or "L"
        self._build()
        self.charger_donnees()

    # ══════════════════════════════════════════════════════════════
    #  CONSTRUCTION
    # ══════════════════════════════════════════════════════════════

    def _build(self):
        # En-tête
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=20, pady=(20, 0))

        ctk.CTkLabel(
            header, text="Historique des Opérations",
            font=ctk.CTkFont("Helvetica", 24, "bold"),
            text_color="#1a3a5c"
        ).pack(side="left")

        ctk.CTkButton(
            header, text="← Tableau de Bord",
            fg_color="#6c757d", hover_color="#545b62",
            width=150, height=34,
            command=lambda: self.app.show_dashboard()
        ).pack(side="right")

        # Filtres + totaux
        filter_card = ctk.CTkFrame(self, fg_color="white", corner_radius=10)
        filter_card.pack(fill="x", padx=20, pady=10)
        fi = ctk.CTkFrame(filter_card, fg_color="transparent")
        fi.pack(fill="x", padx=15, pady=10)

        ctk.CTkLabel(fi, text="Filtrer :",
                     font=ctk.CTkFont("Helvetica", 12, "bold"),
                     text_color="#333").pack(side="left", padx=(0, 8))

        mois_list = ["Tous"] + [f"{i:02d}" for i in range(1, 13)]
        self.mois_var = ctk.StringVar(value=f"{datetime.now().month:02d}")
        ctk.CTkComboBox(
            fi, values=mois_list, variable=self.mois_var,
            width=80, height=36, command=lambda v: self.charger_donnees()
        ).pack(side="left", padx=3)

        annees = [str(y) for y in range(datetime.now().year - 3, datetime.now().year + 1)]
        annees.reverse()
        self.annee_var = ctk.StringVar(value=str(datetime.now().year))
        ctk.CTkComboBox(
            fi, values=annees, variable=self.annee_var,
            width=90, height=36, command=lambda v: self.charger_donnees()
        ).pack(side="left", padx=3)

        ctk.CTkButton(
            fi, text="🔄", width=40, height=36,
            fg_color="#2d7dd2", hover_color="#1a5fa8",
            command=self.charger_donnees
        ).pack(side="left", padx=6)

        # Totaux
        self.lbl_entrees = ctk.CTkLabel(
            fi, text="Entrées : --",
            font=ctk.CTkFont("Helvetica", 11, "bold"), text_color="#28a745"
        )
        self.lbl_entrees.pack(side="right", padx=8)
        self.lbl_sorties = ctk.CTkLabel(
            fi, text="Sorties : --",
            font=ctk.CTkFont("Helvetica", 11, "bold"), text_color="#dc3545"
        )
        self.lbl_sorties.pack(side="right", padx=8)

        # Boutons export
        exp = ctk.CTkFrame(self, fg_color="transparent")
        exp.pack(fill="x", padx=20, pady=(0, 6))

        for label, fc, hc, cmd in [
            ("📄 Rapport PDF",     "#dc3545", "#b02a37", self._export_pdf),
            ("📊 Export Excel",    "#1d6f42", "#155232", self._export_excel),
            ("📥 Rapport Entrées", "#1a3a5c", "#0d2240", self._export_rapport_entrees),
            ("📜 Attestation",     "#856404", "#614903", self._gen_attestation),
        ]:
            ctk.CTkButton(
                exp, text=label, height=34, width=140,
                fg_color=fc, hover_color=hc,
                font=ctk.CTkFont("Helvetica", 11, "bold"),
                command=cmd
            ).pack(side="left", padx=(0, 6))

        # Onglets
        self.tabs = ctk.CTkTabview(self)
        self.tabs.pack(fill="both", expand=True, padx=20, pady=(0, 16))
        self.tabs.add("📦  Stock")
        self.tabs.add("🚛  Engins")
        self.tabs.add("⛽  Consommations Diverses")

        self._build_tab_stock(self.tabs.tab("📦  Stock"))
        self._build_tab_engins(self.tabs.tab("🚛  Engins"))
        self._build_tab_diverses(self.tabs.tab("⛽  Consommations Diverses"))

    # ── Onglet Stock ──────────────────────────────────────────────

    def _build_tab_stock(self, parent):
        hdr = ctk.CTkFrame(parent, fg_color="#1a3a5c", corner_radius=6)
        hdr.pack(fill="x")
        hdr.columnconfigure((0, 1, 2, 3, 4, 5), weight=1)
        for i, h in enumerate(["Date", "Type", f"Qté ({self._unite})",
                                f"Stock après", "Description", "Actions"]):
            ctk.CTkLabel(hdr, text=h,
                         font=ctk.CTkFont("Helvetica", 10, "bold"),
                         text_color="white").grid(row=0, column=i, padx=6, pady=6)

        self.stock_scroll = ctk.CTkScrollableFrame(parent, fg_color="transparent")
        self.stock_scroll.pack(fill="both", expand=True, pady=(2, 0))

    # ── Onglet Engins ─────────────────────────────────────────────

    def _build_tab_engins(self, parent):
        # Filtres engins
        filt = ctk.CTkFrame(parent, fg_color="transparent")
        filt.pack(fill="x", pady=(0, 6))

        ctk.CTkLabel(filt, text="Engin :",
                     font=ctk.CTkFont("Helvetica", 11)).pack(side="left", padx=(0, 4))
        engins = get_all_engins()
        engin_labels = ["Tous"] + [e["id_engin"] for e in engins]
        self.engin_filter = ctk.StringVar(value="Tous")
        ctk.CTkComboBox(
            filt, values=engin_labels, variable=self.engin_filter,
            width=120, height=32,
            command=lambda v: self._refresh_engins_tab()
        ).pack(side="left", padx=4)

        ctk.CTkLabel(filt, text="Statut :",
                     font=ctk.CTkFont("Helvetica", 11)).pack(side="left", padx=(8, 4))
        self.statut_filter = ctk.StringVar(value="Tous")
        ctk.CTkComboBox(
            filt,
            values=["Tous", "normal", "anomalie", "non_verifie", "panne_index"],
            variable=self.statut_filter, width=130, height=32,
            command=lambda v: self._refresh_engins_tab()
        ).pack(side="left", padx=4)

        hdr = ctk.CTkFrame(parent, fg_color="#28a745", corner_radius=6)
        hdr.pack(fill="x")
        hdr.columnconfigure((0, 1, 2, 3, 4, 5, 6), weight=1)
        for i, h in enumerate(["Date", "Engin", "Δ Index", f"Qté ({self._unite})",
                                "Taux", "Statut", "Actions"]):
            ctk.CTkLabel(hdr, text=h,
                         font=ctk.CTkFont("Helvetica", 10, "bold"),
                         text_color="white").grid(row=0, column=i, padx=6, pady=6)

        self.engins_scroll = ctk.CTkScrollableFrame(parent, fg_color="transparent")
        self.engins_scroll.pack(fill="both", expand=True, pady=(2, 0))

    # ── Onglet Consommations Diverses ─────────────────────────────

    def _build_tab_diverses(self, parent):
        hdr = ctk.CTkFrame(parent, fg_color="#856404", corner_radius=6)
        hdr.pack(fill="x")
        hdr.columnconfigure((0, 1, 2, 3, 4), weight=1)
        for i, h in enumerate(["Date", "Catégorie", f"Qté ({self._unite})",
                                "Motif", "Actions"]):
            ctk.CTkLabel(hdr, text=h,
                         font=ctk.CTkFont("Helvetica", 10, "bold"),
                         text_color="white").grid(row=0, column=i, padx=6, pady=6)

        self.div_scroll = ctk.CTkScrollableFrame(parent, fg_color="transparent")
        self.div_scroll.pack(fill="both", expand=True, pady=(2, 0))

    # ══════════════════════════════════════════════════════════════
    #  CHARGEMENT DONNÉES
    # ══════════════════════════════════════════════════════════════

    def charger_donnees(self):
        mois  = self.mois_var.get()
        annee = self.annee_var.get()

        # Totaux
        if mois == "Tous":
            ops = get_all_operations()
            entrees = sum(o["quantite"] for o in ops if o["type"] == "entree")
            sorties = sum(o["quantite"] for o in ops if o["type"] == "sortie")
        else:
            entrees, sorties = get_totaux_mensuels(mois, annee)

        self.lbl_entrees.configure(text=f"Entrées : {entrees:.1f} {self._unite}")
        self.lbl_sorties.configure(text=f"Sorties : {sorties:.1f} {self._unite}")

        self._refresh_stock_tab(mois, annee)
        self._refresh_engins_tab()
        self._refresh_diverses_tab()

    def _refresh_stock_tab(self, mois=None, annee=None):
        for w in self.stock_scroll.winfo_children():
            w.destroy()
        mois  = mois  or self.mois_var.get()
        annee = annee or self.annee_var.get()
        ops = get_all_operations(None if mois == "Tous" else mois,
                                 None if mois == "Tous" else annee)
        if not ops:
            ctk.CTkLabel(self.stock_scroll, text="Aucune opération.",
                         text_color="#aaa").pack(pady=20)
            return

        for i, op in enumerate(ops):
            is_e = op["type"] == "entree"
            bg   = "#f0fbf4" if is_e else "#fff5f5"
            bg   = bg if i % 2 == 0 else "white"
            col  = "#28a745" if is_e else "#dc3545"
            row  = ctk.CTkFrame(self.stock_scroll, fg_color=bg, corner_radius=4)
            row.pack(fill="x", pady=1)
            row.columnconfigure((0, 1, 2, 3, 4, 5), weight=1)

            icon = "⬆" if is_e else "⬇"
            type_label = f"{icon} {'Entrée' if is_e else 'Sortie'}"
            stock_col = "#dc3545" if op["stock_apres"] < 0 else "#333"

            for j, (val, c) in enumerate([
                (op["date"],                         "#333"),
                (type_label,                          col),
                (f"{op['quantite']:.2f}",             col),
                (f"{op['stock_apres']:.2f}",          stock_col),
                (op.get("description", "")[:40],      "#555"),
            ]):
                ctk.CTkLabel(row, text=val,
                             font=ctk.CTkFont("Helvetica", 10),
                             text_color=c).grid(row=0, column=j, padx=6, pady=5)

            acts = ctk.CTkFrame(row, fg_color="transparent")
            acts.grid(row=0, column=5, padx=4)
            self._action_btns(acts, "stock", op)

    def _refresh_engins_tab(self):
        for w in self.engins_scroll.winfo_children():
            w.destroy()

        mois  = self.mois_var.get()
        annee = self.annee_var.get()
        engin_f  = self.engin_filter.get()
        statut_f = self.statut_filter.get()

        ops = get_rav_engins(
            id_engin=None if engin_f == "Tous" else engin_f,
            mois=None if mois == "Tous" else mois,
            annee=None if mois == "Tous" else annee,
            statut=None if statut_f == "Tous" else statut_f,
        )

        if not ops:
            ctk.CTkLabel(self.engins_scroll, text="Aucun ravitaillement engin.",
                         text_color="#aaa").pack(pady=20)
            return

        for i, op in enumerate(ops):
            st  = op.get("statut", "non_verifie")
            col = COULEURS_STATUT.get(st, "#856404")
            bg  = "#f8f9fa" if i % 2 == 0 else "white"

            row = ctk.CTkFrame(self.engins_scroll, fg_color=bg, corner_radius=4)
            row.pack(fill="x", pady=1)
            row.columnconfigure((0, 1, 2, 3, 4, 5, 6), weight=1)

            diff_str  = f"{op['difference_index']:.1f}" if op.get("difference_index") else "—"
            taux_str  = f"{op['taux_reel']:.2f}" if op.get("taux_reel") else "—"

            for j, (val, c) in enumerate([
                (op["date"],              "#333"),
                (op["id_engin"],          "#1a3a5c"),
                (diff_str,                "#555"),
                (f"{op['qte_donnee']:.0f}", "#333"),
                (taux_str,                col),
                (st,                      col),
            ]):
                ctk.CTkLabel(row, text=val,
                             font=ctk.CTkFont("Helvetica", 10,
                                              "bold" if j == 5 else "normal"),
                             text_color=c).grid(row=0, column=j, padx=6, pady=5)

            acts = ctk.CTkFrame(row, fg_color="transparent")
            acts.grid(row=0, column=6, padx=4)
            self._action_btns(acts, "engin", op)

            if op.get("commentaire"):
                ctk.CTkLabel(
                    self.engins_scroll,
                    text=f"  💬 {op['commentaire']}",
                    font=ctk.CTkFont("Helvetica", 9), text_color="#888", anchor="w"
                ).pack(fill="x", padx=8)

    def _refresh_diverses_tab(self):
        for w in self.div_scroll.winfo_children():
            w.destroy()

        mois  = self.mois_var.get()
        annee = self.annee_var.get()
        ops = get_consommations_diverses(
            mois=None if mois == "Tous" else mois,
            annee=None if mois == "Tous" else annee,
        )

        if not ops:
            ctk.CTkLabel(self.div_scroll, text="Aucune consommation diverse.",
                         text_color="#aaa").pack(pady=20)
            return

        for i, op in enumerate(ops):
            bg  = "#fffdf0" if i % 2 == 0 else "white"
            row = ctk.CTkFrame(self.div_scroll, fg_color=bg, corner_radius=4)
            row.pack(fill="x", pady=1)
            row.columnconfigure((0, 1, 2, 3, 4), weight=1)

            for j, (val, c) in enumerate([
                (op["date"],                   "#856404"),
                (op["categorie"][:30],          "#333"),
                (f"{op['quantite']:.0f}",       "#856404"),
                (op.get("motif", "")[:30],      "#555"),
            ]):
                ctk.CTkLabel(row, text=val,
                             font=ctk.CTkFont("Helvetica", 10),
                             text_color=c).grid(row=0, column=j, padx=6, pady=5)

            acts = ctk.CTkFrame(row, fg_color="transparent")
            acts.grid(row=0, column=4, padx=4)
            self._action_btns(acts, "diverse", op)

    # ══════════════════════════════════════════════════════════════
    #  BOUTONS ACTIONS CRUD
    # ══════════════════════════════════════════════════════════════

    def _action_btns(self, parent, kind, op):
        can_edit   = self.user_role in ("administrateur", "operateur")
        can_delete = self.user_role == "administrateur"

        if can_edit:
            ctk.CTkButton(
                parent, text="✏", width=28, height=26,
                fg_color="#ffc107", hover_color="#e0a800",
                text_color="black",
                command=lambda k=kind, o=op: self._edit(k, o)
            ).pack(side="left", padx=2)

        if can_delete:
            ctk.CTkButton(
                parent, text="🗑", width=28, height=26,
                fg_color="#dc3545", hover_color="#b02a37",
                command=lambda k=kind, o=op: self._delete(k, o)
            ).pack(side="left", padx=2)

    # ──── Suppression ────────────────────────────────────────────

    def _delete(self, kind, op):
        labels = {
            "stock":   f"l'opération stock du {op.get('date','?')} ({op.get('quantite', op.get('qte_donnee', 0)):.1f} L)",
            "engin":   f"le ravitaillement de {op.get('id_engin','?')} du {op.get('date','?')} ({op.get('qte_donnee', 0):.0f} L)",
            "diverse": f"la consommation diverse '{op.get('categorie','?')}' du {op.get('date','?')}",
        }
        if not mb.askyesno(
            "Confirmer suppression",
            f"Supprimer {labels[kind]} ?\n\n"
            f"Le stock sera recalculé automatiquement.\nAction irréversible."
        ):
            return

        if kind == "stock":
            delete_operation(op["id"])
        elif kind == "engin":
            delete_rav_engin(op["id"])
        elif kind == "diverse":
            delete_consommation_diverse(op["id"])

        self.charger_donnees()

    # ──── Édition ────────────────────────────────────────────────

    def _edit(self, kind, op):
        if kind == "stock":
            EditStockDialog(self, op, on_save=self.charger_donnees)
        elif kind == "engin":
            EditEnginDialog(self, op, on_save=self.charger_donnees)
        elif kind == "diverse":
            EditDiverseDialog(self, op, on_save=self.charger_donnees)

    # ══════════════════════════════════════════════════════════════
    #  EXPORTS
    # ══════════════════════════════════════════════════════════════

    def _export_rapport_entrees(self):
        mois = self.mois_var.get()
        annee = self.annee_var.get()
        if mois == "Tous":
            mb.showwarning("Rapport Entrées",
                           "Sélectionnez un mois spécifique pour ce rapport.")
            return
        try:
            path = generer_rapport_entrees_mensuel(mois, annee)
            mb.showinfo("Rapport Entrées", f"Rapport généré :\n{path}")
            open_file(path)
        except Exception as e:
            mb.showerror("Erreur", str(e))

    def _export_pdf(self):
        mois = self.mois_var.get()
        annee = self.annee_var.get()
        if mois == "Tous":
            mb.showwarning("Export PDF", "Sélectionnez un mois spécifique.")
            return
        try:
            path = generer_rapport_pdf(mois, annee)
            mb.showinfo("Rapport PDF", f"Généré :\n{path}")
            open_file(path)
        except Exception as e:
            mb.showerror("Erreur", str(e))

    def _export_excel(self):
        mois  = self.mois_var.get()
        annee = self.annee_var.get()
        m = None if mois == "Tous" else mois
        a = None if mois == "Tous" else annee
        try:
            path = generer_rapport_excel(m, a)
            mb.showinfo("Export Excel", f"Généré :\n{path}")
            open_file(path)
        except Exception as e:
            mb.showerror("Erreur", str(e))

    def _gen_attestation(self):
        mois = self.mois_var.get()
        annee = self.annee_var.get()
        if mois == "Tous":
            mb.showwarning("Attestation", "Sélectionnez un mois spécifique.")
            return
        AttestationDialog(self, mois, annee)


# ══════════════════════════════════════════════════════════════════
#  DIALOGUES D'ÉDITION
# ══════════════════════════════════════════════════════════════════

class EditStockDialog(ctk.CTkToplevel):
    def __init__(self, parent, op, on_save):
        super().__init__(parent)
        self.op = op
        self.on_save = on_save
        self.title("Modifier l'opération stock")
        self.geometry("420x360")
        self.resizable(False, False)
        self.grab_set()
        self._build()

    def _build(self):
        ctk.CTkLabel(self, text="Modifier l'opération stock",
                     font=ctk.CTkFont("Helvetica", 15, "bold"),
                     text_color="#1a3a5c").pack(pady=(18, 8))

        f = ctk.CTkFrame(self, fg_color="transparent")
        f.pack(fill="x", padx=20)

        ctk.CTkLabel(f, text="Date (YYYY-MM-DD) *", anchor="w").pack(fill="x")
        self.e_date = ctk.CTkEntry(f, height=36)
        self.e_date.insert(0, self.op["date"])
        self.e_date.pack(fill="x", pady=(2, 8))

        ctk.CTkLabel(f, text="Type *", anchor="w").pack(fill="x")
        self.type_var = ctk.StringVar(value=self.op["type"])
        ctk.CTkComboBox(f, values=["entree", "sortie"],
                        variable=self.type_var, height=36
                        ).pack(fill="x", pady=(2, 8))

        ctk.CTkLabel(f, text="Quantité (L) *", anchor="w").pack(fill="x")
        self.e_qte = ctk.CTkEntry(f, height=36)
        self.e_qte.insert(0, str(self.op["quantite"]))
        self.e_qte.pack(fill="x", pady=(2, 8))

        ctk.CTkLabel(f, text="Description", anchor="w").pack(fill="x")
        self.e_desc = ctk.CTkEntry(f, height=36)
        self.e_desc.insert(0, self.op.get("description", ""))
        self.e_desc.pack(fill="x", pady=(2, 10))

        self.lbl_err = ctk.CTkLabel(self, text="", text_color="#dc3545",
                                     font=ctk.CTkFont("Helvetica", 10))
        self.lbl_err.pack()

        ctk.CTkButton(self, text="✓ Enregistrer",
                      height=40, fg_color="#2d7dd2", hover_color="#1a5fa8",
                      command=self._save).pack(fill="x", padx=20, pady=8)

    def _save(self):
        try:
            qte = float(self.e_qte.get().replace(",", "."))
            if qte <= 0:
                raise ValueError("Quantité doit être > 0")
            datetime.strptime(self.e_date.get(), "%Y-%m-%d")
        except ValueError as e:
            self.lbl_err.configure(text=str(e))
            return
        update_operation(self.op["id"], self.e_date.get(),
                         self.type_var.get(), qte, self.e_desc.get())
        self.destroy()
        self.on_save()


class EditEnginDialog(ctk.CTkToplevel):
    def __init__(self, parent, op, on_save):
        super().__init__(parent)
        self.op = op
        self.on_save = on_save
        self.title(f"Modifier ravitaillement — {op['id_engin']}")
        self.geometry("440x380")
        self.resizable(False, False)
        self.grab_set()
        self._build()

    def _build(self):
        ctk.CTkLabel(self,
                     text=f"Modifier ravitaillement {self.op['id_engin']}",
                     font=ctk.CTkFont("Helvetica", 14, "bold"),
                     text_color="#1a3a5c").pack(pady=(18, 8))

        f = ctk.CTkFrame(self, fg_color="transparent")
        f.pack(fill="x", padx=20)

        ctk.CTkLabel(f, text="Date (YYYY-MM-DD) *", anchor="w").pack(fill="x")
        self.e_date = ctk.CTkEntry(f, height=36)
        self.e_date.insert(0, self.op["date"])
        self.e_date.pack(fill="x", pady=(2, 8))

        ctk.CTkLabel(f, text="Quantité servie (L) *", anchor="w").pack(fill="x")
        self.e_qte = ctk.CTkEntry(f, height=36)
        self.e_qte.insert(0, str(self.op["qte_donnee"]))
        self.e_qte.pack(fill="x", pady=(2, 8))

        ctk.CTkLabel(f, text="Statut", anchor="w").pack(fill="x")
        self.statut_var = ctk.StringVar(
            value=self.op.get("statut", "non_verifie"))
        ctk.CTkComboBox(
            f, values=["normal", "anomalie", "non_verifie", "panne_index"],
            variable=self.statut_var, height=36
        ).pack(fill="x", pady=(2, 8))

        ctk.CTkLabel(f, text="Commentaire / Motif", anchor="w").pack(fill="x")
        self.e_comment = ctk.CTkEntry(f, height=36)
        self.e_comment.insert(0, self.op.get("commentaire", ""))
        self.e_comment.pack(fill="x", pady=(2, 10))

        self.lbl_err = ctk.CTkLabel(self, text="", text_color="#dc3545",
                                     font=ctk.CTkFont("Helvetica", 10))
        self.lbl_err.pack()

        ctk.CTkButton(self, text="✓ Enregistrer",
                      height=40, fg_color="#28a745", hover_color="#1e7e34",
                      command=self._save).pack(fill="x", padx=20, pady=8)

    def _save(self):
        try:
            qte = float(self.e_qte.get().replace(",", "."))
            if qte <= 0:
                raise ValueError("Quantité doit être > 0")
            datetime.strptime(self.e_date.get(), "%Y-%m-%d")
        except ValueError as e:
            self.lbl_err.configure(text=str(e))
            return
        update_rav_engin(
            self.op["id"], self.e_date.get(), qte,
            self.e_comment.get(), self.statut_var.get()
        )
        self.destroy()
        self.on_save()


class EditDiverseDialog(ctk.CTkToplevel):
    def __init__(self, parent, op, on_save):
        super().__init__(parent)
        self.op = op
        self.on_save = on_save
        self.title("Modifier consommation diverse")
        self.geometry("420x360")
        self.resizable(False, False)
        self.grab_set()
        self._build()

    def _build(self):
        ctk.CTkLabel(self, text="Modifier la consommation diverse",
                     font=ctk.CTkFont("Helvetica", 14, "bold"),
                     text_color="#1a3a5c").pack(pady=(18, 8))

        f = ctk.CTkFrame(self, fg_color="transparent")
        f.pack(fill="x", padx=20)

        ctk.CTkLabel(f, text="Date (YYYY-MM-DD) *", anchor="w").pack(fill="x")
        self.e_date = ctk.CTkEntry(f, height=36)
        self.e_date.insert(0, self.op["date"])
        self.e_date.pack(fill="x", pady=(2, 8))

        ctk.CTkLabel(f, text="Catégorie *", anchor="w").pack(fill="x")
        self.cat_var = ctk.StringVar(value=self.op.get("categorie", CATEGORIES_DIVERSES[0]))
        ctk.CTkComboBox(
            f, values=CATEGORIES_DIVERSES, variable=self.cat_var, height=36
        ).pack(fill="x", pady=(2, 8))

        ctk.CTkLabel(f, text="Quantité (L) *", anchor="w").pack(fill="x")
        self.e_qte = ctk.CTkEntry(f, height=36)
        self.e_qte.insert(0, str(self.op["quantite"]))
        self.e_qte.pack(fill="x", pady=(2, 8))

        ctk.CTkLabel(f, text="Motif / Détail", anchor="w").pack(fill="x")
        self.e_motif = ctk.CTkEntry(f, height=36)
        self.e_motif.insert(0, self.op.get("motif", ""))
        self.e_motif.pack(fill="x", pady=(2, 10))

        self.lbl_err = ctk.CTkLabel(self, text="", text_color="#dc3545",
                                     font=ctk.CTkFont("Helvetica", 10))
        self.lbl_err.pack()

        ctk.CTkButton(self, text="✓ Enregistrer",
                      height=40, fg_color="#856404", hover_color="#6d5204",
                      command=self._save).pack(fill="x", padx=20, pady=8)

    def _save(self):
        try:
            qte = float(self.e_qte.get().replace(",", "."))
            if qte <= 0:
                raise ValueError("Quantité doit être > 0")
            datetime.strptime(self.e_date.get(), "%Y-%m-%d")
        except ValueError as e:
            self.lbl_err.configure(text=str(e))
            return
        update_consommation_diverse(
            self.op["id"], self.e_date.get(),
            self.cat_var.get(), qte, self.e_motif.get()
        )
        self.destroy()
        self.on_save()


class AttestationDialog(ctk.CTkToplevel):
    def __init__(self, parent, mois, annee):
        super().__init__(parent)
        self.mois  = mois
        self.annee = annee
        self.title("Attestation d'harmonisation")
        self.geometry("360x200")
        self.resizable(False, False)
        self.grab_set()
        self._build()

    def _build(self):
        ctk.CTkLabel(self, text="Attestation d'harmonisation",
                     font=ctk.CTkFont("Helvetica", 14, "bold"),
                     text_color="#1a3a5c").pack(pady=(20, 5))
        ctk.CTkLabel(self, text="Nom du responsable (optionnel)").pack()
        self.e_resp = ctk.CTkEntry(self, height=36, width=300)
        self.e_resp.pack(pady=(4, 8))
        self.lbl = ctk.CTkLabel(self, text="", text_color="#28a745")
        self.lbl.pack()
        ctk.CTkButton(
            self, text="📜 Générer",
            fg_color="#856404", hover_color="#614903",
            height=38, command=self._gen
        ).pack(padx=20, pady=4, fill="x")

    def _gen(self):
        try:
            path = generer_attestation(self.mois, self.annee, self.e_resp.get())
            self.lbl.configure(text=f"✓ {os.path.basename(path)}")
            open_file(path)
        except Exception as e:
            self.lbl.configure(text=str(e), text_color="#dc3545")
