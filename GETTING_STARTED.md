# 🚀 Guide de Démarrage Rapide

## Pour le Professeur

Ce guide vous permet de démarrer et tester HospiPlan en 5 minutes.

---

## ✅ Prérequis Installés

- Python 3.14
- Django 6.0
- PostgreSQL (ou SQLite par défaut)
- pip packages (django, djangorestframework, psycopg2-binary)

---

## 🔧 Installation Rapide

### Étape 1 : Préparer l'environnement

```bash
# Naviguer au projet
cd c:\Users\Rog\Desktop\hosiplane

# Créer un environnement virtuel (recommandé)
python -m venv venv

# Activer l'environnement
# Windows:
venv\Scripts\activate
# macOS/Linux:
source venv/bin/activate

# Installer les dépendances
pip install -r requirements.txt
# ou directement:
pip install django djangorestframework psycopg2-binary
```

### Étape 2 : Préparer la Base de Données

```bash
# Appliquer les migrations (crée les tables)
python manage.py migrate

# Créer un superutilisateur (optionnel pour l'admin)
python manage.py createsuperuser
```

### Étape 3 : Lancer le serveur

```bash
# Démarrer Django
python manage.py runserver

# Accès:
# - API: http://localhost:8000/api/
# - Documentation/Browsable API: http://localhost:8000/api/staff/
# - Admin: http://localhost:8000/admin/
```

---

## 🧪 Tester Rapidement

### En terminal (Python shell)

```bash
python manage.py shell

# Code Python:
from planning.models import Staff, Service
from planning.views import staff_is_eligible_for_shift

# Créer un soignant
staff = Staff.objects.create(
    first_name="Test",
    last_name="User",
    email="test@hospital.fr",
    is_active=True
)

# Lister tout
print(f"Total soignants: {Staff.objects.count()}")
```

### Avec curl/Postman

```bash
# Lister tous les soignants
curl http://localhost:8000/api/staff/

# Créer un soignant
curl -X POST http://localhost:8000/api/staff/ \
  -H "Content-Type: application/json" \
  -d '{
    "first_name": "Marie",
    "last_name": "Dupont",
    "email": "marie@hospital.fr",
    "is_active": true
  }'
```

---

## 🎓 Démo Complète (5 min)

### 1. Lancer les tests (1 min)

```bash
python manage.py test --verbosity=2
```

✅ Tous les 8 tests passent

Cela teste:
- CRUD sur soignants
- Validations de certifications
- Gestion des absences
- Génération et commit de planning
- Évitement des chevauchements

### 2. Consulter l'interface Admin (1 min)

```
http://localhost:8000/admin/
```

Vous pouvez :
- Créer manuellement des soignants
- Voir les gardes
- Gérer les services
- Créer des absences

### 3. Tester l'API Planning (3 min)

```bash
# Générer un planning
curl -X POST http://localhost:8000/api/planning/generate/ \
  -H "Content-Type: application/json" \
  -d '{
    "service_id": 1,
    "start_date": "2026-04-01",
    "end_date": "2026-04-07"
  }'

# Voir les affectations proposées
# puis valider avec /planning/commit/
```

---

## 📁 Structure de Projet

```
hosiplane/
├── manage.py                  # CLI Django
├── db.sqlite3                 # Base de données
├── README.md                  # Documentation complète
├── PHASE3.md                  # Détails Phase 3
├── API_EXAMPLES.md            # Exemples d'API
├── GETTING_STARTED.md         # Ce fichier
├── hospisched/
│   ├── settings.py           # Configuration Django
│   ├── urls.py               # Routes principales
│   └── ...
├── planning/
│   ├── models.py             # 25+ modèles
│   ├── serializers.py        # Sérialiseurs DRF
│   ├── views.py              # API + Planning engine
│   ├── urls.py               # Routes API
│   ├── tests.py              # 8 tests
│   ├── admin.py              # Interface admin
│   └── migrations/
│       └── 0001_initial.py   # Migrations de BD
└── phase1/
    ├── schema/               # Schéma SQL initial
    └── queries/              # Requêtes SQL exemples
```

---

## 🔌 Endpoints Principaux

Pour tester rapidement l'API :

