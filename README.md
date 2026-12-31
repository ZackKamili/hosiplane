# HospiPlan

HospiPlan est un projet Django de gestion des plannings hospitaliers. Il permet de décrire les soignants, leurs compétences et contrats, les services et les gardes, puis de proposer des affectations en tenant compte de plusieurs contraintes. Une interface web permet de consulter les données et de générer un planning ; une API REST expose les mêmes ressources.

> **État du projet :** application de démonstration et base de travail. Le dépôt ne contient ni base de données, ni données de démonstration, ni identifiants de connexion. La configuration et les contrôles d'accès doivent être renforcés avant toute utilisation en production.

## Sommaire

- [Fonctionnement](#fonctionnement)
- [Technologies et structure](#technologies-et-structure)
- [Installation locale](#installation-locale)
- [Première utilisation](#première-utilisation)
- [Modèle de données](#modèle-de-données)
- [API REST](#api-rest)
- [Moteur de planning](#moteur-de-planning)
- [Tests](#tests)
- [Limites connues](#limites-connues)

## Fonctionnement

Le parcours principal est le suivant :

1. Créer les services et leurs unités de soins.
2. Définir les types de garde, les soignants, leurs contrats et, si nécessaire, leurs certifications et absences.
3. Créer les gardes à couvrir (date, heures, unité, effectifs minimal et maximal).
4. Demander une proposition de planning pour un service et une période.
5. Examiner la proposition, puis l'enregistrer. La génération seule ne modifie pas les affectations en base.

Les affectations enregistrées sont des objets `ShiftAssignment` reliant un soignant (`Staff`) à une garde (`Shift`). Le moteur de génération est un algorithme de sélection par ordre chronologique des gardes et par score des candidats ; il ne fait pas appel à un service d'intelligence artificielle externe.

## Technologies et structure

- **Backend :** Python, Django 6.0.3 et Django REST Framework 3.17.1.
- **Base de données :** PostgreSQL, avec le pilote `psycopg2-binary`.
- **Interface :** templates Django avec JavaScript côté navigateur.
- **Tests :** `django.test.TestCase` et client de test DRF.

```text
hosiplane/
├── .env.example                 Exemple de configuration locale
├── .gitignore                   Exclusions Git, dont .env
├── requirements.txt             Dépendances Python
├── manage.py                    Commandes Django
├── Lancer_HospiPlan.bat         Lanceur de démonstration Windows
├── hospisched/
│   ├── settings.py              Configuration Django et PostgreSQL
│   └── urls.py                  Routes racines
└── planning/
    ├── models.py                Modèles de données
    ├── serializers.py           Sérialisation et validation des affectations
    ├── views.py                 API, génération et pages web
    ├── urls.py                  Routes de l'application
    ├── admin.py                 Enregistrement des modèles dans Django Admin
    ├── migrations/              Évolution du schéma
    ├── templates/planning/      Pages de connexion, tableau et planning
    ├── tests.py                 Tests API et planning
    └── tests_phase3.py          Tests des contraintes
```

Les fichiers `PRESENTATION.md`, `PRESENTATION_FRANCAIS.md` et `GETTING_STARTED.md` sont des supports de présentation. Ce README décrit le code actuellement présent.

## Installation locale

### Prérequis

- Python **3.12 ou plus récent** ; le projet a été vérifié localement avec Python 3.14.
- PostgreSQL accessible depuis la machine.
- `git` et `pip`.

### 1. Cloner le projet et installer les dépendances

```bash
git clone https://github.com/ZackKamili/hosiplane.git
cd hosiplane
python -m venv .venv
```

Activer l'environnement virtuel :

```powershell
# Windows PowerShell
.venv\Scripts\Activate.ps1
```

```bash
# macOS ou Linux
source .venv/bin/activate
```

Installer les paquets :

```bash
python -m pip install -r requirements.txt
```

### 2. Préparer PostgreSQL

Créer une base vide et un utilisateur PostgreSQL qui peut y créer des tables. Exemple dans `psql`, à adapter à votre environnement :

```sql
CREATE USER hosiplane_user WITH PASSWORD 'choisir-un-mot-de-passe';
CREATE DATABASE hosiplane_db OWNER hosiplane_user;
```

La base et l'utilisateur PostgreSQL ne sont pas des comptes de connexion à l'interface web.

### 3. Configurer les variables locales

Copier `.env.example` vers `.env` :

```powershell
# Windows PowerShell
Copy-Item .env.example .env
```

```bash
# macOS ou Linux
cp .env.example .env
```

Modifier ensuite `.env` avec vos propres valeurs. Ce fichier est ignoré par Git.

| Variable | Rôle |
| --- | --- |
| `DJANGO_SECRET_KEY` | Clé secrète Django, unique pour cette installation ; obligatoire. |
| `DJANGO_DEBUG` | `True` pour le développement local, `False` pour un déploiement configuré. |
| `DJANGO_ALLOWED_HOSTS` | Hôtes autorisés, séparés par des virgules. |
| `DB_NAME` | Nom de la base PostgreSQL. |
| `DB_USER` | Utilisateur PostgreSQL. |
| `DB_PASSWORD` | Mot de passe de cet utilisateur. |
| `DB_HOST` | Adresse du serveur PostgreSQL. |
| `DB_PORT` | Port PostgreSQL, généralement `5432`. |

La configuration lit d'abord les variables d'environnement du système, puis les valeurs absentes dans `.env`. Une clé de développement peut être générée avec :

```bash
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

### 4. Créer les tables et un compte web

```bash
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Ouvrir ensuite [http://127.0.0.1:8000/login/](http://127.0.0.1:8000/login/) et se connecter avec le compte créé par `createsuperuser`. Le serveur lancé par `runserver` est destiné au développement local.

## Première utilisation

L'interface comporte trois accès principaux :

| Adresse | Fonction |
| --- | --- |
| `/login/` | Connexion à l'application. |
| `/manage/` | Tableau de bord et consultation des données. |
| `/` ou `/home/` | Personnel, génération du planning et affectations enregistrées. |
| `/admin/` | Administration Django des modèles. |
| `/api/` | Racine navigable de l'API REST. |

Le tableau `/manage/` affiche les données via l'API. Pour constituer un jeu de données initial, le chemin le plus simple est `/admin/`. Créer, dans l'ordre : un service, une unité de soins, un type de garde, un type de contrat, un soignant et son contrat, puis une garde. Ajouter les certifications requises et détenues si la garde en exige. Un compte `User` Django peut être associé à un `Staff`, mais ce lien est facultatif dans le modèle.

La page `/` permet de choisir un service et des dates, de générer une proposition, puis de l'enregistrer. Elle propose également une action qui efface **toutes** les affectations enregistrées. Cette action est globale, sans filtre par service ou date.

## Modèle de données

Les modèles métier sont définis dans `planning/models.py`. Voici leurs principaux groupes et relations :

| Domaine | Modèles | Utilité |
| --- | --- | --- |
| Personnel | `Staff`, `Role`, `StaffRole` | Identité et rôles des soignants. |
| Compétences | `Specialty`, `StaffSpecialty`, `Certification`, `CertificationDependency`, `StaffCertification` | Spécialités et certifications, avec dates d'obtention et d'expiration. |
| Contrats | `ContractType`, `Contract` | Période de contrat, limite hebdomadaire, autorisation des nuits et charge contractuelle. |
| Indisponibilités | `AbsenceType`, `Absence`, `Preference` | Absences et préférences ; certaines préférences peuvent bloquer une affectation. |
| Organisation | `Service`, `CareUnit`, `ServiceStatus`, `StaffServiceAssignment` | Services, unités, état et rattachement du personnel. |
| Activité | `PatientLoad`, `StaffLoan` | Charge en patients et prêts de personnel entre services. |
| Planning | `ShiftType`, `Shift`, `ShiftRequiredCertification`, `ShiftAssignment`, `Rule` | Types de garde, besoins, affectations et paramètres de règles. |

Une garde appartient à une unité de soins, qui appartient à un service. `min_staff` et `max_staff` indiquent l'effectif demandé pour cette garde. `ShiftRequiredCertification` associe les certifications exigées à une garde. Une contrainte d'unicité empêche de créer deux fois la même paire garde/soignant en base.

Les modèles `AuthUser` et `AuthGroup` visibles dans `models.py` sont des références non gérées aux tables d'authentification Django. Le compte web utilisé par `Staff.user` est le modèle `django.contrib.auth.models.User`.

## API REST

Les ressources ci-dessous sont enregistrées avec des `ModelViewSet` DRF. Chaque préfixe fournit les opérations usuelles de liste, détail, création, modification et suppression : `GET /api/<préfixe>/`, `GET /api/<préfixe>/<id>/`, `POST`, `PUT/PATCH` et `DELETE`.

| Préfixe `/api/…/` | Ressource |
| --- | --- |
| `staff/`, `roles/`, `staff-roles/` | Personnel et rôles. |
| `specialties/`, `staff-specialties/` | Spécialités. |
| `certifications/`, `certification-dependencies/`, `staff-certifications/` | Certifications. |
| `contract-types/`, `contracts/` | Types et périodes de contrat. |
| `absence-types/`, `absences/`, `preferences/` | Absences et préférences. |
| `services/`, `care-units/`, `service-statuses/` | Organisation des soins. |
| `staff-service-assignments/`, `patient-loads/`, `staff-loans/` | Rattachements, charge et prêts. |
| `shift-types/`, `shifts/`, `shift-required-certifications/` | Définition des gardes. |
| `shift-assignments/`, `rules/` | Affectations enregistrées et règles. |

Les routes spécifiques au planning sont :

| Méthode et adresse | Effet |
| --- | --- |
| `GET /api/available-staff/?shift_id=1&check_date=2026-04-01` | Retourne une liste de soignants disponibles selon les filtres de cette vue. |
| `POST /api/planning/generate/` | Calcule une proposition sans la sauvegarder. |
| `POST /api/planning/commit/` | Enregistre les affectations transmises, après validation. |
| `POST /api/planning/clear-all/` | Supprime toutes les affectations enregistrées. |

Les classes `GenerateAndCommitPlanningView` et `ClearPlanningView` existent dans `views.py`, mais ne sont **pas enregistrées** dans `planning/urls.py`. Les URL `/api/planning/generate-commit/` et `/api/planning/clear/` ne sont donc pas disponibles.

### Exemple : proposer puis enregistrer un planning

Les identifiants `service_id`, `shift_id` et `assigned_staff` ci-dessous sont illustratifs : utiliser ceux créés dans votre base.

```http
POST /api/planning/generate/
Content-Type: application/json

{
  "service_id": 1,
  "start_date": "2026-04-01",
  "end_date": "2026-04-07"
}
```

La réponse comprend `from`, `to`, `service_id`, `assignments_count`, `unfilled_shifts`, `penalty_score` et `details`. Chaque élément de `details` contient au minimum `shift_id`, `assigned_staff` et `assigned_count`. Les gardes insuffisamment pourvues incluent aussi `reason`, `needed` et `excluded_details`.

Après examen, envoyer les affectations voulues à l'endpoint de validation :

```http
POST /api/planning/commit/
Content-Type: application/json

{
  "assignments": [
    {"shift_id": 1, "assigned_staff": [5, 8]},
    {"shift_id": 2, "assigned_staff": [3]}
  ]
}
```

En cas de succès, la réponse contient le nombre d'affectations créées (`created`) et le code HTTP `201`. Une affectation invalide détectée par le sérialiseur annule la transaction. Les éléments sans `shift_id` ou `assigned_staff` et les identifiants introuvables sont ignorés par la vue de validation ; vérifier donc le résultat et les données enregistrées.

## Moteur de planning

`planning/views.py` contient le calcul de proposition. Le moteur sélectionne les gardes du service dont le début et la fin tombent dans la période demandée, puis traite chaque garde dans l'ordre de début. Il examine les soignants actifs, écarte ceux qui ne satisfont pas les contraintes, calcule un score pour les autres et retient les candidats au score le plus faible jusqu'à `max_staff` (ou `min_staff` si aucun maximum n'est défini).

Les vérifications implémentées pendant la génération portent sur :

- l'absence du soignant à la date de début de la garde ;
- le chevauchement avec une garde déjà enregistrée ou proposée ;
- un repos minimal de **12 heures par défaut**, configurable par une `Rule` de type `repos_minimal` ;
- les certifications requises, obtenues et encore valides ;
- l'existence d'un contrat actif et l'autorisation des gardes dont le type porte le nom `Nuit` ;
- les préférences marquées comme contraintes impératives ;
- le plafond d'heures hebdomadaires défini par `ContractType.max_hours_per_week`.

Le score utilisé par la génération ajoute une pénalité selon le nombre de gardes déjà attribuées et en cas de nuits consécutives ; il accorde un bonus de continuité si le soignant travaillait dans la même unité la veille. Il s'agit d'une **heuristique gloutonne**, sans garantie d'optimum global. Le `ShiftAssignmentSerializer` revalide les contraintes lors de l'enregistrement.

**Interprétation des compteurs :** `assignments_count` compte les gardes qui ont au moins un soignant proposé, et non le nombre total de personnes affectées. `unfilled_shifts` compte seulement les gardes sans aucun soignant ; une garde partiellement pourvue peut donc ne pas être comptée comme non pourvue. Examiner `assigned_count` et `needed` dans `details` avant la validation.

## Tests

`planning/tests.py` contient 8 cas sur l'API, les absences, les chevauchements et le planning. `planning/tests_phase3.py` contient 4 cas supplémentaires sur le repos, les heures et les préférences.

```bash
python manage.py check
python manage.py test planning
```

Django crée une base de test PostgreSQL pour exécuter les tests ; l'utilisateur de la base doit en avoir le droit. Lors de la vérification de ce dépôt, **9 tests sur 12 passent**. Les deux tests `test_generate_and_commit` et `test_generate_commit_clear_planning` échouent sur des URL non enregistrées (HTTP 404). `test_soft_constraints_scoring` échoue car le candidat choisi ne correspond pas à celui attendu par le test. Les tests produisent aussi des avertissements sur des dates de garde sans fuseau horaire.

## Limites connues

- L'API n'a pas de classes de permission définies dans les vues ni dans `REST_FRAMEWORK`. Les pages web demandent une connexion, mais cela ne protège pas à lui seul les endpoints API. **Ne pas exposer cette application telle quelle sur Internet.**
- `DJANGO_DEBUG=True` est prévu pour le développement local. Il faut aussi définir les hôtes autorisés, les paramètres de sécurité Django, la gestion des fichiers statiques et une politique d'accès avant un déploiement.
- La génération est une proposition fondée sur les données présentes. Elle ne crée ni gardes ni données de démonstration, et ne garantit pas une couverture complète.
- La vue `available-staff` emploie des filtres différents de ceux du moteur de génération ; son résultat ne doit pas être considéré comme une validation définitive d'affectation.
- Le champ `is_absent_today` du sérialiseur personnel utilise encore une date fixe (`2026-04-09`). Il ne représente pas toujours la date courante.
- Les supports de présentation du dépôt peuvent décrire des fonctionnalités envisagées ou d'anciennes routes. `planning/urls.py` et le code des vues constituent la référence pour l'API disponible.

## Licence

Aucune licence de réutilisation n'est actuellement incluse dans ce dépôt.
