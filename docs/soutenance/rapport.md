# ALEA — Résolution vérifiable d’exercices de probabilités

ENSA Khouribga · MGSI

## Résumé

ALEA étudie la contribution du calcul déterministe, de la recherche
documentaire et du contrôle des plans à la résolution d’exercices de
probabilités. Un modèle de langage propose la modélisation. Des outils
mathématiques typés exécutent le calcul. Les résultats sont accompagnés des
hypothèses, des références disponibles et d’une trace. Le projet distingue
la validité d’un calcul, la justesse de l’interprétation et la qualité de
l’explication.

## Quatre applications du moteur

| Chapitre | Exemple et calcul | Résultat |
| --- | --- | --- |
| Dénombrement | Choisir 3 objets distincts parmi 8, sans ordre ni remise. Le moteur calcule C(8,3). | 56 |
| Probabilités | Dé équilibré, événement {5,6}. On divise les deux issues favorables par les six issues de l’univers. | 1/3 |
| Variable discrète | Gain net de +1 ou −1. Les masses valent 1/3 et 2/3, donc E(X²) = 1 et E(X) = −1/3. | Var(X) = 8/9 dollar² |
| Variable continue | Pour Z de loi normale centrée réduite, f(0) = 1/√(2π). | ≈ 0,398942, une densité |

Les quatre résultats ont été reproduits avec le profil scénarisé. La
normalisation et la répartition de la gaussienne se lisent sur deux axes
différents. La hauteur de la densité en zéro ne représente pas une masse
ponctuelle.

![Densité de la loi normale centrée réduite, échantillonnée par ALEA](figures/graph-001-pdf.png)

![Fonction de répartition de la loi normale centrée réduite](figures/graph-002-cdf.png)

## Formules et conditions d’application

En univers fini équiprobable, P(A) = |A| / |Ω|. Pour un dé équilibré, les
deux issues 5 et 6 donnent P({5,6}) = 2/6 = 1/3. Pour un dé biaisé, on a
besoin des masses des deux faces. Si le gain net vaut 1 sur ces deux
issues et −1 ailleurs, E(X) = −1/3 et Var(X) = E(X²) − E(X)² = 8/9.
Les masses et les moments de cet exemple sont rationnels et calculés
exactement.

Le conditionnement P(A | B) = P(A ∩ B) / P(B) exige P(B) > 0. La formule
de Bayes calcule la probabilité a posteriori d’une hypothèse à partir
d’une partition, des probabilités a priori et des vraisemblances. Pour une
variable continue, la densité en un point et la probabilité d’un
intervalle sont des grandeurs distinctes. Les résultats transcendants
utilisent des approximations signalées.

## Architecture et reproductibilité

L’énoncé entre par la CLI ou l’interface locale. Le corpus est interrogé
par BM25. Le modèle produit un plan borné contenant des arguments et
d’éventuelles références entre étapes. La validation vérifie les types,
les domaines et l’autorisation des outils. Le registre exécute le calcul
et la CLI ou le navigateur présente la trace et exporte le contrat
solution 1.0. Les notes et les outils peuvent être désactivés séparément.
Les interfaces conversationnelles transmettent un suffixe borné de tours
précédents au planificateur. L’interface affiche combien de tours ont été
fournis. Les plans sont validés avant l’affichage du résultat, même lorsque
le fournisseur transmet leurs fragments en continu. Le scénario hors ligne
du gain au dé montre une question de suivi sur la variance et restitue 8/9.

Le jeu de référence comporte 204 problèmes primaires répartis en 56
familles, huit variantes et seize défis. La partition de développement
contient 122 problèmes primaires, et la partition de test en contient 82.
Les clés restent dans l’évaluateur. Les 137 cibles numériques primaires
utilisent une égalité exacte ou une tolérance fixée par la clé. Les
preuves, les graphiques et les comportements de clarification reposent
sur des rubriques de revue. Les références de cours restent provisoires.
[Jeu de référence](../../data/evaluation/reference-v1/README.md)

