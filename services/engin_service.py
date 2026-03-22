"""
Service de vérification de consommation des engins.

Logique :
  CAMION BENNE (km/L)
    - Norme : 2.0 km/L (300 km pour 150 L)
    - Minimum : 1.9 km/L (285 km pour 150 L)
    - Anomalie si km_parcourus / qte_precedente < 1.9

  ENGINS HORAIRES (L/h)
    - Norme par type (voir NORMES)
    - Anomalie si qte_consommee / heures_travaillees > norme * (1 + tolerance%)
"""

from database.db_manager import (
    get_dernier_rav_engin, get_norme_engin, insert_rav_engin,
    NORMES_CONSOMMATION, LABELS_TYPES
)
from datetime import datetime


def verifier_consommation(id_engin, type_engin, index_actuel):
    """
    Vérifie la consommation sur la période précédente AVANT de servir.
    Retourne un dict avec le résultat de la vérification.
    """
    dernier = get_dernier_rav_engin(id_engin)
    if not dernier:
        return {
            "verifie": False,
            "premier_plein": True,
            "message": "Premier ravitaillement enregistré pour cet engin.",
            "statut": "non_verifie",
            "index_precedent_suggere": 0.0,
        }

    index_prec = dernier["index_actuel"]
    qte_precedente = dernier["qte_donnee"]
    difference = index_actuel - index_prec

    if difference < 0:
        return {
            "verifie": False,
            "erreur": True,
            "message": f"Index actuel ({index_actuel}) inférieur au dernier index ({index_prec:.1f}). Vérifiez la saisie.",
            "statut": "erreur",
            "index_precedent_suggere": index_prec,
        }

    if difference == 0:
        return {
            "verifie": False,
            "message": "Pas de déplacement depuis le dernier plein (index identique).",
            "statut": "non_verifie",
            "index_precedent_suggere": index_prec,
        }

    norme_cfg = get_norme_engin(type_engin)
    norme = norme_cfg["norme"]
    tolerance = norme_cfg.get("tolerance_pct", 10.0) / 100.0
    unite = NORMES_CONSOMMATION.get(type_engin, {}).get("unite_index", "h")

    if type_engin == "camion_benne":
        # km / L consommés
        taux_reel = difference / qte_precedente  # km/L
        min_km_L = norme_cfg.get("min_km_L") or 1.9

        if taux_reel >= norme:
            statut = "normal"
            niveau = "✅ Consommation normale"
            detail = (f"{difference:.1f} km parcourus pour {qte_precedente:.1f} L "
                      f"→ {taux_reel:.2f} km/L (norme : {norme:.1f} km/L)")
        elif taux_reel >= min_km_L:
            statut = "normal"
            niveau = "⚠️ Légèrement en dessous de la norme"
            detail = (f"{difference:.1f} km pour {qte_precedente:.1f} L "
                      f"→ {taux_reel:.2f} km/L (norme : {norme:.1f}, min : {min_km_L:.1f})")
        else:
            statut = "anomalie"
            niveau = "🚨 ANOMALIE — Consommation excessive"
            km_attendus = qte_precedente * min_km_L
            detail = (f"{difference:.1f} km parcourus pour {qte_precedente:.1f} L "
                      f"→ {taux_reel:.2f} km/L. Attendu minimum : {km_attendus:.0f} km "
                      f"({min_km_L:.1f} km/L). Écart : {km_attendus - difference:.0f} km.")

        return {
            "verifie": True,
            "statut": statut,
            "niveau": niveau,
            "detail": detail,
            "taux_reel": taux_reel,
            "norme_ref": norme,
            "unite_taux": "km/L",
            "difference": difference,
            "unite_index": "km",
            "index_precedent_suggere": index_prec,
            "qte_precedente": qte_precedente,
            "message": f"{niveau}\n{detail}",
        }

    else:
        # L / heure
        taux_reel = qte_precedente / difference  # L/h
        max_acceptable = norme * (1 + tolerance)

        if taux_reel <= norme:
            statut = "normal"
            niveau = "✅ Consommation normale"
            detail = (f"{difference:.1f} h travaillées, {qte_precedente:.1f} L consommés "
                      f"→ {taux_reel:.2f} L/h (norme : {norme:.1f} L/h)")
        elif taux_reel <= max_acceptable:
            statut = "normal"
            niveau = "⚠️ Légèrement au-dessus de la norme (dans la tolérance)"
            detail = (f"{difference:.1f} h, {qte_precedente:.1f} L "
                      f"→ {taux_reel:.2f} L/h (norme : {norme:.1f}, tolérance +{tolerance*100:.0f}%)")
        else:
            statut = "anomalie"
            niveau = "🚨 ANOMALIE — Surconsommation"
            litres_attendus = difference * norme
            detail = (f"{difference:.1f} h travaillées, {qte_precedente:.1f} L consommés "
                      f"→ {taux_reel:.2f} L/h. Norme : {norme:.1f} L/h. "
                      f"Excès : {qte_precedente - litres_attendus:.1f} L.")

        return {
            "verifie": True,
            "statut": statut,
            "niveau": niveau,
            "detail": detail,
            "taux_reel": taux_reel,
            "norme_ref": norme,
            "unite_taux": "L/h",
            "difference": difference,
            "unite_index": "h",
            "index_precedent_suggere": index_prec,
            "qte_precedente": qte_precedente,
            "message": f"{niveau}\n{detail}",
        }


