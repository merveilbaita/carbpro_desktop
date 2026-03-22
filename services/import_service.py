"""
Service d'import du fichier Excel Report_Carburant.xlsx

Catégories d'engins :
  avec_index  → camions (km), machines (h) — vérification consommation
  panne_index → engin ravitaillé mais compteur cassé (MG15, MG49…)
                → enregistré avec statut 'panne_index', commentaire auto
  sans_index  → Water Tank, Land Cruiser, Porte-char — juste qté déduite
  diverses    → Garage, Groupe élec, Bidon, Fuel Tank — consommation diverse
"""

import re
from datetime import datetime

# ── Mapping type Excel → (type_interne, mode_appro) ──────────────────────────
TYPE_MAP = {
    "CAMION":          ("camion_benne",    "avec_index"),
    "CAMION BENNE":    ("camion_benne",    "avec_index"),
    "CAMION ":         ("camion_benne",    "avec_index"),   # espace trailing
    "CHARGEUR":        ("chargeur",        "avec_index"),
    "EXCAVATRICE":     ("excavatrice",     "avec_index"),
    "NEW BULLDOZER":   ("bulldozer",       "avec_index"),
    "BULLDOZER":       ("bulldozer",       "avec_index"),
    "NIVELEUSE":       ("niveleuse",       "avec_index"),
    "COMPACTEUR":      ("compacteur",      "avec_index"),
    # Sans index — ravitaillement direct
    "WATER TANK":      ("equipement_fixe", "sans_index"),
    "CAMION CITERNE":  ("equipement_fixe", "sans_index"),
    "PORTE-CHAR":      ("autre",           "sans_index"),
    "LAND CR. DIR":    ("vehicule",        "sans_index"),
}

# Ces types n'ont pas d'ID engin → consommations diverses
TYPES_DIVERSES = {
    "FUEL TANK", "BIDON", "BIDON GARAGE", "GARAGE",
    "CAMION GARAGE", "TLB", "GROUPE ELEC", "AUTRES",
}

# Mapping catégorie diverse
CATEGORIE_MAP = {
    "FUEL TANK":      "Fuel Tank / Bidon",
    "BIDON":          "Fuel Tank / Bidon",
    "BIDON GARAGE":   "Garage — Nettoyage pièces",
    "GARAGE":         "Garage — Véhicule garage",
    "CAMION GARAGE":  "Garage — Véhicule garage",
    "TLB":            "TLB / Engin divers",
    "GROUPE ELEC":    "Groupe électrogène",
    "AUTRES":         "Autre",
}


def _parse_index(val):
    """
    Convertit valeur d'index Excel en (float | None, est_panne_index: bool).
    - 'Panne' / vide → (None, True)  — compteur cassé, engin roule quand même
    - '=H17'        → (None, False) — référence formule, on ignore l'index mais pas une panne
    - '2776km'      → (2776.0, False)
    - '4090,5H'     → (4090.5, False)
    """
    if val is None:
        return None, False
    if isinstance(val, (int, float)):
        return float(val), False
    s = str(val).strip()
    if not s:
        return None, False
    sl = s.lower()
    if "panne" in sl:
        return None, True            # Panne d'index : engin roule, compteur cassé
    if s.startswith("="):
        return None, False           # Formule Excel : index inconnu mais pas panne
    s_clean = re.sub(r'[kKmMhH\s]', '', s).replace(',', '.')
    try:
        return float(s_clean), False
    except ValueError:
        return None, False


def _parse_date(val):
    if val is None:
        return None
    if isinstance(val, datetime):
        return val.strftime("%Y-%m-%d")
    try:
        return datetime.strptime(str(val)[:10], "%Y-%m-%d").strftime("%Y-%m-%d")
    except Exception:
        return None


def _is_subtotal_row(row):
    date = row[1]
    qte  = row[8]
    if date is None and isinstance(qte, str) and (qte.startswith("=") or qte.startswith("+")):
        return True
    if date is None and qte is None:
        return True
    return False


