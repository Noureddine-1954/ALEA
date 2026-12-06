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

Le corpus de développement Moulinette étend la diversité générée à 91
familles et 58 concepts : 13 COMB, 24 PROB, 24 DISCRETE et 30 CONTINUOUS.
Chaque famille est reliée au concept, au générateur et à un calcul de
référence indépendant. Les tailles 8, 100, 500, 1 000 et 5 000 sont
reproductibles, équilibrées par chapitre et distinctes du benchmark curaté
gelé. Elles ne sont pas des mesures d’exactitude du modèle. Les commandes sont
dans [le protocole Moulinette](../moulinette.md).

La vérification historique de Phase B recensait 60 outils et 61 fiches
provisoires et rapportait 94,64 % de rappel à k=1. Avec le corpus et le
classement du gel actuel, le même diagnostic de 28 questions de
développement donne 91,07 % à k=1 et 100 % à k=4. Ces taux mesurent le
rappel des sources. Le lancement local a été vérifié avec Qwen 3.5 4B.
La comparaison appariée et la revue mathématique restent à compléter.
[Mesures du lancement local](../FINAL_STATUS.md#local-ollama-launcher-verification)

## Démonstration

1. Exécuter `make setup`, puis lancer `make web ARGS='--profile mock'` et
   ouvrir `http://127.0.0.1:8765`. Introduire le passage de l’énoncé au calcul
   déterministe et à la vérification.
2. Donner des exercices dans les quatre chapitres. Utiliser les combinaisons,
   le dé équilibré, la variance du gain et la densité normale. Activer les
   graphiques sur l’exemple normal. Le bouton « Résoudre deux sous-questions »
   donne l’espérance −1/3 et la variance 8/9 du même gain.
3. Lancer `make cli ARGS='--profile mock'` puis `/demo win`. Demander « Et la
   variance du gain ? », puis montrer `/trace` et `/export`. `/demo normal`
   suivi de `/graphs` exporte les figures.
4. Dans **Tests automatisés**, lancer le groupe Mathématiques. Expliquer
   que les tests portent sur le logiciel, tandis que l’exactitude de l’agent
   exige des réponses produites et relues indépendamment.
5. Avec un accès autorisé et un quota confirmé, choisir le préréglage de
   démonstration A/E dans **Expériences**. Montrer le plafond des requêtes,
   autoriser le lancement et distinguer accord numérique, couverture et
   exactitude revue. La progression et les figures évoluent au fil des
   résultats. L’arrêt conserve les essais déjà enregistrés.
6. Expliquer l’indicateur de Bernoulli Xᵢ, sa fréquence empirique et sa
   variance p̂(1−p̂). Dans **Fiabilité**, modifier l’exemple explicite de
   succès et d’échecs, tracer les densités bêta avant et après observation,
   puis comparer les pertes attendues.
7. Présenter les mesures disponibles. Si le fournisseur est indisponible,
   conserver le calcul scénarisé, les tests et le rappel documentaire
   historique. Marquer tout artefact importé comme historique et signaler
   les résultats d’inférence et de revue encore manquants.
8. Montrer la matrice Moulinette et expliquer que les réponses de référence
   sont vérifiées hors du moteur. Distinguer les cinq tailles de corpus de
   développement des 82 questions gelées de test ; ne pas présenter les
   familles générées comme une mesure d’exactitude du modèle.

[Protocole de lancement et de reprise](../benchmark.md#local-scientific-laboratory)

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

## Séquence de tutorat hors ligne

Lancer `make run ARGS='--profile mock'` et choisir le français. Demander
« Explique-moi la loi binomiale », puis « Donne-moi un exemple »,
« Et si on répète l’expérience 11 fois ? », « Pourquoi cette formule ? »
et « Une autre méthode ? ». Proposer ensuite « Donne-moi un exercice sur
la loi binomiale sans correction », demander deux indices et soumettre
une fraction. Changer de chapitre pour montrer que les hypothèses de
l’exercice ne sont plus actives.

Ces tours montrent les explications locales et le calcul mathématique
vérifié. Pour les formulations inédites confiées au fournisseur, utiliser
le [pilote conversationnel séparé](../moulinette.md#conversational-pilot)
quand l’accès est autorisé. Présenter la courbe et le tableau réels du
pilote archivé avec leurs effectifs et le statut de revue.
