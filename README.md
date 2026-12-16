# School API

API REST en Python (FastAPI) pour gérer des écoles et leurs étudiants, et savoir, à l'heure où la requête arrive, quels étudiants sont à l'école et lesquels n'y sont pas.

## Installation

Prérequis : Python 3.11 ou plus.

```bash
python -m venv .venv
.venv\Scripts\activate          # Linux / macOS : source .venv/bin/activate
pip install -r requirements.txt
```

## Lancer l'API

```bash
uvicorn app.main:app --reload
```

Ouvrir http://127.0.0.1:8000 : la racine redirige vers la documentation interactive (Swagger, `/docs`). On peut y tester chaque route avec des exemples déjà remplis.

Le fuseau horaire utilisé pour le calcul de présence est `Europe/Paris` par défaut. On peut le changer avec la variable d'environnement `SCHOOL_API_TIMEZONE`.

## Lancer les tests

```bash
pytest
```

## Points d'accès

| Méthode | Route | Rôle | Succès | Erreurs |
|---|---|---|---|---|
| `GET` | `/` | Rediriger vers la documentation | `307` → `/docs` | |
| `POST` | `/school` | Créer une école | `201` + `Location` | `422` |
| `GET` | `/school` | Lister les écoles | `200` | |
| `GET` | `/school/{school_id}` | Consulter une école | `200` | `404` |
| `POST` | `/school/{school_id}/student` | Inscrire un étudiant | `201` + `Location` | `404`, `422` |
| `GET` | `/school/{school_id}/student` | Lister les étudiants | `200` | `404` |
| `GET` | `/school/{school_id}/student/{student_id}` | Consulter un étudiant | `200` | `404` |
| `GET` | `/school/{school_id}/in` | Étudiants à l'école maintenant | `200` | `404` |
| `GET` | `/school/{school_id}/out` | Étudiants hors de l'école maintenant | `200` | `404` |

- `201 Created` : l'en-tête `Location` donne l'URL de la ressource créée.
- `404 Not Found` : école ou étudiant inconnu, avec `{"detail": "..."}`.
- `422 Unprocessable Entity` : corps invalide (champ manquant ou inconnu, nom vide, semaine incomplète, horaires incohérents).

### Navigation par liens (HATEOAS)

Chaque école et chaque étudiant renvoyé contient un objet `links` avec les URLs des ressources liées. On peut parcourir toute l'API en suivant ces liens, sans connaître les routes à l'avance.

`GET /school/1`

```json
{
  "id": 1,
  "name": "EPSI",
  "links": {
    "self": "http://127.0.0.1:8000/school/1",
    "students": "http://127.0.0.1:8000/school/1/student",
    "in": "http://127.0.0.1:8000/school/1/in",
    "out": "http://127.0.0.1:8000/school/1/out"
  }
}
```

Un étudiant a les liens `self` (sa fiche) et `school` (son école).

### Créer un étudiant

`POST /school/1/student`

```json
{
  "first_name": "Ada",
  "last_name": "Lovelace",
  "schedule": [
    {"day": "monday",    "arrival": "08:30", "departure": "17:00"},
    {"day": "tuesday",   "arrival": "08:30", "departure": "17:00"},
    {"day": "wednesday", "arrival": "08:30", "departure": "12:00"},
    {"day": "thursday",  "arrival": "08:30", "departure": "17:00"},
    {"day": "friday",    "arrival": "08:30", "departure": "16:00"},
    {"day": "saturday",  "arrival": null,    "departure": null},
    {"day": "sunday",    "arrival": null,    "departure": null}
  ]
}
```

### Présence

`GET /school/1/out`, un lundi à 10h00 :

```json
{
  "at": "2026-12-14T10:00:00+01:00",
  "count": 2,
  "students": [
    {
      "id": 2, "first_name": "Bob", "last_name": "Martin", "status": "not_arrived",
      "links": {"self": "http://127.0.0.1:8000/school/1/student/2", "school": "http://127.0.0.1:8000/school/1"}
    },
    {
      "id": 3, "first_name": "Chloé", "last_name": "Durand", "status": "left",
      "links": {"self": "http://127.0.0.1:8000/school/1/student/3", "school": "http://127.0.0.1:8000/school/1"}
    }
  ]
}
```

## Règles métier

- Le `schedule` contient exactement 7 jours, chacun une seule fois, dans n'importe quel ordre. Il est identique chaque semaine.
- Un étudiant est **à l'école** si `arrival <= heure < departure` le jour de la semaine courant. L'heure d'arrivée est incluse, l'heure de départ exclue.
- Sinon il est **hors de l'école**, et `status` dit pourquoi : `not_arrived` (pas encore arrivé), `left` (déjà parti) ou `day_off` (pas de cours ce jour-là).
- Un jour sans cours se déclare avec `arrival` et `departure` à `null`. Renseigner un seul des deux est refusé, tout comme `arrival >= departure`.
- L'heure utilisée est celle de réception de la requête, renvoyée dans `at`.

## Architecture

```
app/
├── main.py                  # assemble les couches, gère les erreurs 404
├── clock.py                 # horloge système / horloge figée
├── api/
│   ├── routes.py            # couche HTTP : routes, codes de statut, en-têtes
│   ├── schemas.py           # contrat JSON : validation des entrées, format des sorties
│   ├── links.py             # construction des liens HATEOAS
│   └── dependencies.py      # injection du service dans les routes
├── services/
│   └── school_service.py    # cas d'utilisation
├── domain/
│   ├── models.py            # règles métier (emploi du temps, présence)
│   └── errors.py            # erreurs métier
└── repositories/
    ├── base.py              # interfaces de stockage
    └── memory.py            # implémentation en mémoire
tests/
├── test_domain.py           # tests unitaires des règles métier
└── test_api.py              # tests de l'interface REST
```

Les dépendances vont dans un seul sens : `api → services → domain`. Le domaine ne connaît ni FastAPI ni le stockage.

- **Le domaine porte les règles.** La cohérence des horaires et la complétude de la semaine sont vérifiées dans `domain/models.py`. Les schémas d'entrée les réutilisent, donc une règle non respectée devient automatiquement une erreur `422`.
- **Le stockage est interchangeable.** Le service dépend des interfaces de `repositories/base.py`. Passer à SQLite demanderait une nouvelle implémentation, sans toucher au reste.
- **L'horloge est injectée.** Le service lit l'heure via un objet `Clock`. En test, on lui passe une `FixedClock` : les résultats de `/in` et `/out` ne dépendent plus de l'heure à laquelle on lance les tests.

## Limites

- Les données sont stockées en mémoire et perdues à chaque redémarrage du serveur.
- Un créneau ne peut pas passer minuit (`arrival` doit être avant `departure` le même jour).
