# HospiPlan - Système de Gestion de Planning Hospitalier

## Configuration locale

Ce dépôt ne contient aucun identifiant de connexion ni mot de passe de base de données.
Après avoir installé les dépendances avec `pip install -r requirements.txt`,
copiez `.env.example` vers `.env` et remplacez `DJANGO_SECRET_KEY` et
`DB_PASSWORD` par vos propres valeurs. Créez la base PostgreSQL indiquée par
`DB_NAME`, puis lancez `python manage.py migrate` et `python manage.py runserver`.
Créez votre compte administrateur avec `python manage.py createsuperuser`.

Les routes disponibles sont déclarées dans `planning/urls.py`. L'interface web
est accessible sur `/login/` et la gestion sur `/manage/`.

## Vue d'ensemble

**HospiPlan** est un système complet de gestion de planning pour les établissements hospitaliers, développé en 3 phases avec Python/Django et PostgreSQL.

### 📋 Phases du Projet

- **Phase 1** : Modèle de données SQL complet (schéma, relations, constraints)
- **Phase 2** : API REST Django avec CRUD complèt
- **Phase 3** : Moteur de génération de planning intelligent avec contraintes

---

## 🚀 Démarrage rapide

### Prérequis
- Python 3.8+
- Django 6.0
- PostgreSQL 12+
- pip (gestionnaire de packages Python)

### Installation

1. **Cloner/accéder au projet**
```bash
cd c:\Users\Rog\Desktop\hosiplane
```

2. **Créer et activer un environnement virtuel** (optionnel mais recommandé)
```bash
python -m venv venv
# Windows
venv\Scripts\activate
# macOS/Linux
source venv/bin/activate
```

3. **Installer les dépendances**
```bash
pip install django djangorestframework psycopg2-binary
```

4. **Configurer la base de données**
   - Assurez-vous que PostgreSQL est en cours d'exécution
   - Créer une base de données `hosiplane_db`
   - Mettre à jour les paramètres dans `hospisched/settings.py` :
```python
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': 'hosiplane_db',
        'USER': 'postgres',
        'PASSWORD': 'votre_mot_de_passe',
        'HOST': 'localhost',
        'PORT': '5432',
    }
}
```

5. **Appliquer les migrations**
```bash
python manage.py migrate
```

6. **Créer un superutilisateur** (optionnel)
```bash
python manage.py createsuperuser
```

### Lancement

```bash
# Démarrer le serveur Django
python manage.py runserver

# L'API sera accessible à http://127.0.0.1:8000/api/
# L'admin Django à http://127.0.0.1:8000/admin/
```

---

## 📊 Architecture & Modèles de Données

### Entités principales

| Entité | Description |
|--------|-------------|
| **Staff** | Personnel hospitalier (infirmiers, docteurs, etc.) |
| **Role** | Rôles du personnel (IDE, AS, Médecin, etc.) |
| **Specialty** | Spéccialisations (Urgences, Réanimation, etc.) |
| **Certification** | Certifications requises (ACLS, etc.) |
| **Contract** | Contrats d'emploi avec règles (CDI, CDD, horaires, etc.) |
| **Service** | Services hospitaliers (Urgences, Chirurgie, etc.) |
| **CareUnit** | Unités de soins (lits dans un service) |
| **Shift** | Créneaux de travail à pouvoir |
| **ShiftAssignment** | Affectations de soignants aux créneaux |
| **Absence** | Congés, arrêts maladie, etc. |
| **PatientLoad** | Charge patient par unité de soins |

---

## 🔌 Endpoints API

### Gestion du Personnel
```
GET    /api/staff/                           # Lister tous les soignants
POST   /api/staff/                           # Créer un soignant
GET    /api/staff/{id}/                      # Détails d'un soignant
PUT    /api/staff/{id}/                      # Modifier un soignant
DELETE /api/staff/{id}/                      # Supprimer un soignant
```

### Gestion des Rôles & Compétences
```
GET    /api/roles/                           # Lister les rôles
GET    /api/specialties/                     # Lister les spécialités
GET    /api/certifications/                  # Lister les certifications
GET    /api/staff-certifications/            # Certifications des soignants
```

### Gestion des Contrats & Services
```
GET    /api/contract-types/                  # Types de contrats
GET    /api/contracts/                       # Contrats
GET    /api/services/                        # Services hospitaliers
GET    /api/care-units/                      # Unités de soins
```

### Gestion des Gardes & Affectations
```
GET    /api/shifts/                          # Lister les gardes
POST   /api/shifts/                          # Créer une garde
GET    /api/shift-assignments/               # Affectations
POST   /api/shift-assignments/               # Affecter un soignant
```

### Gestion des Absences
```
GET    /api/absences/                        # Lister les absences
POST   /api/absences/                        # Créer une absence
GET    /api/absence-types/                   # Types d'absence
```