Le générateur de développement Moulinette complète ce jeu sans le modifier.
Sa matrice couvre 91 familles mathématiques (75 tâches scalaires du registre
et 16 compositions multi-étapes), 58 concepts et les quatre chapitres : 13
familles de dénombrement, 24 de probabilités, 24 de lois discrètes et moments,
et 30 de lois continues. Chaque référence générée est recalculée par un oracle
indépendant du registre et du moteur ALEA. Cinq tailles reproductibles sont
disponibles : 8, 100, 500, 1 000 et 5 000 questions, équilibrées entre
chapitres. Ces variantes et compositions servent au développement ; elles ne
constituent ni un jeu de test indépendant ni une mesure d’exactitude du
modèle. La matrice, les distributions par difficulté et les commandes figurent
dans [le dossier Moulinette](../moulinette.md).

## Mesures de recherche documentaire

Les deux expériences ont traité les mêmes 122 problèmes primaires de
développement, avec quatre concepts, six outils candidats et 1 600 unités
de contexte. La comparaison Naive Bayes utilise cinq plis par famille.
La comparaison des deux variantes de BM25 parcourt directement les 122
questions, sans apprentissage.

| Méthode sur 122 problèmes | Rappel moyen des concepts | Rappel moyen des outils associés |
| --- | ---: | ---: |
| BM25 | 74,59 % | 52,60 % |
| Balanced BM25 | 71,04 % | 69,54 % |
| Naive Bayes | 0,00 % | 0,00 % |
| Naive Bayes avec première place réservée à BM25 | 46,58 % | 33,47 % |

Le classement Naive Bayes a été évalué en cinq plis par famille. Les
classes absentes des plis d’apprentissage et l’éviction de candidats BM25
limitent son rappel. La variante Balanced BM25 alterne notes et outils à
budget identique. Sur les 24 questions du pilote, l’association aux outils
passe de 49,31 % à 65,97 % au budget de 1 600 unités, tandis que le rappel
des concepts passe de 70,83 % à 61,11 %. Les deux variantes donnent les
mêmes rappels à 2 400 unités sur ce pilote. Le rappel des outils s’appuie
sur les associations du registre. Le lien avec la réussite mathématique
reste à mesurer. [Protocole et résultats](../benchmark.md)

## Analyse probabiliste des réponses

Sur les questions primaires, on pose X = 1 si une réponse est jugée
mathématiquement correcte par revue indépendante, et X = 0 sinon.
Avec s succès sur n essais, la fréquence observée est p̂ = s/n.
Une Bernoulli de paramètre p a une espérance p et une variance p(1−p).
Le rapport calcule les valeurs descriptives en remplaçant p par p̂.
La variance d’un indicateur ne mesure pas à elle seule l’incertitude sur p̂.

La couverture rapporte les réponses aux n essais. L’exactitude sélective
rapporte les succès aux seules réponses. Les erreurs, les clarifications,
les abstentions et les échecs opérationnels ont des effectifs distincts.
La justesse du calcul automatique est séparée de la revue de l’interprétation.
Les comparaisons utilisent les mêmes questions. On moyenne les écarts par
famille, puis on rééchantillonne les familles pour un intervalle descriptif
lorsque plusieurs familles fournissent des paires. L’expérience est
exploratoire. En l’absence de campagne authentifiée et revue, ces quantités
de performance restent indisponibles.

## Estimation et décision

Sous un modèle Beta–Bernoulli à taux commun, des réponses indépendantes
conditionnellement au taux actualisent la loi Beta(α, β) en
Beta(α+s, β+f), où s et f comptent les succès et les échecs revus. La
procédure sélectionne une observation par famille et évalue chaque
prévision sur un pli tenu à l’écart. Le score de Brier compare les
prévisions à une fréquence de référence obtenue sur l’apprentissage.
Des effectifs insuffisants produisent une absence d’estimation.
Le rejeu hors pli compare les pertes réalisées à celles d’une politique
qui accepte toutes les propositions revues. Sans prévision disponible,
le rejeu conserve l’action d’origine. Le rapport indique la couverture
des prévisions et les abstentions recommandées.

