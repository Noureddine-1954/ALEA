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

Le jeu de référence comporte 204 problèmes primaires répartis en 56
familles, huit variantes et seize défis. La partition de développement
contient 122 problèmes primaires, et la partition de test en contient 82.
Les clés restent dans l’évaluateur. Les 137 cibles numériques primaires
utilisent une égalité exacte ou une tolérance fixée par la clé. Les
preuves, les graphiques et les comportements de clarification reposent
sur des rubriques de revue. Les références de cours restent provisoires.
[Jeu de référence](../../data/evaluation/reference-v1/README.md)

## Expérience de classement

Les trois classements ont traité les mêmes 122 problèmes primaires de
développement, avec cinq plis séparés par famille. Le budget fixe quatre
concepts, six outils candidats et 1 600 unités de contexte.

| Méthode | Rappel moyen des concepts | Rappel moyen des outils associés |
| --- | ---: | ---: |
| BM25 | 74,59 % | 52,60 % |
| Naive Bayes | 0,00 % | 0,00 % |
| Naive Bayes avec première place réservée à BM25 | 46,58 % | 33,47 % |

Les cibles d’outils sont des associations de métadonnées. Elles
n’établissent pas qu’un outil est nécessaire à une solution. Le classement
statistique rencontre des classes absentes des plis d’apprentissage et
peut écarter des candidats BM25. BM25 reste le réglage par défaut. Cette
expérience mesure le rappel documentaire et n’implique aucune estimation
d’exactitude des réponses. [Protocole et résultats](../benchmark.md)

## Estimation et décision

Sous un modèle Beta–Bernoulli à taux commun, des réponses indépendantes
conditionnellement au taux actualisent la loi Beta(α, β) en
Beta(α+s, β+f), où s et f comptent les succès et les échecs revus. La
procédure sélectionne une observation par famille et évalue chaque
prévision sur un pli tenu à l’écart. Le score de Brier compare les
prévisions à une fréquence de référence obtenue sur l’apprentissage.
Des effectifs insuffisants produisent une absence d’estimation.

La comparaison optionnelle des pertes utilise
E[L | répondre] = p L_correct + (1−p) L_incorrect, et une perte fixe
pour l’abstention. En cas d’égalité, la recommandation est l’abstention.
La recommandation est journalisée séparément et le solveur conserve sa
réponse. À ce stade, les vérifications d’intégration utilisent des
annotations synthétiques. Aucune calibration réelle n’est établie.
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