def enregistrer_ravitaillement_engin(
    date, id_engin, type_engin, index_precedent, index_actuel,
    qte_donnee, premier_plein=False, commentaire="", operateur=""
):
    """
    Enregistre un ravitaillement engin avec calcul du statut.
    Déduit automatiquement la quantité du stock principal.
    - premier_plein=True : on enregistre juste l'index de départ, pas de vérification.
    """
    if qte_donnee <= 0:
        return {"success": False, "message": "Quantité invalide."}

    # Pour un premier plein, index_precedent == index_actuel est autorisé
    if not premier_plein and index_actuel < index_precedent:
        return {"success": False, "message": "Index actuel inférieur à l'index précédent."}

    # Stock : on autorise le négatif (débit fournisseur direct — facture à venir)
    from database.db_manager import get_stock_actuel, insert_operation
    stock_dispo = get_stock_actuel()
    stock_negatif = qte_donnee > stock_dispo

    if premier_plein:
        # Aucune vérification de consommation — on initialise juste l'index
        verif = {
            "verifie": False,
            "premier_plein": True,
            "statut": "non_verifie",
            "message": "Premier plein — index de départ enregistré.",
        }
        # index_precedent = index_actuel pour que difference_index = 0
        index_precedent = index_actuel
    else:
        verif = verifier_consommation(id_engin, type_engin, index_actuel)

    statut = verif.get("statut", "non_verifie")
    taux_reel = verif.get("taux_reel")
    norme_ref = verif.get("norme_ref")

    # 1) Enregistrer dans rav_engins
    op_id = insert_rav_engin(
        date=date,
        id_engin=id_engin,
        index_precedent=index_precedent,
        index_actuel=index_actuel,
        qte_donnee=qte_donnee,
        taux_reel=taux_reel,
        norme_ref=norme_ref,
        statut=statut,
        commentaire=commentaire,
        operateur=operateur,
    )

    # 2) Déduire du stock principal (sortie automatique)
    stock_apres = stock_dispo - qte_donnee
    insert_operation(
        date=date,
        type_op="sortie",
        quantite=qte_donnee,
        stock_apres=stock_apres,
        description=f"Appro engin {id_engin} — {commentaire}".rstrip(" —"),
    )

    return {
        "success": True,
        "id": op_id,
        "statut": statut,
        "verif": verif,
        "stock_apres": stock_apres,
        "stock_negatif": stock_negatif,
        "message": verif.get("message", "Enregistré."),
    }


def calculer_quantite_theorique(type_engin, heures_ou_km):
    """Calcule la quantité théorique pour une durée/distance donnée."""
    norme_cfg = get_norme_engin(type_engin)
    norme = norme_cfg["norme"]
    if type_engin == "camion_benne":
        return heures_ou_km / norme  # km / (km/L) = L
    else:
        return heures_ou_km * norme  # h * L/h = L