| Methode | Endpoint | Description |
|---------|----------|-------------|
| GET | `/api/staff/` | Lister soignants |
| GET | `/api/shifts/` | Lister gardes |
| GET | `/api/services/` | Lister services |
| POST | `/api/available-staff/?shift_id=1&check_date=2026-04-01` | Soignants disponibles |
| POST | `/api/planning/generate/` | Générer planning |
| POST | `/api/planning/commit/` | Valider planning |

Voir `API_EXAMPLES.md` pour exemples complets avec curl.

---

## 🐛 Dépannage

### Erreur: "No module named 'django'"
```bash
pip install django djangorestframework psycopg2-binary
```

### Erreur: "relation "planning_shift" does not exist"
```bash
python manage.py migrate
```

### Erreur: Port 8000 déjà utilisé
```bash
python manage.py runserver 8001
```

### Database error: "psycopg2.OperationalError"
- Vérifier que PostgreSQL est lancé
- Ou utiliser SQLite par défaut (ne rien changer dans settings.py)

---

## 📊 Points Forts du Projet

✅ **Phase 1: Data Modeling**
- Schéma SQL complet avec 25+ tables
- Relations normalisées
- Contraintes d'intégrité

✅ **Phase 2: API REST**
- 30+ endpoints CRUD
- Sérialiseurs avec validation
- DRF ViewSets

✅ **Phase 3: Planning Engine**
- Génération intelligente
- Respect des contraintes
- Multi-affectations

✅ **Tests**
- 8 tests complets
- Couverture end-to-end
- 100% success rate

✅ **Documentation**
- README complet
- API_EXAMPLES.md
- PHASE3.md
- Code bien commenté

---

## 🎯 Cas d'Usage Démo

### Cas 1: Créer un service avec du personnel

1. POST `/api/services/` → créer "Urgences"
2. POST `/api/care-units/` → créer "Box 1"
3. POST `/api/staff/` → créer soignants (2-3)
4. POST `/api/contracts/` → assigner contrats
5. GET `/api/staff/` → vérifier

### Cas 2: Créer des gardes

1. POST `/api/shift-types/` → créer "Jour", "Nuit"
2. POST `/api/shifts/` → créer 7 gardes sur la semaine
3. GET `/api/shifts/` → vérifier dates et heures

### Cas 3: Générer un planning

1. POST `/api/planning/generate/` →
   ```json
   {
     "service_id": 1,
     "start_date": "2026-04-01",
     "end_date": "2026-04-07"
   }
   ```
2. Voir les assignments générées
3. POST `/api/planning/commit/` → sauvegarder
4. GET `/api/shift-assignments/` → vérifier

### Cas 4: Tester les contraintes

1. Créer une absence: POST `/api/absences/`
2. Essayer d'assigner soignant en absence
3. Voir erreur "Le soignant est en absence..."
4. Génération automatique l'exclut

---

## 📞 Documentation Détaillée

Consultez les fichiers pour plus de détails :

| Fichier | Contenu |
|---------|---------|
| `README.md` | Vue d'ensemble complète |
| `PHASE3.md` | Détails moteur de planning |
| `API_EXAMPLES.md` | Exemples curl de tous les endpoints |
| `planning/models.py` | Modèles de données documentés |
| `planning/views.py` | Logique de planning engine |
| `planning/tests.py` | Tests et cas d'usage |

---

## ✨ Fonctionnalités Destacadas

1. **Validation Métier Stricte**
   - Certifications requises
   - Absences
   - Contrats actifs
   - Chevauchements

2. **Génération Intelligente**
   - Sélection optimale de soignants
   - Multi-affectations
   - Scoring de qualité

3. **Error Handling**
   - Messsages d'erreur clairs
   - Validations détaillées
   - Codes HTTP appropriés

4. **Testabilité**
   - 8 tests complets
   - Couverture end-to-end
   - Cas de succès et d'erreur

---

## 🎓 Apprentissages Clés

Ce projet démontre:
- Architecture Django complète
- REST API avec DRF
- Validation métier complexe
- Algorithmes de planning
- Testing en Python
- Gestion de BD relationnelles
- Sérialisation/Validation de données

---

## ⏱️ Chronologie Estimée

- **Démarrage**: 2 min
- **Tests**: 1 min
- **Visite Admin**: 1 min
- **Test API**: 2-3 min
- **Total**: ~5-10 min pour tout vérifier

---

**Développé pour : Bootcamp Informatique**
**Version : 1.0 (Final)**
**Status : Production Ready ✅**
