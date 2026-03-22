# GestionCarburantPro

Application desktop Python pour la gestion du carburant d'entreprise.

## Prérequis

- Python 3.10 ou supérieur
- pip

## Installation

### 1. Cloner / extraire le projet

Placez le dossier `GestionCarburantPro` où vous le souhaitez.

### 2. Installer les dépendances

```bash
pip install -r requirements.txt
```

Sur Linux/macOS :
```bash
pip3 install -r requirements.txt
```

### 3. Lancer l'application

```bash
python main.py
```

Ou sur Linux/macOS :
```bash
python3 main.py
```

## Connexion par défaut

| Login | Mot de passe | Rôle |
|-------|-------------|------|
| admin | admin123 | Administrateur |

**Changez le mot de passe après la première connexion** via les paramètres.

## Fonctionnalités

### ✅ Implémentées
- **Tableau de bord** : Stock actuel, entrées/sorties du mois, graphique 12 mois
- **Ravitaillement** : Enregistrement entrées et sorties avec validation
- **Historique** : Tableau filtrable par mois/année avec totaux
- **Rapports PDF** : Rapport mensuel complet (dossier `/rapports`)
- **Export Excel** : Export avec graphique et résumé mensuel
- **Attestation** : Document officiel d'harmonisation PDF
- **Modification/Suppression** : Édition avec recalcul automatique des stocks
- **Authentification** : 3 rôles (administrateur, opérateur, consultation)
- **Alerte stock** : Notification si stock < seuil configurable
- **Sauvegarde auto** : Copie horaire automatique dans `/backups`
- **Paramètres** : Nom entreprise, unité, seuil alerte, gestion utilisateurs
- **Navigation** : Menu latéral avec contrôle d'accès par rôle

### 🔮 À ajouter (version future)
- Génération d'exécutable `.exe` avec PyInstaller (voir ci-dessous)

## Générer un exécutable (.exe)

```bash
pip install pyinstaller
pyinstaller --onefile --windowed --name GestionCarburantPro main.py
```

## Structure du projet

```
GestionCarburantPro/
├── main.py                    # Point d'entrée
├── requirements.txt
├── carburant.db               # Base SQLite (créée au 1er lancement)
├── database/
│   └── db_manager.py          # Toutes les opérations BDD
├── services/
│   ├── stock_service.py       # Logique métier stock
│   └── report_service.py      # Génération PDF/Excel
├── ui/
│   ├── login.py               # Fenêtre de connexion
│   ├── dashboard.py           # Tableau de bord
│   ├── ravitaillement.py      # Module saisie
│   ├── historique.py          # Historique + exports
│   └── parametres.py          # Paramètres & utilisateurs
├── rapports/                  # Rapports générés (auto-créé)
└── backups/                   # Sauvegardes BDD (auto-créé)
```

## Rôles utilisateurs

| Rôle | Tableau de bord | Ravitaillement | Historique | Modifier/Supprimer | Paramètres | Gestion utilisateurs |
|------|:-:|:-:|:-:|:-:|:-:|:-:|
| Administrateur | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Opérateur | ✓ | ✓ | ✓ | ✓ | ✓ | ✗ |
| Consultation | ✓ | ✗ | ✓ | ✗ | ✗ | ✗ |