def analyser_fichier(filepath):
    """
    Retourne :
    {
      entrees_stock   : [{date, quantite, source}],
      rav_engins      : [{date, id_engin, type_interne, mode_appro,
                          index_prec, index_act, qte, obs, panne_index, premier_plein}],
      consommations_diverses : [{date, categorie, qte, motif}],
      erreurs         : [str]
    }
    """
    import openpyxl
    wb = openpyxl.load_workbook(filepath, data_only=True)
    result = {
        "entrees_stock": [],
        "rav_engins": [],
        "consommations_diverses": [],
        "erreurs": [],
    }

    # 1. Entrées stock depuis feuilles de synthèse
    for sheet_name in wb.sheetnames:
        if "synth" in sheet_name.lower():
            ws = wb[sheet_name]
            for row in ws.iter_rows(values_only=True):
                date_val = None
                qte_val = None
                for i, cell in enumerate(row):
                    if isinstance(cell, datetime) and date_val is None:
                        date_val = cell
                    if i == 2 and isinstance(cell, (int, float)) and cell > 0:
                        qte_val = cell
                if date_val and qte_val:
                    ds = _parse_date(date_val)
                    if ds:
                        result["entrees_stock"].append({
                            "date": ds, "quantite": float(qte_val), "source": sheet_name
                        })

    # Dédupliquer entrées stock
    entrees_map = {}
    for e in result["entrees_stock"]:
        d = e["date"]
        if d not in entrees_map or e["quantite"] > entrees_map[d]["quantite"]:
            entrees_map[d] = e
    result["entrees_stock"] = sorted(entrees_map.values(), key=lambda x: x["date"])

    # 2. Données journalières
    if "Rapport journalier" not in wb.sheetnames:
        result["erreurs"].append("Feuille 'Rapport journalier' introuvable.")
        return result

    ws = wb["Rapport journalier"]
    last_date = None

    for row in ws.iter_rows(min_row=12, values_only=True):
        if _is_subtotal_row(row):
            continue

        date_str = _parse_date(row[1])
        if date_str:
            last_date = date_str
        else:
            date_str = last_date
        if not date_str:
            continue

        type_excel = str(row[4]).strip().upper() if row[4] else None
        id_engin   = str(row[5]).strip().upper() if row[5] else None
        idx_prec   = row[6]
        idx_act    = row[7]
        qte_cell   = row[8]
        obs        = str(row[9]).strip() if row[9] else ""

        if isinstance(qte_cell, str) and (qte_cell.startswith("=") or qte_cell.startswith("+")):
            continue
        if qte_cell is None:
            continue
        try:
            qte = float(qte_cell)
        except (ValueError, TypeError):
            continue
        if qte <= 0 or not type_excel:
            continue

        # Nettoyer id_engin
        if id_engin in ("NONE", "NEW", "MG", ""):
            id_engin = None

        # ── Consommation diverse (sans engin identifié) ──────────
        if type_excel in TYPES_DIVERSES or id_engin is None:
            cat = CATEGORIE_MAP.get(type_excel, "Autre")
            result["consommations_diverses"].append({
                "date": date_str, "categorie": cat,
                "qte": qte, "motif": obs or type_excel
            })
            continue

        # ── Engin avec ID ────────────────────────────────────────
        # Chercher dans TYPE_MAP (avec strip pour "CAMION ")
        mapping = TYPE_MAP.get(type_excel) or TYPE_MAP.get(type_excel.strip())
        if not mapping:
            # Type inconnu → consommation diverse
            cat = CATEGORIE_MAP.get(type_excel, "Autre")
            result["consommations_diverses"].append({
                "date": date_str, "categorie": cat,
                "qte": qte, "motif": f"{type_excel} {id_engin or ''}".strip()
            })
            continue

        type_interne, mode_appro = mapping

        # Parser les index
        idx_prec_val, prec_panne = _parse_index(idx_prec)
        idx_act_val,  act_panne  = _parse_index(idx_act)
        panne_index = prec_panne or act_panne  # Compteur cassé

        # Pour sans_index : pas besoin d'analyser les index
        if mode_appro == "sans_index":
            panne_index = False
            idx_prec_val = None
            idx_act_val  = None

        premier_plein = (
            mode_appro == "avec_index"
            and not panne_index
            and idx_prec_val is None
            and idx_act_val is not None
        )

        result["rav_engins"].append({
            "date":         date_str,
            "id_engin":     id_engin,
            "type_excel":   type_excel,
            "type_interne": type_interne,
            "mode_appro":   mode_appro,
            "index_prec":   idx_prec_val,
            "index_act":    idx_act_val,
            "qte":          qte,
            "obs":          obs,
            "panne_index":  panne_index,
            "premier_plein": premier_plein,
        })

    return result


