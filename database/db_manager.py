import sqlite3
import os
import sys


def _get_base_dir():
    """
    Retourne le dossier de base de l'application.
    - En développement  : dossier parent de database/
    - En exe PyInstaller : dossier contenant l'exe (dist/GestionCarburantPro/)
    """
    if getattr(sys, "frozen", False):
        # Mode exe : on utilise le dossier de l'exe lui-même
        return os.path.dirname(sys.executable)
    # Mode développement
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


BASE_DIR = _get_base_dir()
DB_PATH  = os.path.join(BASE_DIR, "carburant.db")



def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS ravitaillements (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date TEXT NOT NULL,
            type TEXT NOT NULL CHECK(type IN ('entree', 'sortie')),
            quantite REAL NOT NULL CHECK(quantite > 0),
            stock_apres REAL NOT NULL,
            description TEXT DEFAULT ''
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS utilisateurs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nom TEXT NOT NULL,
            login TEXT UNIQUE NOT NULL,
            mot_de_passe TEXT NOT NULL,
            role TEXT NOT NULL CHECK(role IN ('administrateur', 'operateur', 'consultation')),
            actif INTEGER DEFAULT 1
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS parametres (
            cle TEXT PRIMARY KEY,
            valeur TEXT NOT NULL
        )
    """)

    # Paramètres par défaut
    cursor.execute("""
        INSERT OR IGNORE INTO parametres (cle, valeur) VALUES
        ('seuil_alerte', '500'),
        ('nom_entreprise', 'Mon Entreprise'),
        ('unite', 'litres')
    """)

    # Utilisateur admin par défaut (mot de passe: admin123)
    import hashlib
    pwd_hash = hashlib.sha256("admin123".encode()).hexdigest()
    cursor.execute("""
        INSERT OR IGNORE INTO utilisateurs (nom, login, mot_de_passe, role)
        VALUES ('Administrateur', 'admin', ?, 'administrateur')
    """, (pwd_hash,))

    init_engins_tables(conn)

    conn.commit()
    conn.close()


def get_parametre(cle):
    conn = get_connection()
    row = conn.execute("SELECT valeur FROM parametres WHERE cle = ?", (cle,)).fetchone()
    conn.close()
    return row["valeur"] if row else None


def set_parametre(cle, valeur):
    conn = get_connection()
    conn.execute("INSERT OR REPLACE INTO parametres (cle, valeur) VALUES (?, ?)", (cle, valeur))
    conn.commit()
    conn.close()


def get_all_operations(mois=None, annee=None):
    conn = get_connection()
    if mois and annee:
        rows = conn.execute("""
            SELECT * FROM ravitaillements
            WHERE strftime('%m', date) = ? AND strftime('%Y', date) = ?
            ORDER BY date DESC, id DESC
        """, (f"{int(mois):02d}", str(annee))).fetchall()
    else:
        rows = conn.execute("SELECT * FROM ravitaillements ORDER BY date DESC, id DESC").fetchall()
    conn.close()
    return [dict(r) for r in rows]


def insert_operation(date, type_op, quantite, stock_apres, description=""):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO ravitaillements (date, type, quantite, stock_apres, description)
        VALUES (?, ?, ?, ?, ?)
    """, (date, type_op, quantite, stock_apres, description))
    conn.commit()
    op_id = cursor.lastrowid
    conn.close()
    return op_id


def update_operation(op_id, date, type_op, quantite, description):
    conn = get_connection()
    # Recalculer tous les stocks après modification
    conn.execute("""
        UPDATE ravitaillements SET date=?, type=?, quantite=?, description=?
        WHERE id=?
    """, (date, type_op, quantite, description, op_id))
    conn.commit()
    conn.close()
    recalculate_stocks()


def delete_operation(op_id):
    conn = get_connection()
    conn.execute("DELETE FROM ravitaillements WHERE id = ?", (op_id,))
    conn.commit()
    conn.close()
    recalculate_stocks()