### 🎯 Endpoints de Planning (Phase 3)
```
POST   /api/available-staff/                 # Soignants éligibles pour une garde
POST   /api/planning/generate/               # Générer un planning
POST   /api/planning/commit/                 # Valider et sauvegarder le planning
POST   /api/planning/generate-commit/        # Générer et valider en une seule requête
POST   /api/planning/clear/                  # Effacer un planning
```

---

## 🧪 Tests

La suite complète de tests couvre tous les cas d'usage critiques :

```bash
# Exécuter tous les tests
python manage.py test

# Exécuter un test spécifique
python manage.py test planning.tests.ApiStaffTests.test_staff_list

# Avec plus de détails
python manage.py test --verbosity=2
```

### Tests inclus
- ✅ CRUD opérations sur tous les modèles
- ✅ Validation des certifications pour les gardes
- ✅ Gestion des absences et exclusions
- ✅ Génération et validation de planning
- ✅ Évitement des chevauchements de gardes
- ✅ Respect des contraintes de contrats
- ✅ Affectations multiples par garde

**Résultat actuel : 8/8 tests ✅**

---

## 🔧 Phase 3 - Moteur de Planning Intelligent

### Fonctionnalités implémentées

1. **Génération automatique de planning**
   - Sélection intelligente des soignants éligibles
   - Respect des `min_staff` et `max_staff` par garde
   - Évitement des chevauchements

2. **Validations strictes**
   - Soignant actif
   - Absence de conflit d'horaire
   - Certifications valides et à jour
   - Contrat actif pour la période
   - Permissions de travail de nuit

3. **Scoring et Pénalités**
   - Calcul du coût de planning
   - Détection des gardes non pourvues
   - Rapports détaillés des problèmes

4. **Affectations multiples**
   - Support des gardes nécessitant plusieurs soignants
   - Distribution équilibrée

### Exemple d'utilisation

```bash
# 1. Générer un planning
POST /api/planning/generate/ HTTP/1.1
Content-Type: application/json

{
  "service_id": 1,
  "start_date": "2026-04-01",
  "end_date": "2026-04-07"
}

# Réponse
{
  "from": "2026-04-01",
  "to": "2026-04-07",
  "service_id": 1,
  "assignments_count": 35,
  "unfilled_shifts": 2,
  "penalty_score": 200,
  "details": [...]
}

# 2. Valider et sauvegarder
POST /api/planning/commit/ HTTP/1.1
Content-Type: application/json

{
  "assignments": [
    {"shift_id": 1, "assigned_staff": [5, 8]},
    {"shift_id": 2, "assigned_staff": [3]}
  ]
}
```

---

## 📁 Structure du Projet

```
hosiplane/
├── hospisched/                # Configuration Django
│   ├── settings.py           # Paramètres
│   ├── urls.py               # Routes principales
│   └── wsgi.py
├── planning/                 # Application principale
│   ├── models.py             # Modèles (25+ modèles)
│   ├── serializers.py        # Sérialiseurs DRF
│   ├── views.py              # Vues API & Planning
│   ├── urls.py               # Routes API
│   ├── tests.py              # Tests (8 tests)
│   └── admin.py              # Interface admin
├── phase1/                   # Documentation Phase 1
│   ├── schema/               # Schéma SQL
│   └── queries/              # Requêtes SQL
├── manage.py                 # CLI Django
└── db.sqlite3               # Base de données (dev)
```

---

## 🛠️ Technologie Stack

| Composant | Technologie |
|-----------|------------|
| Backend | Python 3.14 + Django 6.0 |
| API | Django REST Framework |
| Base de données | PostgreSQL 12+ |
| Validation | DRF Serializers |
| Tests | Django TestCase + DRF APIClient |

---

## 📝 Fonctionnalités clés

### Phase 1 : Data Modeling ✅
- Schéma SQL complet avec 25+ tables
- Relations complètes (FK, M2M)
- Contraintes d'intégrité

### Phase 2 : API REST ✅
- 30+ endpoints CRUD
- Sérialiseurs avec validation
- ViewSets avec filtrage

### Phase 3 : Planning Engine ✅
- Génération intelligente
- Respect des contraintes
- Validations métier
- Gestion d'erreurs robuste

---

## 🔐 Sécurité

- Validation stricte de toutes les entrées
- Gestion des absences et conflits
- Respect des contrats d'emploi
- Certifications à jour obligatoires
- Audit des modifications (timestamps)

---

## 📞 Support & Documentation

Pour des détails complets sur chaque phase :
- `phase1/docs/` - Modèle de données
- `phase1/schema/` - Scripts SQL
- `planning/tests.py` - Cas de test

---

## ✨ Prochaines Améliorations Possibles

- [ ] Ajouter les temps de repos minimum entre gardes
- [ ] Équilibrage automatique des heures par soignant
- [ ] Intégration de préférences (soft constraints)
- [ ] Export PDF/Excel des plannings
- [ ] Interface web frontend
- [ ] Notifications des changements
- [ ] API de consultation du planning
- [ ] Historique des versions

---

**Développé pour : Bootcamp Informatique**
**Status : Production Prête ✅**
