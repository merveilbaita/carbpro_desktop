from database.db_manager import (
    get_stock_actuel, insert_operation, get_parametre
)
from datetime import datetime


def get_stock():
    return get_stock_actuel()


def ajouter_entree(quantite: float, description: str = "", date: str = None) -> dict:
    if quantite <= 0:
        return {"success": False, "message": "La quantité doit être positive."}
    if date is None:
        date = datetime.now().strftime("%Y-%m-%d")
    stock_avant = get_stock_actuel()
    stock_apres = stock_avant + quantite
    op_id = insert_operation(date, "entree", quantite, stock_apres, description)
    return {
        "success": True,
        "message": f"Entrée enregistrée. Stock : {stock_apres:.2f} L",
        "stock_apres": stock_apres,
        "id": op_id
    }


def ajouter_sortie(quantite: float, description: str = "", date: str = None) -> dict:
    if quantite <= 0:
        return {"success": False, "message": "La quantité doit être positive."}
    if date is None:
        date = datetime.now().strftime("%Y-%m-%d")
    stock_avant = get_stock_actuel()
    if quantite > stock_avant:
        return {
            "success": False,
            "message": f"Stock insuffisant. Disponible : {stock_avant:.2f} L"
        }
    stock_apres = stock_avant - quantite
    op_id = insert_operation(date, "sortie", quantite, stock_apres, description)
    # Vérifier alerte de stock
    alerte = verifier_alerte_stock(stock_apres)
    return {
        "success": True,
        "message": f"Sortie enregistrée. Stock : {stock_apres:.2f} L",
        "stock_apres": stock_apres,
        "id": op_id,
        "alerte": alerte
    }


def verifier_alerte_stock(stock=None):
    if stock is None:
        stock = get_stock_actuel()
    seuil = float(get_parametre("seuil_alerte") or 500)
    if stock <= seuil:
        return {
            "active": True,
            "message": f"⚠️ Stock bas : {stock:.2f} L (seuil : {seuil:.0f} L)",
            "stock": stock,
            "seuil": seuil
        }
    return {"active": False}