def recalculate_stocks():
    """Recalcule tous les stock_apres dans l'ordre chronologique."""
    conn = get_connection()
    ops = conn.execute(
        "SELECT id, type, quantite FROM ravitaillements ORDER BY date ASC, id ASC"
    ).fetchall()
    stock = 0
    for op in ops:
        if op["type"] == "entree":
            stock += op["quantite"]
        else:
            stock -= op["quantite"]
            if stock < 0:
                stock = 0
        conn.execute("UPDATE ravitaillements SET stock_apres=? WHERE id=?", (stock, op["id"]))
    conn.commit()
    conn.close()


def get_stock_actuel():
    conn = get_connection()
    row = conn.execute(
        "SELECT stock_apres FROM ravitaillements ORDER BY date DESC, id DESC LIMIT 1"
    ).fetchone()
    conn.close()
    return row["stock_apres"] if row else 0.0


def get_totaux_mensuels(mois, annee):
    conn = get_connection()
    m = f"{int(mois):02d}"
    a = str(annee)
    entrees = conn.execute("""
        SELECT COALESCE(SUM(quantite), 0) as total FROM ravitaillements
        WHERE type='entree' AND strftime('%m', date)=? AND strftime('%Y', date)=?
    """, (m, a)).fetchone()["total"]
    sorties = conn.execute("""
        SELECT COALESCE(SUM(quantite), 0) as total FROM ravitaillements
        WHERE type='sortie' AND strftime('%m', date)=? AND strftime('%Y', date)=?
    """, (m, a)).fetchone()["total"]
    conn.close()
    return entrees, sorties


def get_stats_12_mois():
    """Retourne les statistiques des 12 derniers mois."""
    conn = get_connection()
    rows = conn.execute("""
        SELECT
            strftime('%Y-%m', date) as mois,
            SUM(CASE WHEN type='entree' THEN quantite ELSE 0 END) as entrees,
            SUM(CASE WHEN type='sortie' THEN quantite ELSE 0 END) as sorties
        FROM ravitaillements
        WHERE date >= date('now', '-12 months')
        GROUP BY mois
        ORDER BY mois ASC
    """).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def authenticate_user(login, password):
    import hashlib
    pwd_hash = hashlib.sha256(password.encode()).hexdigest()
    conn = get_connection()
    row = conn.execute("""
        SELECT * FROM utilisateurs WHERE login=? AND mot_de_passe=? AND actif=1
    """, (login, pwd_hash)).fetchone()
    conn.close()
    return dict(row) if row else None


def get_all_users():
    conn = get_connection()
    rows = conn.execute("SELECT id, nom, login, role, actif FROM utilisateurs ORDER BY nom").fetchall()
    conn.close()
    return [dict(r) for r in rows]


def create_user(nom, login, password, role):
    import hashlib
    pwd_hash = hashlib.sha256(password.encode()).hexdigest()
    conn = get_connection()
    try:
        conn.execute(
            "INSERT INTO utilisateurs (nom, login, mot_de_passe, role) VALUES (?, ?, ?, ?)",
            (nom, login, pwd_hash, role)
        )
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False
    finally:
        conn.close()


# ─────────────────────────────────────────────
#  ENGINS – Tables & Fonctions
# ─────────────────────────────────────────────

TYPES_ENGINS = [
    "camion_benne",
    "excavatrice",
    "chargeur",
    "bulldozer",
    "niveleuse",
    "compacteur",
    # Engins sans suivi d'index (ravitaillement direct)
    "vehicule",         # Land Cruiser, voitures société
    "equipement_fixe",  # Water Tank, groupe élec (index non suivi)
    "autre",            # Porte-char, TLB, divers
]

# mode_appro par type d'engin
# 'avec_index' : suivi complet (vérification consommation)
# 'sans_index' : ravitaillement direct, juste date + quantité
MODES_APPRO = {
    "camion_benne":    "avec_index",
    "excavatrice":     "avec_index",
    "chargeur":        "avec_index",
    "bulldozer":       "avec_index",
    "niveleuse":       "avec_index",
    "compacteur":      "avec_index",
    "vehicule":        "sans_index",
    "equipement_fixe": "sans_index",
    "autre":           "sans_index",
}