def importer_donnees(filepath, importer_stock=True, importer_engins=True,
                     importer_diverses=True, operateur="import"):
    from database.db_manager import (
        get_connection, get_stock_actuel, insert_operation,
        add_engin, get_engin, get_dernier_rav_engin, insert_rav_engin,
        insert_consommation_diverse, recalculate_stocks
    )

    analyse = analyser_fichier(filepath)
    rapport = {
        "entrees_stock_ok":    0,
        "entrees_stock_skip":  0,
        "rav_avec_index_ok":   0,
        "rav_panne_index_ok":  0,
        "rav_sans_index_ok":   0,
        "rav_skip":            0,
        "diverses_ok":         0,
        "engins_crees":        [],
        "erreurs":             list(analyse["erreurs"]),
    }

    conn = get_connection()

    # 1. Entrées stock
    if importer_stock:
        for e in analyse["entrees_stock"]:
            try:
                exists = conn.execute(
                    "SELECT id FROM ravitaillements WHERE date=? AND type='entree'",
                    (e["date"],)
                ).fetchone()
                if exists:
                    rapport["entrees_stock_skip"] += 1
                    continue
                conn.execute(
                    "INSERT INTO ravitaillements (date, type, quantite, stock_apres, description)"
                    " VALUES (?, 'entree', ?, 0, ?)",
                    (e["date"], e["quantite"], f"Import — {e['source']}")
                )
                rapport["entrees_stock_ok"] += 1
            except Exception as ex:
                rapport["erreurs"].append(f"Entrée stock {e['date']}: {ex}")

    conn.commit()
    conn.close()
    recalculate_stocks()

    # 2. Consommations diverses
    if importer_diverses:
        for d in analyse["consommations_diverses"]:
            try:
                stock = get_stock_actuel()
                if d["qte"] > stock:
                    # Stock insuffisant → on insère quand même pour l'historique
                    pass
                insert_consommation_diverse(
                    date=d["date"], categorie=d["categorie"],
                    quantite=d["qte"],
                    motif=f"Import — {d['motif']}" if d["motif"] else "Import",
                    operateur=operateur
                )
                rapport["diverses_ok"] += 1
            except Exception as ex:
                rapport["erreurs"].append(f"Diverse {d['date']}: {ex}")

    # 3. Ravitaillements engins
    if importer_engins:
        for rv in analyse["rav_engins"]:
            try:
                # Créer l'engin si nécessaire
                engin = get_engin(rv["id_engin"])
                if not engin:
                    add_engin(
                        rv["id_engin"], rv["type_interne"],
                        f"Importé — {rv['type_excel']}",
                        mode_appro=rv["mode_appro"]
                    )
                    rapport["engins_crees"].append(rv["id_engin"])

                # Déduire du stock
                from database.db_manager import get_stock_actuel as gsa, insert_operation as io
                stock = gsa()
                stock_apres = max(0, stock - rv["qte"])
                obs_txt = f" — {rv['obs']}" if rv["obs"] else ""

                # ── Panne d'index ────────────────────────────────
                if rv["panne_index"]:
                    io(rv["date"], "sortie", rv["qte"], stock_apres,
                       f"Appro {rv['id_engin']} [PANNE INDEX]{obs_txt}")
                    dernier = get_dernier_rav_engin(rv["id_engin"])
                    idx = dernier["index_actuel"] if dernier else 0
                    insert_rav_engin(
                        date=rv["date"], id_engin=rv["id_engin"],
                        index_precedent=idx, index_actuel=idx,
                        qte_donnee=rv["qte"],
                        taux_reel=None, norme_ref=None,
                        statut="panne_index",
                        commentaire=f"[PANNE INDEX]{obs_txt}",
                        operateur=operateur,
                    )
                    rapport["rav_panne_index_ok"] += 1
                    continue

                # ── Sans index ───────────────────────────────────
                if rv["mode_appro"] == "sans_index":
                    io(rv["date"], "sortie", rv["qte"], stock_apres,
                       f"Appro {rv['id_engin']} [SANS INDEX]{obs_txt}")
                    dernier = get_dernier_rav_engin(rv["id_engin"])
                    idx = dernier["index_actuel"] if dernier else 0
                    insert_rav_engin(
                        date=rv["date"], id_engin=rv["id_engin"],
                        index_precedent=idx, index_actuel=idx,
                        qte_donnee=rv["qte"],
                        taux_reel=None, norme_ref=None,
                        statut="non_verifie",
                        commentaire=f"Sans index{obs_txt}",
                        operateur=operateur,
                    )
                    rapport["rav_sans_index_ok"] += 1
                    continue

                # ── Avec index ───────────────────────────────────
                dernier = get_dernier_rav_engin(rv["id_engin"])
                premier_plein = (dernier is None) or rv["premier_plein"]

                idx_prec = idx_act = 0
                if premier_plein:
                    idx_prec = idx_act = rv["index_act"] or 0
                else:
                    idx_prec = dernier["index_actuel"]
                    idx_act  = rv["index_act"] if rv["index_act"] else idx_prec

                io(rv["date"], "sortie", rv["qte"], stock_apres,
                   f"Appro {rv['id_engin']}{obs_txt}")

                taux_reel = None
                norme_ref = None
                statut = "non_verifie" if premier_plein else "normal"

                if not premier_plein and idx_act > idx_prec:
                    diff = idx_act - idx_prec
                    if rv["type_interne"] == "camion_benne":
                        taux_reel = diff / rv["qte"] if rv["qte"] else None
                        norme_ref = 2.0
                        if taux_reel:
                            statut = "normal" if taux_reel >= 1.9 else "anomalie"
                    else:
                        taux_reel = rv["qte"] / diff if diff else None
                        from database.db_manager import get_norme_engin
                        cfg = get_norme_engin(rv["type_interne"])
                        norme_ref = cfg["norme"]
                        if taux_reel:
                            max_ok = norme_ref * (1 + cfg.get("tolerance_pct", 10) / 100)
                            statut = "normal" if taux_reel <= max_ok else "anomalie"
                    if rv["obs"] and "anormal" in rv["obs"].lower():
                        statut = "anomalie"

                commentaire = rv["obs"]
                if premier_plein:
                    commentaire = ("Premier plein — importé"
                                   + (f" — {rv['obs']}" if rv["obs"] else ""))

                insert_rav_engin(
                    date=rv["date"], id_engin=rv["id_engin"],
                    index_precedent=idx_prec, index_actuel=idx_act,
                    qte_donnee=rv["qte"],
                    taux_reel=taux_reel, norme_ref=norme_ref,
                    statut=statut, commentaire=commentaire,
                    operateur=operateur,
                )
                rapport["rav_avec_index_ok"] += 1

            except Exception as ex:
                rapport["erreurs"].append(f"Engin {rv['id_engin']} {rv['date']}: {ex}")
                rapport["rav_skip"] += 1

    recalculate_stocks()
    return rapport