La comparaison optionnelle des pertes utilise
E[L | répondre] = p L_correct + (1−p) L_incorrect, et une perte fixe
pour l’abstention. En cas d’égalité, la recommandation est l’abstention.
La recommandation est journalisée séparément et le solveur conserve sa
réponse. À ce stade, les vérifications d’intégration utilisent des
annotations synthétiques. Aucune calibration réelle n’est établie.

Dans l’exemple illustratif de l’application, 8 succès et 2 échecs partant
de Beta(1,1) donnent Beta(9,3) et une moyenne de 3/4. Avec des pertes de
0 pour une réponse correcte, 4 pour une erreur et 1 pour une abstention,
les deux pertes attendues valent 1. La règle donne l’abstention à égalité.
Ces dix observations sont des données d’illustration.
[Modèle et limites](../probabilistic-reasoning.md)

## Limites et expérience suivante

L’audit numérique ne démontre pas que l’énoncé a été correctement
compris. La séparation par famille réduit le risque de duplication sans
garantir l’absence de contamination. Le programme académique officiel
reste à rapprocher des sources autorisées. Pour estimer la fiabilité,
exécuter les cinq bras A–E sous un fournisseur autorisé avec paramètres
gelés, faire revoir les réponses sur les rubriques, puis analyser au
niveau des familles. Rapporter séparément les échecs opérationnels, les
abstentions et les erreurs mathématiques. Les observations diagnostiques
du fournisseur sont distinctes d’un essai apparié.
[État de vérification](../FINAL_STATUS.md)

## Laboratoires de soutenance

La vue locale **Tests automatisés** compte les résultats à partir des
événements de pytest. La vue **Expériences** utilise le même ordonnanceur
apparié que le protocole en ligne de commande et sauvegarde chaque essai
terminé avant de mettre à jour l’interface. La sélection courte compare
A et E sur cinq exercices de développement. Les résultats numériques
automatiques et les résultats revus sont affichés avec des périmètres
distincts. Les intervalles de comparaison rééchantillonnent les familles
lorsque l’effectif le permet. La vue **Fiabilité** permet de modifier
l’exemple pédagogique, de comparer les densités bêta et de voir le seuil
où répondre et s’abstenir ont la même perte.

La somme hypergéométrique pour cinq tirages parmi huit boules rouges et six
bleues donne P(X ≥ 3) = (840 + 420 + 56)/2002 = 94/143. Les exercices utilisés
en développement et les retours manuels ne constituent pas des observations
indépendantes du jeu de test. Le dernier contrôle d’accès Groq s’est arrêté
localement faute de clé autorisée disponible.

## Tutoriel et évaluation de la conversation

Le mode tuteur présente les définitions, des exemples et des exercices
guidés. Pour la loi binomiale, l’élève peut changer le nombre d’essais
tout en conservant la probabilité de succès et l’événement demandé.
L’énumération des suites binaires offre une seconde démonstration sur
les petits cas. Les indices restent progressifs. La correction compare
une réponse rationnelle exacte au résultat vérifié.

Le pilote du tuteur est distinct de l’ablation A–D. Le modèle est évalué
sur l’accord numérique, la couverture et la consommation rapportée.
La revue du choix des hypothèses et de l’explication reste indépendante.
Dans le pilote GPT-OSS 120B archivé, 24 essais sur 32 correspondaient à
la cible numérique et 27 essais ont donné une réponse. Les huit
interruptions supplémentaires ont une consommation inconnue. Le rejeu
hors ligne de la planification compacte mesure la taille des requêtes.
La comparaison des jetons et de l’accord numérique des candidats demande
des essais appariés et une revue des réponses.

`make run-local` fait fonctionner la même chaîne de validation avec
Qwen 3.5 4B installé et un service Ollama sur la boucle locale. Sur le
portable i7-8665U, le calcul vérifié de la probabilité d’obtenir 5 ou 6
avec un dé équilibré a donné 1/3 après 170,52 s au premier appel et
39,98 s lors d’une répétition identique. Le calcul déterministe de
C(12,3) a donné 220 en 0,15 s sans faire appel au modèle. Ces mesures
illustrent le coût du chargement et de l’inférence sur CPU.
[Vérification du lancement local](../FINAL_STATUS.md#local-ollama-launcher-verification)