# Normes de consommation par type
# camion_benne : km/L (2.0 normal, 1.9 minimum)
# autres       : L/h (max acceptable)
NORMES_CONSOMMATION = {
    "camion_benne":  {"unite_index": "km",  "norme": 2.0,  "min_km_L": 1.9},
    "excavatrice":   {"unite_index": "h",   "norme": 25.0},
    "chargeur":      {"unite_index": "h",   "norme": 20.0},
    "bulldozer":     {"unite_index": "h",   "norme": 27.0},
    "niveleuse":     {"unite_index": "h",   "norme": 14.0},
    "compacteur":    {"unite_index": "h",   "norme": 12.0},
    "vehicule":      {"unite_index": "",    "norme": 0.0},
    "equipement_fixe": {"unite_index": "",  "norme": 0.0},
    "autre":         {"unite_index": "",    "norme": 0.0},
}

LABELS_TYPES = {
    "camion_benne":    "Camion Benne",
    "excavatrice":     "Excavatrice",
    "chargeur":        "Chargeur",
    "bulldozer":       "Bulldozer",
    "niveleuse":       "Niveleuse",
    "compacteur":      "Compacteur",
    "vehicule":        "Véhicule (sans index)",
    "equipement_fixe": "Équipement fixe (sans index)",
    "autre":           "Autre équipement",
}

# Catégories de consommations diverses (pas d'engin identifié)
CATEGORIES_DIVERSES = [
    "Garage — Nettoyage pièces",
    "Garage — Véhicule garage",
    "Groupe électrogène",
    "Fuel Tank / Bidon",
    "Camion citerne",
    "Land Cruiser Direction",
    "TLB / Engin divers",
    "Autre",
]


def init_engins_tables(conn):
    cursor = conn.cursor()

    # mode_appro : 'avec_index' ou 'sans_index'
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS engins (
            id_engin TEXT PRIMARY KEY,
            type_engin TEXT NOT NULL,
            description TEXT DEFAULT '',
            actif INTEGER DEFAULT 1,
            mode_appro TEXT DEFAULT 'avec_index'
        )
    """)
    # Migration base existante
    try:
        cursor.execute("ALTER TABLE engins ADD COLUMN mode_appro TEXT DEFAULT 'avec_index'")
    except Exception:
        pass
    cursor.execute("""
        UPDATE engins SET mode_appro='sans_index'
        WHERE type_engin IN ('vehicule','equipement_fixe','autre')
        AND (mode_appro IS NULL OR mode_appro='avec_index')
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS rav_engins (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date TEXT NOT NULL,
            id_engin TEXT NOT NULL,
            index_precedent REAL NOT NULL,
            index_actuel REAL NOT NULL,
            difference_index REAL NOT NULL,
            qte_donnee REAL NOT NULL,
            taux_reel REAL,
            norme_ref REAL,
            statut TEXT DEFAULT 'normal',
            commentaire TEXT DEFAULT '',
            operateur TEXT DEFAULT '',
            FOREIGN KEY (id_engin) REFERENCES engins(id_engin)
        )
    """)

    # Consommations diverses sans engin identifié
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS consommations_diverses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date TEXT NOT NULL,
            categorie TEXT NOT NULL,
            quantite REAL NOT NULL,
            motif TEXT DEFAULT '',
            operateur TEXT DEFAULT '',
            stock_apres REAL DEFAULT 0
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS normes_engins (
            type_engin TEXT PRIMARY KEY,
            norme REAL NOT NULL,
            tolerance_pct REAL DEFAULT 10.0,
            min_km_L REAL DEFAULT NULL
        )
    """)

    for t, v in NORMES_CONSOMMATION.items():
        cursor.execute("""
            INSERT OR IGNORE INTO normes_engins (type_engin, norme, min_km_L)
            VALUES (?, ?, ?)
        """, (t, v["norme"], v.get("min_km_L")))

    conn.commit()


# ── Engins ──────────────────────────────────

