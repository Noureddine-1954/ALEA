# Soutenance ALEA

## Problématique

ALEA étudie la résolution d’exercices universitaires de probabilités à l’aide
d’un modèle de langage, de la recherche documentaire et de calculs
déterministes. La question expérimentale porte sur la fiabilité de la
modélisation, la couverture des questions et le coût de l’inférence. On
évalue séparément l’interprétation d’un énoncé et le calcul qui en découle.

## Fondements mathématiques

Pour des issues équiprobables, on calcule la probabilité en divisant le
nombre d’issues favorables par le cardinal de l’univers. Le module distingue
les arrangements, les combinaisons, les tirages avec et sans remise. Le
conditionnement requiert une masse positive pour l’événement qui conditionne.
La formule de Bayes utilise des vraisemblances et les probabilités a priori
des cas d’une partition. Pour une loi discrète finie, l’espérance et la
variance utilisent toutes les masses normalisées. Les lois continues
distinguent densité et probabilité sur un intervalle.

Chaque outil reçoit des arguments typés et vérifie son domaine. Les
quantités rationnelles conservent leur précision entre opérations. Les
fonctions transcendantes produisent des approximations étiquetées. Une
hypothèse comme l’équiprobabilité doit être justifiée par l’énoncé.

## Architecture et recherche documentaire

```mermaid
flowchart LR
    Q[Énoncé] --> R[Recherche BM25 locale]
    R --> L[Modèle et plan JSON]
    L --> V[Validation du schéma et des références]
    V --> T[Outils déterministes]
    T --> N[Contrôles numériques]
    N --> A[Réponse, hypothèses et sources]
    V -->|Correction bornée| L
    V -->|Ambiguïté| C[Clarification ou abstention]
```

La recherche retourne des sections Markdown bilingues avec des identifiants
stables, des conditions et un statut de vérification. Le classement combine
les termes de l’énoncé et des titres. Un léger bonus favorise les notes
vérifiées parmi les résultats pertinents. Le modèle propose un plan avec
des références vers les résultats des étapes précédentes. L’orchestrateur
autorise uniquement les outils du registre retenus pour cet énoncé. Le
moteur applique les formules et la réponse présente les appels et leurs
sources. La trace contient les calculs et leurs valeurs.

## Méthode expérimentale et résultats disponibles

Les cinq conditions comparent le modèle seul, le modèle avec recherche, le
modèle avec outils, le modèle avec recherche et outils, puis le pipeline
avec corrections. On emploie les mêmes questions et réglages de génération.
Les réponses attendues reposent sur des calculs indépendants. On distingue la
couverture, la réussite globale, l’exactitude parmi les réponses et la qualité
des demandes de clarification.

La vérification historique de Phase B recensait 60 outils et 61 fiches
provisoires et rapportait 94,64 % de rappel à k=1. Avec le corpus et le
classement du gel actuel, le même diagnostic de 28 questions de
développement donne 91,07 % à k=1 et 100 % à k=4. Ces taux mesurent le
rappel des sources. La réussite mathématique, la latence et la consommation
du modèle réel restent à mesurer.

## Démonstration

1. Ouvrir `uv run --locked --offline --extra visualization python -m alea.web --profile mock`,
   puis accéder à `http://127.0.0.1:8765`.
2. Choisir les exemples des combinaisons, du dé équilibré, de la variance
   du gain et de la densité normale. Activer les graphiques pour la normale.
3. Dans la conversation sur le gain au dé, poser « Et la variance du gain ? »
   après le résultat 1/3. Lire 8/9 et ouvrir les détails de la solution.
   Choisir ensuite le dé biaisé pour montrer la demande de clarification.
4. Montrer le rappel mesuré dans Expériences et l’exemple Beta–Bernoulli
   dans Raisonnement probabiliste. Expliquer l’égalité des pertes attendues.
5. Pour une démonstration réelle, utiliser un profil autorisé uniquement
   après le diagnostic et le pilote opérationnel décrits dans le protocole.

Dans le terminal, lancer `uv run --locked --offline alea --profile mock`,
puis utiliser `/demo win`, le même suivi sur la variance, `/trace` et
`/export`. Pour exporter des figures avec l’extra de visualisation, utiliser
`/demo normal` puis `/graphs`. Les commandes `/history` et `/resume ID`
rouvrent une conversation sauvegardée. Les deux interfaces utilisent le même
moteur et bornent le contexte des tours précédents.

Préparer ces commandes de secours hors ligne avec l’environnement verrouillé.

```sh
uv run --locked --offline alea diagnose --profile mock
uv run --locked --offline alea solve --demo variance
uv run --locked --offline alea solve --demo biased
uv run --locked --offline alea solve --demo joint
```

Présenter ce mode comme scénarisé. Les plans sont fournis par les fixtures.
Les valeurs, par exemple la variance de 8/9 dollar², résultent du moteur
mathématique exécuté en direct.

## Questions possibles du jury

**Un plan valide prouve-t-il la compréhension de l’énoncé ?**  
La validation établit la structure, les domaines et certaines propriétés
numériques. L’hypothèse d’indépendance ou la signification du gain net
requiert encore un raisonnement sur l’énoncé.

**Pourquoi utiliser Fraction ?**  
Les masses rationnelles restent exactes et composables. Pour une gaussienne,
la CDF exige une approximation. Une évaluation des queues limite les pertes
de précision, mais les probabilités extrêmes peuvent devenir nulles en
virgule flottante.

**Comment éviter que le modèle mémorise l’évaluation ?**  
Séparer les familles d’exercices entre développement et test, tenir les
énoncés de test en dehors du corpus, puis geler les réglages. L’audit repère
les duplications littérales. Une revue humaine reste utile pour les
paraphrases et l’origine des questions.

**Pourquoi Kaggle et une API locale ?**  
L’API locale ou distante sert les questions interactives. Kaggle exécute
un lot fini sur GPU et retourne des artefacts d’expérience. Son démarrage
et ses quotas conviennent moins à une interaction question par question.

## Limites et suite

La confirmation du syllabus dépend du support autorisé du professeur.
Les lois jointes et la covariance restent hors du périmètre actuel. Une
inférence réelle sur un petit modèle, suivie d’une comparaison sur des
familles gelées, est nécessaire pour conclure sur la fiabilité. Vérifier
ensuite les erreurs de modélisation, la latence, les corrections et la
robustesse de la démonstration hors ligne.

## Supports actuels

- [Rapport académique](rapport.md)
- [Diapositives autonomes](diapositives.html)
- [État des vérifications](../FINAL_STATUS.md)

Ouvrir les diapositives dans un navigateur depuis le dossier du dépôt.
Le document peut être présenté hors ligne ou imprimé en PDF en format
paysage. Le diagnostic de rappel présenté dans ces supports est distinct
des mesures historiques de Phase B mentionnées ci-dessus.

Pour la répétition scénarisée, exécuter les commandes séparément.
Le dé biaisé retourne le code de sortie 2 pour une clarification.

```sh
uv run --locked --offline alea solve --profile mock --demo win --format json
uv run --locked --offline alea solve --profile mock --demo combinations --format json
uv run --locked --offline alea solve --profile mock --demo variance --format json
uv run --locked --offline --extra visualization alea solve --profile mock \
  --demo normal --graphs --sample-graphs --graph-dir runs/demo-figures
uv run --locked --offline alea solve --profile mock --demo biased --format json
```

Les valeurs observées sont 1/3, 56, 8/9 et une densité d’environ 0,398942.
Pour le dé biaisé, le solveur demande les probabilités manquantes.
