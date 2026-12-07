<p align="center"><img src="assets/logo.svg" width="260" alt="ALEA"></p>

# ALEA

[Read in English](README.md)

**Agent Logique d’Évaluation de l’Aléatoire** est un projet académique de
probabilités à l’ENSA Khouribga. Il transforme les exercices en français ou
en anglais en plans structurés, exécute les calculs autorisés et présente une
démonstration vérifiable. Le laboratoire scientifique applique les
probabilités à l’évaluation de la fiabilité du système complet.

## Démarrage rapide

Pour le mode local, utilisez Git, Make et un navigateur sous Linux
(x86-64 ou ARM64) ou macOS 14 ou ultérieur. Sous Windows, utilisez un clone
dans WSL2. Le premier lancement nécessite Internet, `curl` ou `wget` si
uv manque et plusieurs Go d’espace disque.

```sh
git clone https://github.com/Noureddine-1954/ALEA.git
cd ALEA
make run-local
```

Ouvrez `http://127.0.0.1:8765`. La commande prépare au besoin uv, Python 3.14,
l’environnement Python verrouillé et Ollama, puis télécharge `qwen3.5:4b`
s’il manque. Les outils installés par ALEA restent dans `.cache/local` et le
modèle dans le cache habituel d’Ollama. L’inférence tourne sur votre machine
sans clé API ni droits administrateur. [Version d’Ollama](https://github.com/ollama/ollama/releases/tag/v0.40.21) · [Modèle par défaut](https://ollama.com/library/qwen3.5:4b)

| Fournisseur | Première utilisation |
| --- | --- |
| Passerelle publique | `make run` sélectionne l’inférence hébergée lors d’une nouvelle installation. [Guide de la passerelle](docs/gateway.md) |
| Groq direct | Exécutez `make configure` avec une clé personnelle neuve et votre propre quota. |
| Ollama | `make run-local` prépare les composants manquants et lance l’inférence locale. |
| llama.cpp | Démarrez un serveur llama.cpp autorisé sur `127.0.0.1:8080` et sélectionnez `local`. |
| Démonstration hors ligne | Lancez `make run ARGS='--profile mock'` pour les plans scénarisés clairement identifiés. |

`make setup` reste disponible pour vérifier le projet hors ligne après
installation des dépendances. Le profil enregistré et les options explicites
restent prioritaires. `make run` et `make setup` exigent `uv` et Python 3.11
ou ultérieur. [Installation de uv](https://docs.astral.sh/uv/getting-started/installation/)

L’installation a été exercée sur Fedora Linux 43 avec CPython 3.14.10.
Le [bilan de vérification](docs/FINAL_STATUS.md) indique les contrôles et
limites exacts. Les autres plateformes restent à vérifier.

### Exécuter ALEA localement avec Ollama

Le lanceur utilise un service Ollama qui dispose déjà du modèle ou démarre
un service pour la session à partir du cache local. `make local-setup` prépare
ces composants sans ouvrir l’application. Lancez `make run-local LOCAL_OFFLINE=1`
pour exiger un démarrage à partir du cache ou
`make run-local OLLAMA_MODEL=votre-modele:tag` pour choisir un autre modèle local.
Si le port 8765 est occupé, lancez `make run-local ARGS='--port 8766'`.
La première réponse peut prendre plus de temps pendant le chargement des poids.
[Réglages locaux et mesures](docs/moulinette.md#model-efficiency-protocol)

## Utiliser ALEA

![Conversation ALEA sur ordinateur avec résultat exact](docs/soutenance/figures/release-desktop.png)

La conversation accepte les suivis et les sous-questions numérotées. Activez
**Graphiques** avant l’envoi et ouvrez **Détails de la solution** pour voir les
paramètres, la provenance, la vérification et le JSON. **Expériences** prépare
et lance les campagnes sur un modèle autorisé au démarrage. **Tests
automatisés** exécute la suite réelle et affiche la collecte, les échecs et les
sous-tests. [Thème sombre mobile](docs/soutenance/figures/release-mobile.png)
· [Vue des tests](docs/soutenance/figures/release-tests.png)

Dans `make cli`, utilisez `/help` pour les commandes, `/multiline` pour saisir
un exercice complet, `/trace` pour les détails et `/export` pour conserver le
résultat vérifié. Pour une démonstration scénarisée, utilisez
`make cli ARGS='--profile mock'` puis `/demo win`.

```sh
uv run --locked --offline --extra visualization alea solve --profile mock --demo win --format json
uv run --locked --offline --extra visualization alea inspect --profile mock
make graphs
```

Exemples de la démonstration hors ligne :

- Il existe `56` choix non ordonnés de trois objets parmi huit.
- Avec un dé équilibré, cinq ou six donne deux issues parmi six, soit `1/3`.
  Avec des gains de +1 et −1, l’espérance vaut `−1/3` et la variance `8/9`.
- La densité normale centrée réduite à zéro vaut `1/√(2π)`, soit environ
  `0,398942`. La commande graphique exporte la densité et la répartition
  en PNG et SVG.

| Commande | Rôle |
| --- | --- |
| `make setup` / `make configure` | Installer et vérifier / choisir le profil |
| `make run` / `make web` / `make cli` | Lancer ALEA / passer des options web ou terminal dans `ARGS` |
| `make run-local` / `make local-setup` | Préparer et lancer Ollama en local / le préparer sans ouvrir l’application |
| `make demo` / `make graphs` | Démonstration scénarisée / figures de la loi normale |
| `make test` / `make lint` | Tests verrouillés / typage strict, Flake8 et Ruff |
| `make benchmark` | Auditer la sélection appariée de 24 exercices hors ligne |
| `make moulinette MOULINETTE_SIZE=8` | Générer hors ligne un corpus Moulinette (`8`, `100`, `500`, `1000` ou `5000`) |
| `make moulinette-test` | Vérifier chaque famille et les corpus par oracle indépendant |
| `make moulinette-evaluate MOULINETTE_SIZE=8 AUTHORIZE=1` | Autoriser explicitement une évaluation distante A–D |
| `make moulinette-resume MOULINETTE_SIZE=8 AUTHORIZE=1` | Reprendre l’exécution depuis son checkpoint |
| `make moulinette-graphs MOULINETTE_OUTPUT=runs/moulinette-live-8` | Régénérer les SVG d’une exécution terminée |
| `make doctor` / `make remove-key` | Diagnostiquer le profil / supprimer la clé locale |
| `make clean` / `make help` | Nettoyer les caches de test et de compilation / afficher les commandes |

## Travailler avec le tuteur

Le français est la langue par défaut. L’interface permet aussi de choisir
l’anglais. Essaie `Explique-moi la loi binomiale`, puis
`Donne-moi un exemple` et `Et si on répète l’expérience 11 fois ?`.
Les questions `Pourquoi cette formule ?` et `Une autre méthode ?`
permettent de revenir sur le raisonnement.

Demande un exercice sur l’un des quatre chapitres, par exemple
`Donne-moi un exercice sur la loi binomiale sans correction`, puis
`Un indice`, `Un autre indice` et `J’ai trouvé 3/8`. Les exercices locaux
gardent le résultat masqué jusqu’à la vérification ou la correction.
Le registre mathématique et un calcul de référence indépendant vérifient
la valeur attendue. Pour un énoncé numérique inédit, le planificateur
conserve le circuit de calcul vérifié. Les figures et exports sont
disponibles lorsque la solution mathématique s’y prête.
[Évaluation et reproduction](docs/moulinette.md#conversational-pilot)

## Mathématiques et architecture

```mermaid
flowchart LR
  Q[Énoncé et contexte pertinent] --> R[Recherche de notes et outils autorisés]
  R --> P[Plan structuré proposé par le modèle]
  P --> V[Validation du plan et des conditions]
  V --> M[Calcul déterministe]
  M --> S[Résultats et démonstration]
  S --> G[Graphiques et export exact]
  S --> E[Évaluation de référence et revue indépendante]
```

Le programme provisoire couvre le dénombrement, les événements et le
conditionnement, les lois discrètes et leurs moments, et les densités et
lois continues. La recherche documentaire (RAG) récupère des notes et des
fiches d’outils sous contrôle indépendant. Le plan choisit parmi les
fonctions autorisées. La validation contrôle les références, les types,
les conditions d’application et les invariants des résultats. Les calculs
utilisent des rationnels exacts quand c’est possible et signalent les
approximations numériques. La validité de la modélisation reste à examiner
dans l’énoncé. Les figures utilisent les données typées des solutions.

[Programme et outils](docs/curriculum-audit.md) ·
[Architecture](docs/architecture.md) ·
[Contrat de solution](docs/solution-contract.md) · [Graphiques](docs/visualization.md)

## Résultats et reproduction

Le jeu de référence sépare les questions des corrigés et regroupe les
exercices proches par famille. Les modes appariés comparent A (modèle),
B (avec notes), C (avec outils), D (avec les deux ressources) et E (avec
les deux ressources et corrections bornées). Une comparaison BM25 et
Balanced BM25 est également disponible sur le développement. Avant chaque
campagne, vérifiez les nombres d’essais, de requêtes et de jetons prévus.
L’exécution distante requiert une autorisation explicite. Les profils
déclarés payants sont bloqués. Le quota doit être vérifié chez le fournisseur.

Sur 122 exercices principaux de développement, le rappel moyen des outils
associés était de **52,60 %** pour BM25 et de **69,54 %** pour Balanced BM25.
Ces chiffres décrivent la recherche documentaire. Les essais manuels
auprès d’un modèle réel sont encourageants. L’exactitude globale revue
indépendamment, la latence, la calibration et l’objectif de **95 %** relèvent
d’une campagne scientifique séparée. `make benchmark` reproduit l’audit de
sélection. Le protocole donne les commandes de lancement, de reprise, de
revue et d’export.

L’indicateur binaire de réponse correcte suit un modèle de Bernoulli.
Le laboratoire présente les fréquences empiriques et compare les résultats
par familles quand les données le permettent. Le modèle bêta–Bernoulli
actualise les estimations à partir de familles de développement revues.
Les pertes attendues comparent répondre et s’abstenir. Le mode pédagogique
affiche des données explicitement illustratives. Un ajustement validé
peut être observé sans modifier la décision du solveur.

[Protocole et ablations](docs/benchmark.md) ·
[Jeu de référence](data/evaluation/reference-v1/README.md) ·
[Probabilités et fiabilité](docs/probabilistic-reasoning.md) ·
[Soutenance](docs/soutenance/README.md)

### Couverture du corpus de développement Moulinette

Le générateur déterministe et hors ligne définit **91 familles de tâches
mathématiques** : 75 opérations scalaires autorisées et 16 compositions
multi-étapes, couvrant **58 concepts du cours**. La répartition compte
13 COMB, 24 PROB, 24 DISCRETE et 30 CONTINUOUS. Les corpus seed 42 sont
équilibrés entre les chapitres :

| Exercices | Familles | Concepts | Difficulté : intro / intermédiaire / avancée | Multi-étapes |
|---:|---:|---:|---:|---:|
| 8 | 8 / 91 | 11 / 58 | 2 / 6 / 0 | 4 |
| 100 | 86 / 91 | 57 / 58 | 19 / 69 / 12 | 16 |
| 500 | 91 / 91 | 58 / 58 | 96 / 342 / 62 | 88 |
| 1 000 | 91 / 91 | 58 / 58 | 191 / 684 / 125 | 178 |
| 5 000 | 91 / 91 | 58 / 58 | 951 / 3 414 / 635 | 888 |

`make moulinette` génère la taille choisie sans appel fournisseur.
`make moulinette-evaluate` lance l’évaluateur apparié A–D existant, mais exige
`AUTHORIZE=1`, un profil fournisseur autorisé et un quota vérifié. Pour
reprendre, conservez la taille, la graine, le profil et le dossier de sortie,
puis exécutez `make moulinette-resume`. Les graphiques proviennent des
artefacts réels de l’exécution ; `make moulinette-graphs` les régénère. Ces
familles générées servent au développement et restent séparées du jeu de test
curaté gelé. Aucun résultat d’exactitude globale n’est revendiqué sans
inférence réelle et revue indépendante. Voir la [matrice des familles](docs/moulinette-coverage.csv),
les [commandes de génération et de campagne](docs/moulinette.md) et
l’[architecture](docs/architecture.md).

## Efficacité de l’inférence

`make model-benchmark` compare les candidats avec les mêmes huit exercices
de développement dans les quatre bras A–D. Le pilote GPT-OSS 120B archivé
rapporte 64 609 jetons pour 32 essais terminés et 24 accords numériques.
Huit interruptions dues aux quotas ont une consommation inconnue. La
planification compacte optionnelle a réduit la taille des requêtes des bras
avec outils lors d’un rejeu hors ligne. Les économies en jetons et l’accord
numérique des candidats restent à mesurer en inférence réelle.
[Comparaison appariée, budgets et installation locale](docs/moulinette.md#model-efficiency-protocol)

## Configuration, confidentialité et dépannage

La priorité va des paramètres par défaut au fichier de base, au profil,
aux paramètres locaux du profil choisi, à l’environnement, puis aux options
de la ligne de commande. `--profile` prévaut sur `ALEA_PROFILE`, puis sur la
sélection enregistrée. `ALEA_CONFIG` ou `--config` sélectionne un autre fichier
de base. `GROQ_API_KEY` prévaut sur la clé enregistrée, même si la variable
est explicitement vide.

Les préférences sont dans `.alea/profile.toml`, ignoré par Git. Avec votre
accord, le profil Groq officiel utilise un fichier réservé à son propriétaire
dans `.alea/`. Conservez le dossier du projet privé. Révoquez toute clé précédemment exposée dans `.grok_api_key` ou
`.env.example` et utilisez une clé neuve. Le fichier historique est ignoré et les
copies inscrites dans l’historique Git nécessitent toujours la révocation.
Gardez toute clé hors des commandes, commits, rapports et captures. Le
fournisseur distant reçoit l’énoncé et le contexte pertinent.

En cas d’échec, vérifiez `python3 --version`, `uv --version`, l’espace disque
et l’accès à l’index de paquets, puis relancez `make setup`. L’environnement
et le cache uv résident dans `.venv/` et `.uv-cache/` dans le dépôt, y compris
sur un poste à quota limité. Ajustez `UV_CACHE_DIR` au besoin. Exécutez
`make doctor` pour les problèmes de modèle. Si le port est occupé, lancez
`make web ARGS='--port 8766'`. Les conversations du navigateur restent
locales à cette adresse. Gardez le serveur sur l’interface de bouclage.

[Référence des paramètres](config/default.toml) · [Profils](config/profiles)

## Développement et attribution

- `src/alea/mathematics` et le registre regroupent les calculs, les types
  et les contrôles. Pour exposer une fonction, ajoutez une référence, les
  conditions d’application et les tests aux bornes.
- `src/alea/agent`, `src/alea/retrieval` et `knowledge/` réunissent
  planification et documentation. Suivez la [procédure des sources autorisées](docs/knowledge.md).
- `src/alea/evaluation` et `data/evaluation` rassemblent l’évaluateur et les
  jeux figés. Respectez la provenance et la séparation par familles lors
  de l’ajout d’exercices.
- `src/alea/web_assets`, `tests/` et `docs/soutenance/` contiennent
  l’interface, les tests et les supports académiques.

Effectuez des modifications ciblées, lancez `make test` et `make lint` et
consignez les mesures dans le [suivi du projet](docs/PROGRESS.md). L’historique
Git crédite Noureddine El moutaouakkil et l’identité `Noureddine-1954`.
Les supports officiels et l’édition précise d’Ifzarne restent à rapprocher.

## Publication et licences

La version initiale proposée est **0.1.0**. La licence de publication du
code original reste à approuver. KaTeX conserve sa notice amont.
[Conditions de publication](docs/FINAL_STATUS.md#public-release-gate) ·
[Journal des changements](CHANGELOG.md) · [Contribution](CONTRIBUTING.md) · [Sécurité](SECURITY.md) · [Notices de tiers](THIRD_PARTY_NOTICES.md)

Si la passerelle renvoie HTTP 429, attendez le délai indiqué ou choisissez
un autre fournisseur autorisé. En cas d’indisponibilité, lancez
`make run ARGS='--profile mock'` pour la démonstration scénarisée.