def get_all_engins(actif_only=True):
    conn = get_connection()
    q = "SELECT * FROM engins"
    if actif_only:
        q += " WHERE actif=1"
    q += " ORDER BY type_engin, id_engin"
    rows = conn.execute(q).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def add_engin(id_engin, type_engin, description="", mode_appro=None):
    if mode_appro is None:
        mode_appro = MODES_APPRO.get(type_engin, "avec_index")
    conn = get_connection()
    try:
        conn.execute(
            "INSERT INTO engins (id_engin, type_engin, description, mode_appro) VALUES (?, ?, ?, ?)",
            (id_engin.upper(), type_engin, description, mode_appro)
        )
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False
    finally:
        conn.close()


def delete_engin(id_engin):
    """
    Supprime un engin et TOUT son historique :
      - tous ses rav_engins
      - toutes les sorties stock associées (Appro engin X)
    Les stats mensuelles étant calculées depuis rav_engins, elles sont
    automatiquement mises à jour après suppression.
    """
    conn = get_connection()
    # 1. Récupérer tous ses ravitaillements
    ravs = conn.execute(
        "SELECT date, qte_donnee FROM rav_engins WHERE id_engin=?", (id_engin,)
    ).fetchall()
    # 2. Supprimer les sorties stock associées (via rowid pour compatibilité SQLite)
    for r in ravs:
        conn.execute("""
            DELETE FROM ravitaillements WHERE rowid = (
                SELECT rowid FROM ravitaillements
                WHERE date=? AND type='sortie' AND quantite=?
                  AND description LIKE ?
                ORDER BY id LIMIT 1
            )
        """, (r["date"], r["qte_donnee"], f"Appro engin {id_engin}%"))
    # 3. Supprimer les rav_engins
    conn.execute("DELETE FROM rav_engins WHERE id_engin=?", (id_engin,))
    # 4. Supprimer l'engin
    conn.execute("DELETE FROM engins WHERE id_engin=?", (id_engin,))
    conn.commit()
    conn.close()
    recalculate_stocks()


def toggle_engin_actif(id_engin):
    conn = get_connection()
    conn.execute(
        "UPDATE engins SET actif = CASE WHEN actif=1 THEN 0 ELSE 1 END WHERE id_engin=?",
        (id_engin,)
    )
    conn.commit()
    conn.close()


def get_engin(id_engin):
    conn = get_connection()
    row = conn.execute("SELECT * FROM engins WHERE id_engin=?", (id_engin,)).fetchone()
    conn.close()
    return dict(row) if row else None


# ── Dernier ravitaillement engin ────────────

def get_dernier_rav_engin(id_engin):
    """Retourne le dernier ravitaillement enregistré pour un engin."""
    conn = get_connection()
    row = conn.execute("""
        SELECT * FROM rav_engins
        WHERE id_engin = ?
        ORDER BY date DESC, id DESC
        LIMIT 1
    """, (id_engin,)).fetchone()
    conn.close()
    return dict(row) if row else None


def insert_rav_engin(date, id_engin, index_precedent, index_actuel,
                     qte_donnee, taux_reel, norme_ref, statut,
                     commentaire="", operateur=""):
    diff = index_actuel - index_precedent
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO rav_engins
        (date, id_engin, index_precedent, index_actuel, difference_index,
         qte_donnee, taux_reel, norme_ref, statut, commentaire, operateur)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (date, id_engin, index_precedent, index_actuel, diff,
          qte_donnee, taux_reel, norme_ref, statut, commentaire, operateur))
    conn.commit()
    op_id = cursor.lastrowid
    conn.close()
    return op_id


def get_rav_engins(id_engin=None, mois=None, annee=None, statut=None):
    conn = get_connection()
    conditions = []
    params = []
    if id_engin:
        conditions.append("r.id_engin = ?")
        params.append(id_engin)
    if mois and annee:
        conditions.append("strftime('%m', r.date) = ?")
        conditions.append("strftime('%Y', r.date) = ?")
        params.extend([f"{int(mois):02d}", str(annee)])
    if statut:
        conditions.append("r.statut = ?")
        params.append(statut)
    where = ("WHERE " + " AND ".join(conditions)) if conditions else ""
    rows = conn.execute(f"""
        SELECT r.id, r.date, r.id_engin, r.index_precedent, r.index_actuel,
               r.difference_index, r.qte_donnee, r.taux_reel, r.norme_ref,
               r.statut, r.commentaire, r.operateur, e.type_engin
        FROM rav_engins r
        JOIN engins e ON r.id_engin = e.id_engin
        {where}
        ORDER BY r.date DESC, r.id DESC
    """, params).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_anomalies_engins(mois=None, annee=None):
    return get_rav_engins(statut="anomalie", mois=mois, annee=annee)


def get_norme_engin(type_engin):
    conn = get_connection()
    row = conn.execute(
        "SELECT * FROM normes_engins WHERE type_engin=?", (type_engin,)
    ).fetchone()
    conn.close()
    if row:
        return dict(row)
    return NORMES_CONSOMMATION.get(type_engin, {"norme": 20.0, "tolerance_pct": 10.0})


def update_norme_engin(type_engin, norme, tolerance_pct=10.0, min_km_L=None):
    conn = get_connection()
    conn.execute("""
        INSERT OR REPLACE INTO normes_engins (type_engin, norme, tolerance_pct, min_km_L)
        VALUES (?, ?, ?, ?)
    """, (type_engin, norme, tolerance_pct, min_km_L))
    conn.commit()
    conn.close()


def get_stats_engins_mois(mois, annee):
    """Stats par engin pour un mois donné."""
    conn = get_connection()
    rows = conn.execute("""
        SELECT
            r.id_engin,
            e.type_engin,
            COUNT(*) as nb_pleins,
            SUM(r.qte_donnee) as total_litres,
            SUM(r.difference_index) as total_index,
            SUM(CASE WHEN r.statut='anomalie' THEN 1 ELSE 0 END) as nb_anomalies
        FROM rav_engins r
        JOIN engins e ON r.id_engin = e.id_engin
        WHERE strftime('%m', r.date)=? AND strftime('%Y', r.date)=?
        GROUP BY r.id_engin
        ORDER BY e.type_engin, r.id_engin
    """, (f"{int(mois):02d}", str(annee))).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def insert_consommation_diverse(date, categorie, quantite, motif="", operateur=""):
    """Enregistre une consommation diverse ET déduit du stock."""
    conn = get_connection()
    stock = get_stock_actuel()
    stock_apres = stock - quantite   # peut être négatif (débit fournisseur direct)
    # Sortie dans ravitaillements
    conn.execute("""
        INSERT INTO ravitaillements (date, type, quantite, stock_apres, description)
        VALUES (?, 'sortie', ?, ?, ?)
    """, (date, quantite, stock_apres, f"{categorie}" + (f" — {motif}" if motif else "")))
    # Entrée dans consommations_diverses
    conn.execute("""
        INSERT INTO consommations_diverses (date, categorie, quantite, motif, operateur, stock_apres)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (date, categorie, quantite, motif, operateur, stock_apres))
    conn.commit()
    conn.close()
    recalculate_stocks()
    return stock_apres


def get_consommations_diverses(mois=None, annee=None):
    conn = get_connection()
    conditions, params = [], []
    if mois and annee:
        conditions.append("strftime('%m', date)=?")
        conditions.append("strftime('%Y', date)=?")
        params.extend([f"{int(mois):02d}", str(annee)])
    where = ("WHERE " + " AND ".join(conditions)) if conditions else ""
    rows = conn.execute(
        f"SELECT * FROM consommations_diverses {where} ORDER BY date DESC, id DESC",
        params
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def delete_rav_engin(id_rav):
    """Supprime un ravitaillement engin et recalcule le stock."""
    conn = get_connection()
    row = conn.execute("SELECT * FROM rav_engins WHERE id=?", (id_rav,)).fetchone()
    if row:
        row = dict(row)
        id_engin = row.get("id_engin", "")
        conn.execute("""
            DELETE FROM ravitaillements WHERE rowid = (
                SELECT rowid FROM ravitaillements
                WHERE date=? AND type='sortie' AND quantite=?
                  AND description LIKE ?
                ORDER BY id LIMIT 1
            )
        """, (row["date"], row["qte_donnee"], f"Appro engin {id_engin}%"))
    conn.execute("DELETE FROM rav_engins WHERE id=?", (id_rav,))
    conn.commit()
    conn.close()
    recalculate_stocks()


def update_rav_engin(id_rav, date, qte_donnee, commentaire, statut):
    """Modifie date, quantité, commentaire et statut d'un ravitaillement engin."""
    conn = get_connection()
    old = dict(conn.execute("SELECT * FROM rav_engins WHERE id=?", (id_rav,)).fetchone())
    conn.execute("""
        UPDATE rav_engins
        SET date=?, qte_donnee=?, commentaire=?, statut=?
        WHERE id=?
    """, (date, qte_donnee, commentaire, statut, id_rav))
    # Mettre à jour la sortie stock associée
    conn.execute("""
        UPDATE ravitaillements SET date=?, quantite=?, description=?
        WHERE rowid = (
            SELECT rowid FROM ravitaillements
            WHERE date=? AND type='sortie' AND quantite=?
              AND description LIKE ?
            ORDER BY id LIMIT 1
        )
    """, (date, qte_donnee,
          f"Appro engin {old['id_engin']}" + (f" — {commentaire}" if commentaire else ""),
          old["date"], old["qte_donnee"], f"Appro engin {old['id_engin']}%"))
    conn.commit()
    conn.close()
    recalculate_stocks()


def delete_consommation_diverse(id_div):
    """Supprime une consommation diverse et la sortie stock associée."""
    conn = get_connection()
    row = conn.execute(
        "SELECT * FROM consommations_diverses WHERE id=?", (id_div,)
    ).fetchone()
    if row:
        row = dict(row)
        conn.execute("""
            DELETE FROM ravitaillements WHERE rowid = (
                SELECT rowid FROM ravitaillements
                WHERE date=? AND type='sortie' AND quantite=?
                  AND description LIKE ?
                ORDER BY id LIMIT 1
            )
        """, (row["date"], row["quantite"], f"{row['categorie']}%"))
    conn.execute("DELETE FROM consommations_diverses WHERE id=?", (id_div,))
    conn.commit()
    conn.close()
    recalculate_stocks()


def update_consommation_diverse(id_div, date, categorie, quantite, motif):
    """Modifie une consommation diverse."""
    conn = get_connection()
    old = dict(conn.execute(
        "SELECT * FROM consommations_diverses WHERE id=?", (id_div,)
    ).fetchone())
    conn.execute("""
        UPDATE consommations_diverses
        SET date=?, categorie=?, quantite=?, motif=?
        WHERE id=?
    """, (date, categorie, quantite, motif, id_div))
    desc = f"{categorie}" + (f" — {motif}" if motif else "")
    conn.execute("""
        UPDATE ravitaillements SET date=?, quantite=?, description=?
        WHERE rowid = (
            SELECT rowid FROM ravitaillements
            WHERE date=? AND type='sortie' AND quantite=?
              AND description LIKE ?
            ORDER BY id LIMIT 1
        )
    """, (date, quantite, desc,
          old["date"], old["quantite"], f"{old['categorie']}%"))
    conn.commit()
    conn.close()
    recalculate_stocks()


def toggle_user_actif(user_id):
    conn = get_connection()
    conn.execute(
        "UPDATE utilisateurs SET actif = CASE WHEN actif=1 THEN 0 ELSE 1 END WHERE id=?",
        (user_id,)
    )
    conn.commit()
    conn.close()


def delete_user(user_id):
    conn = get_connection()
    conn.execute("DELETE FROM utilisateurs WHERE id=?", (user_id,))
    conn.commit()
    conn.close()


def backup_database():
    import shutil
    from datetime import datetime
    backup_dir = os.path.join(BASE_DIR, "backups")
    os.makedirs(backup_dir, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    dest = os.path.join(backup_dir, f"carburant_backup_{timestamp}.db")
    shutil.copy2(DB_PATH, dest)
    # Garder seulement les 10 dernières sauvegardes
    backups = sorted([f for f in os.listdir(backup_dir) if f.endswith(".db")])
    for old in backups[:-10]:
        os.remove(os.path.join(backup_dir, old))
    return dest
