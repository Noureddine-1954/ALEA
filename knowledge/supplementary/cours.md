# Cours de probabilités

Le support du professeur et les autorisations de reproduction restent à confirmer.

Chaque notion aura un titre de niveau 2 de la forme `ID-STABLE — Titre`.
La fiche indiquera la provenance, la version du cours, le chapitre, la page ou
la diapositive et le statut de vérification. Elle réunira la formule, ses
conditions d’application, un exemple, un contre-exemple et les outils associés.
Une explication rédigée par le projet portera la mention « provisoire » jusqu’à
sa vérification sur le support autorisé.

Les fiches M1 ci-dessous ont été rédigées par le projet à partir du périmètre
décrit dans AGENTS.md (§§ 4, 5 et 7). Leur statut est **provisoire** pour chaque
identifiant. La version du cours, le chapitre et la page restent à vérifier.

## COMB-PRODUCT-001 — Principe multiplicatif
- Source: ALEA, note M1, AGENTS.md §§ 4–7
- Verification: provisional
- Applicability: Each partial choice admits the same number of options at the next stage.
- Formula: ∏ nᵢ


`count_product` multiplie les nombres de choix successifs. À chaque étape,
le nombre d'options doit être le même pour chaque préfixe admissible.
Trois chemises et deux vestes donnent 3 × 2 = 6 tenues si toutes les paires
sont permises. Une incompatibilité entre une chemise et une veste change le total.

## COMB-TUPLES-001 — Tirages ordonnés avec remise
- Source: ALEA, note M1, AGENTS.md §§ 4–7
- Verification: provisional
- Applicability: Each of k positions admits the same n symbols, including repeated symbols.
- Formula: n^k


`ordered_with_replacement` compte nᵏ suites de longueur k sur n symboles.
L'alphabet est identique à chaque position. Deux tirages sur trois symboles
donnent 3² = 9 suites. Interdire les répétitions change le dénombrement.

## COMB-ARRANGEMENT-001 — Arrangements et tirages ordonnés sans remise
- Source: ALEA, note M1, AGENTS.md §§ 4–7
- Verification: provisional
- Applicability: Distinct objects, order matters, 0 ≤ k ≤ n.
- Formula: n!/(n-k)!


`arrangement` compte n!/(n−k)! suites de k objets distincts choisis parmi n,
avec 0 ≤ k ≤ n. Parmi quatre candidats, il y a 4 × 3 = 12 couples
président-secrétaire. Un comité de deux membres sans rôles relève des combinaisons.

## COMB-FACTORIAL-001 — Permutations
- Source: ALEA, note M1, AGENTS.md §§ 4–7
- Verification: provisional
- Applicability: Arrange all n distinct objects, n ≥ 0.
- Formula: n! = ∏ᵢ₌₁ⁿ i


`factorial` compte n! ordres de n objets distincts, avec 0! = 1.
Trois lettres distinctes donnent six mots. Deux lettres identiques peuvent
produire le même mot après échange.

## COMB-MULTISET-001 — Permutations avec répétitions
- Source: ALEA, note M1, AGENTS.md §§ 4–7
- Verification: provisional
- Applicability: Nonnegative multiplicities of indistinguishable objects within each group.
- Formula: (Σ mᵢ)! / ∏ mᵢ!


`permutation_with_repetition` compte (Σ mᵢ)! / ∏ mᵢ! arrangements de tous
les objets de multiplicités mᵢ. Pour les anagrammes, les deux A de AAB sont indiscernables,
d'où 3!/2! = 3 mots. Les étiqueter séparément donnerait six ordres.

English terms — anagrams, words formed with repeated letters.

## COMB-COMBINATION-001 — Combinaisons et tirages sans ordre sans remise
- Source: ALEA, note M1, AGENTS.md §§ 4–7
- Verification: provisional
- Applicability: Distinct objects, order immaterial, 0 ≤ k ≤ n.
- Formula: n!/[k!(n-k)!]


`combination` compte n!/[k!(n−k)!] sous-ensembles de taille k parmi n objets
distincts, avec 0 ≤ k ≤ n. Il y a six paires parmi quatre objets. Attribuer
un premier et un deuxième rang à la paire change la formule.

## COMB-POWERSET-001 — Ensemble des parties
- Source: ALEA, note M1, AGENTS.md §§ 4–7
- Verification: provisional
- Applicability: A finite set of n distinct elements.
- Formula: 2^n


`power_set_size` compte 2ⁿ sous-ensembles d'un ensemble de n éléments.
Chaque élément peut être inclus ou exclu. Trois éléments donnent huit parties.
Imposer une taille fixe sélectionne seulement une partie de ces huit possibilités.

## COMB-BINOMIAL-001 — Binôme de Newton
- Source: ALEA, note M1, AGENTS.md §§ 4–7
- Verification: provisional
- Applicability: Integer n ≥ 0, commutative factors.
- Formula: (a+b)^n = Σ C(n,k) a^(n-k) b^k


Pour n entier positif ou nul et a, b commutatifs, le coefficient de
aⁿ⁻ᵏ bᵏ dans (a+b)ⁿ vaut C(n,k). `binomial_expansion` fournit ces coefficients
par k croissant. Pour n = 2, on obtient (1, 2, 1). Un exposant fractionnaire
ne donne en général pas de développement polynomial fini.

Chaque terme associe le coefficient C(n,k) aux exposants n−k et k.
Par exemple, le degré zéro donne le terme constant 1. Pour des facteurs
rationnels, `binomial_evaluate` calcule (a+b)ⁿ exactement à partir de leur
somme, sans construire la ligne des coefficients. Les facteurs peuvent être
négatifs ou s'annuler. Pour n > 0, une somme nulle donne zéro.

## COMB-STIRLING-001 — Approximation de Stirling
- Source: ALEA, note M1, AGENTS.md §§ 4–7
- Verification: provisional
- Applicability: Integer n ≥ 1, leading asymptotic term, result within float range.
- Formula: n! ≈ √(2πn) (n/e)^n


Pour n entier ≥ 1, `stirling_approximation` estime n! par √(2πn)(n/e)ⁿ.
Le rapport entre l'estimation et n! tend vers 1 quand n augmente.
Pour n = 5, l'estimation vaut environ 118,02 et la valeur exacte vaut 120.

## PROB-SPACE-001 — Univers et événements
- Source: ALEA, AGENTS.md § 4
- Verification: provisional
- Applicability: Univers fini non vide avec masses élémentaires exactes.
- Formula: A ⊆ Ω; P(A) = Σ_{ω∈A} p(ω); Σ_{ω∈Ω} p(ω) = 1
- Related: PROB-SET-OPS-001, PROB-UNIFORM-001

Un événement est un sous-ensemble de l'univers. L'événement impossible est
l'ensemble vide, de masse nulle. Un événement non vide peut aussi avoir une
masse nulle. La masse de l'univers vaut 1. L'additivité vaut pour les
événements disjoints. Avec `finite_event_probability`, l'indice d'une issue
est sa position dans le vecteur des masses, à partir de zéro. Aucune
hypothèse d'équiprobabilité n'est requise.

## PROB-SET-OPS-001 — Algèbre des événements
- Source: ALEA, AGENTS.md § 4
- Verification: provisional
- Applicability: Listes finies d'issues distinctes dans un univers commun.
- Formula: A ∪ B; A ∩ B; A ∖ B; Aᶜ = Ω ∖ A
- Related: PROB-SPACE-001, PROB-COMPLEMENT-001, PROB-UNION-001

L'union contient les issues présentes dans A ou B. L'intersection contient
celles présentes dans les deux. La différence A ∖ B contient celles de A
absentes de B. Deux événements sont incompatibles si leur intersection est
vide. Le complément exige un univers explicite qui contient l'événement.
Les outils d'ensembles utilisent des identifiants entiers non négatifs et
renvoient des listes triées. Le cardinal est le nombre d'issues distinctes.

## PROB-UNIFORM-001 — Équiprobabilité
- Source: ALEA, note M1, AGENTS.md §§ 4–7
- Verification: provisional
- Applicability: Finite nonempty equiprobable universe, event A ⊆ Ω.
- Formula: |A|/|Ω|


`uniform_probability` calcule |A|/|Ω| dans un univers fini, non vide,
à issues équiprobables. Deux faces sur six donnent 1/3 pour un dé équilibré.
Un dé biaisé exige les masses individuelles des faces favorables.

Dans un tirage uniforme sans remise, les suites ordonnées de longueur
fixée sont équiprobables. Si l'ordre est ignoré, chaque sélection de
même taille correspond au même nombre de suites. Le rapport des cardinaux
peut donc aussi se calculer dans l'univers des sous-ensembles de cette taille.

## PROB-COMPLEMENT-001 — Événement complémentaire
- Source: ALEA, note M1, AGENTS.md §§ 4–7
- Verification: provisional
- Applicability: Exact probability in [0, 1] in the same universe.
- Formula: 1 − P(A)


`complement_probability` calcule P(Ω ∖ A) = 1 − P(A). Si P(A) = 1/4,
son complément a pour probabilité 3/4. Deux événements simplement disjoints
peuvent laisser des issues en dehors de leur union.

## RV-EXPECTATION-001 — Espérance discrète
- Source: ALEA, note M1, AGENTS.md §§ 4–7
- Verification: provisional
- Applicability: Distinct rational outcomes with nonnegative masses summing to one.
- Formula: Σ xᵢ pᵢ


Pour des valeurs distinctes xᵢ de masses pᵢ ≥ 0 et Σ pᵢ = 1,
`expectation` calcule Σ xᵢ pᵢ. Les valeurs 1 et 3 de masses 1/2 donnent 2.
Si les masses diffèrent, la moyenne arithmétique simple peut être erronée.

## RV-VARIANCE-001 — Variance discrète
- Source: ALEA, note M1, AGENTS.md §§ 4–7
- Verification: provisional
- Applicability: A normalized finite distribution on distinct rational outcomes.
- Formula: Σ pᵢ(xᵢ − E[X])²


Pour une loi discrète finie normalisée et μ = E[X], `variance` calcule
Σ pᵢ(xᵢ−μ)². Les valeurs 1 et 3 équiprobables donnent une variance de 1.
Le second moment seul, ici 5, inclut aussi le carré de la moyenne.

## RV-STDDEV-001 — Écart type
- Source: ALEA, note M1, AGENTS.md §§ 4–7
- Verification: provisional
- Applicability: A normalized finite rational distribution. An irrational result is approximated within float range.
- Formula: √Var(X)


`standard_deviation` prend la racine carrée positive ou nulle de la variance
d'une loi discrète finie normalisée. Une variance de 4 dollars² donne un
écart type de 2 dollars. Une variance de 2 a une racine irrationnelle.

## RV-NET-GAIN-001 — Variable aléatoire de gain net
- Source: ALEA, AGENTS.md § 7
- Verification: provisional
- Applicability: Mise et paiement exprimés dans la même unité.
- Formula: X = paiement reçu − mise
- Related: PROB-UNIFORM-001, RV-EXPECTATION-001

Dans l'exemple du dé, doubler une mise de 1 $ donne un paiement de 2 $
et un gain net de 1 $. Perdre la mise donne un gain net de −1 $.

Les fiches M5 suivantes sont des notes provisoires. Leur place dans le syllabus reste à confirmer.

## COMB-REPETITION-001 — Combinaisons avec répétition
- Source: ALEA, note M5, AGENTS.md § 4
- Verification: provisional
- Applicability: Unordered choices with unlimited repeats. With no types only the empty choice exists.
- Formula: C(n+k−1,k)
- Related: COMB-COMBINATION-001

**Unordered selection with replacement.** `combination_with_repetition` applique la formule ci-dessus.
Paramètres — `n` types et `k` objets choisis. Si n = 0, on compte une
sélection pour k = 0 et aucune pour k > 0. La formule s'applique pour n ≥ 1.

Exemple — Deux choix parmi trois types donnent six multisets.
Contre-exemple — Un ordre imposé donne neuf suites.

## COMB-MULTINOMIAL-001 — Coefficient multinomial
- Source: ALEA, note M5, AGENTS.md § 4
- Verification: provisional
- Applicability: Multiplicities are nonnegative exponents of a multinomial term.
- Formula: (Σ mᵢ)! / ∏ mᵢ!
- Related: COMB-MULTISET-001, COMB-BINOMIAL-001

**Multinomial coefficient.** `multinomial_coefficient` applique la formule ci-dessus.
Paramètres — `multiplicities` effectifs ou exposants par groupe.

Exemple — Le coefficient de a²b dans (a+b)³ vaut 3.
Contre-exemple — Les exposants négatifs ne sont pas des multiplicités.

## PROB-UNION-001 — Union de deux événements
- Source: ALEA, note M5, AGENTS.md § 4
- Verification: provisional
- Applicability: Two events in one universe with a known feasible intersection.
- Formula: P(A)+P(B)−P(A∩B)
- Related: PROB-INCLUSION-001

**Two-event union.** `union_probability` applique la formule ci-dessus.
Paramètres — `p_a` P(A); `p_b` P(B); `p_ab` P(A∩B).

Exemple — Avec deux masses 1/2 et une intersection 1/4, l'union vaut 3/4.
Contre-exemple — Additionner les deux masses compte deux fois les issues communes.

## PROB-INCLUSION-001 — Inclusion-exclusion à trois événements
- Source: ALEA, note M5, AGENTS.md § 4
- Verification: provisional
- Applicability: Supply three marginals, all pairwise intersections and the triple intersection.
- Formula: Σ P(Aᵢ)−Σ P(Aᵢ∩Aⱼ)+P(A∩B∩C)
- Related: PROB-UNION-001

**Three-event inclusion-exclusion.** `inclusion_exclusion` applique la formule ci-dessus.
Paramètres — `p_a` P(A); `p_b` P(B); `p_c` P(C); `p_ab` P(A∩B); `p_ac` P(A∩C); `p_bc` P(B∩C); `p_abc` P(A∩B∩C).

Exemple — Trois événements disjoints de masses 1/4 ont une union de masse 3/4.
Contre-exemple — Une intersection triple positive avec une intersection double nulle est impossible.

## COND-CONDITIONAL-001 — Probabilité conditionnelle
- Source: ALEA, note M5, AGENTS.md § 4
- Verification: provisional
- Applicability: Use the joint event mass and positive mass of the conditioning event.
- Formula: P(A∩B)/P(B)
- Related: COND-INTERSECTION-001

**Conditional probability.** `conditional_probability` applique la formule ci-dessus.
Paramètres — `p_ab` P(A∩B); `p_b` P(B).

Exemple — Une intersection 1/4 sur un événement de masse 1/2 donne 1/2.
Contre-exemple — Conditionner sur un événement de masse nulle est indéfini.

## COND-INTERSECTION-001 — Intersection par conditionnement
- Source: ALEA, note M5, AGENTS.md § 4
- Verification: provisional
- Applicability: Conditional likelihood given B and positive marginal P(B).
- Formula: P(A|B)P(B)
- Related: COND-CONDITIONAL-001

**Conditional intersection product rule.** `conditional_intersection` applique la formule ci-dessus.
Paramètres — `p_a_given_b` P(A|B); `p_b` P(B).

Exemple — Une probabilité conditionnelle 1/4 et une masse 1/2 donnent 1/8.
Contre-exemple — Le produit des marginales exige l'indépendance.

## COND-PRODUCT-001 — Intersection d’événements indépendants
- Source: ALEA, note M5, AGENTS.md § 4
- Verification: provisional
- Applicability: Event independence must be stated or justified.
- Formula: P(A)P(B)
- Related: COND-INDEPENDENCE-001

**Independent intersection.** `independent_intersection` applique la formule ci-dessus.
Paramètres — `p_a` P(A); `p_b` P(B).

Exemple — Deux événements indépendants de masse 1/2 donnent une intersection de masse 1/4.
Contre-exemple — Deux événements disjoints de masse positive ne sont pas indépendants.

## COND-INDEPENDENCE-001 — Test d’indépendance
- Source: ALEA, note M5, AGENTS.md § 4
- Verification: provisional
- Applicability: Supply exact feasible marginals and the joint event mass.
- Formula: P(A∩B)=P(A)P(B)
- Related: COND-PRODUCT-001

**Exact independence test.** `is_independent` applique la formule ci-dessus.
Paramètres — `p_a` P(A); `p_b` P(B); `p_ab` P(A∩B).

Exemple — Avec des marginales 1/2 et 1/2 et une intersection 1/4, les événements sont indépendants.
Contre-exemple — Des marginales identiques seules ne permettent aucune conclusion.

Pour une famille, l'indépendance deux à deux exige la factorisation de
chaque intersection de deux événements. L'indépendance mutuelle exige
la factorisation pour toutes les sous-familles, ce qui équivaut à la
factorisation de la loi jointe des indicatrices. Les deux critères
peuvent diverger. Deux événements incompatibles de masses strictement
positives sont dépendants.

## COND-TOTAL-001 — Probabilités totales
- Source: ALEA, note M5, AGENTS.md § 4
- Verification: provisional
- Applicability: Cases are mutually exclusive and exhaustive. Each row is (prior, likelihood).
- Formula: Σ P(Aᵢ)P(B|Aᵢ)
- Related: COND-BAYES-001

**Law of total probability.** `total_probability` applique la formule ci-dessus.
Paramètres — `partition` couples (a priori, vraisemblance).

Exemple — Des cas équiprobables de vraisemblances 0 et 1 donnent une masse totale de 1/2.
Contre-exemple — Des cas qui se chevauchent peuvent compter deux fois les mêmes issues.

La normalisation des a priori ne suffit pas à vérifier une partition.
Avec les issues explicites, les cellules doivent être non vides, disjointes
et couvrir l'univers, y compris les issues de masse nulle. Une cellule
de masse nulle contribue zéro via P(E ∩ Cᵢ), même si P(E|Cᵢ) est indéfinie.

## COND-BAYES-001 — Théorème de Bayes
- Source: ALEA, note M5, AGENTS.md § 4
- Verification: provisional
- Applicability: Partition rows are (prior, likelihood). Index is zero-based and evidence mass positive.
- Formula: P(Aᵢ)P(B|Aᵢ)/Σ P(Aⱼ)P(B|Aⱼ)
- Related: COND-TOTAL-001

**Bayes theorem posterior.** `bayes` applique la formule ci-dessus.
Paramètres — `partition` couples (a priori, vraisemblance); `index` indice du cas, à partir de zéro.

Exemple — Avec des a priori égaux et des vraisemblances 1 et 0, le posterior du premier cas vaut 1.
Contre-exemple — Si les deux vraisemblances sont nulles, le posterior est indéfini.

Le dénominateur est P(E) et doit être strictement positif. Sur une partition
explicite, les masses P(E ∩ Cᵢ) suffisent au calcul, y compris pour un
cas a priori de masse nulle.

## COND-PATH-001 — Chemin d’un arbre de probabilités
- Source: ALEA, note M5, AGENTS.md § 4
- Verification: provisional
- Applicability: Use conditional branch probabilities given the earlier branches.
- Formula: ∏ P(branch|prefix)
- Related: COND-TREE-001

**Probability tree path.** `tree_path_probability` applique la formule ci-dessus.
Paramètres — `branches` probabilités conditionnelles successives.

Exemple — Deux branches de probabilités 1/2 et 1/3 donnent une masse de 1/6.
Contre-exemple — Prendre deux marginales à la place des probabilités conditionnelles change le modèle.

## COND-TREE-001 — Événement dans un arbre de probabilités
- Source: ALEA, note M5, AGENTS.md § 4
- Verification: provisional
- Applicability: Path events must be pairwise disjoint.
- Formula: Σ P(path)
- Related: COND-PATH-001

**Probability tree event.** `tree_event_probability` applique la formule ci-dessus.
Paramètres — `paths` masses de chemins disjoints.

Exemple — Deux chemins disjoints de masses 1/6 et 1/3 donnent 1/2.
Contre-exemple — Un chemin et son préfixe se chevauchent.

Dans un arbre explicite, chaque nœud non racine a un parent unique et
les poids conditionnels des branches d'un même parent somment à 1.
Le produit le long d'un chemin donne une masse jointe. L'événement est
une réunion de feuilles distinctes. Sous un préfixe de masse nulle, les
poids donnés décrivent une transition formelle dont la masse jointe
reste nulle.

## RV-LAW-001 — Loi induite d'une variable aléatoire discrète
- Source: ALEA, AGENTS.md § 4
- Verification: provisional
- Applicability: Issues finies, masses exactes normalisées et une valeur numérique par issue.
- Formula: P(X=x) = Σ_{ω : X(ω)=x} P({ω})
- Related: RV-PMF-001, RV-CDF-001

L'image rassemble toutes les valeurs prises par X. Le support de masse
positive exclut les valeurs de masse nulle. La loi induite additionne les
masses des issues de même valeur. Une transformation se traite en
remplaçant d'abord chaque valeur par son image. Pour Y = aX+b, les masses
restent associées aux valeurs aX+b et fusionnent si a=0.

## RV-PMF-001 — Masse d’une variable discrète
- Source: ALEA, note M5, AGENTS.md § 4
- Verification: provisional
- Applicability: Provide a normalized finite distribution of distinct (outcome, mass) pairs.
- Formula: P(X=x)
- Related: RV-CDF-001

**Finite discrete probability mass function pmf.** `discrete_pmf` applique la formule ci-dessus.
Paramètres — `distribution` couples (valeur, masse); `x` point d’évaluation.

Exemple — Pour X égal à 0 ou 1 avec probabilité 1/2, la masse de 1 vaut 1/2.
Contre-exemple — Une densité continue évaluée en x n'est pas une masse ponctuelle.

## RV-CDF-001 — Fonction de répartition discrète
- Source: ALEA, note M5, AGENTS.md § 4
- Verification: provisional
- Applicability: Normalized finite distribution. Include the mass at the threshold.
- Formula: Σₓᵢ≤ₓ P(X=xᵢ)
- Related: RV-INTERVAL-001, RV-PMF-001

**Finite discrete cumulative distribution function cdf.** `discrete_cdf` applique la formule ci-dessus.
Paramètres — `distribution` couples (valeur, masse); `x` point d’évaluation.

Exemple — Pour X égal à 0 ou 1 équiprobablement, F(0) vaut 1/2.
Contre-exemple — P(X<0) vaut zéro pour cette même loi.

## RV-INTERVAL-001 — Intervalle d’une variable discrète
- Source: ALEA, note M5, AGENTS.md § 4
- Verification: provisional
- Applicability: Normalized finite distribution with explicit inclusion flags for both endpoints.
- Formula: Σₓᵢ∈ᴵ P(X=xᵢ)
- Related: RV-CDF-001

**Finite discrete interval probability.** `discrete_interval` applique la formule ci-dessus.
Paramètres — `distribution` couples (valeur, masse); `lower` borne inférieure; `upper` borne supérieure; `include_lower` inclure la borne inférieure; `include_upper` inclure la borne supérieure.

Exemple — Pour X égal à 0 ou 1 équiprobablement, [0,1[ contient une masse 1/2.
Contre-exemple — Fermer la borne supérieure ajoute ici la masse de 1.

## RV-MOMENT-001 — Moment brut discret
- Source: ALEA, note M5, AGENTS.md § 4
- Verification: provisional
- Applicability: Normalized finite distribution and integer moment order >= 0.
- Formula: Σ xᵢʳ P(X=xᵢ)
- Related: RV-EXPECTATION-001, RV-VARIANCE-001

**Raw discrete moment.** `discrete_moment` applique la formule ci-dessus.
Paramètres — `distribution` couples (valeur, masse); `order` ordre du moment brut.

Exemple — Avec les valeurs 1 et 3 équiprobables, le moment d’ordre deux vaut 5.
Contre-exemple — La variance centrée vaut 1 dans cet exemple.

Le moment centré d'ordre r est E[(X−E[X])ʳ]. Pour r=1 il vaut zéro.
Pour r=2 il donne la variance.


## DIST-BERNOULLI-001 — Loi de Bernoulli
- Source: ALEA, note M5, Penn State STAT 414 (external)
- Verification: provisional
- Applicability: Single binary trial. p is its success probability.
- Formula: P(X=1)=p, P(X=0)=1−p
- Related: DIST-BINOMIAL-001

**Bernoulli mass.** `bernoulli_pmf` applique la formule ci-dessus.
Paramètres — `k` effectif ou indice entier demandé; `p` probabilité de succès.

Exemple — Pour p = 1/4, la masse de zéro vaut 3/4.
Contre-exemple — Une variable comptant plusieurs essais n'est généralement pas Bernoulli.

L'espérance est p et la variance p(1−p).

## DIST-BINOMIAL-001 — Loi binomiale
- Source: ALEA, note M5, NIST/SEMATECH e-Handbook § 1.3.6.6 (external)
- Verification: provisional
- Applicability: n independent Bernoulli trials, all with success probability p.
- Formula: C(n,k)pᵏ(1−p)ⁿ⁻ᵏ
- Related: DIST-BINOMIAL-RANGE-001, DIST-HYPERGEOMETRIC-001

**Binomial pmf exactly k successes.** `binomial_pmf` applique la formule ci-dessus.
Paramètres — `k` effectif ou indice entier demandé; `n` nombre d’essais, de types ou d’objets; `p` probabilité de succès.

Exemple — Un succès sur deux essais équitables a une masse 1/2.
Contre-exemple — Sans remise, le nombre de succès suit généralement une loi hypergéométrique.

L'espérance est np et la variance np(1−p).

## DIST-BINOMIAL-RANGE-001 — Intervalle binomial au moins ou au plus
- Source: ALEA, note M5, NIST/SEMATECH e-Handbook § 1.3.6.6 (external)
- Verification: provisional
- Applicability: Independent trials with constant p. Integer endpoints are inclusive and clipped to [0,n].
- Formula: Σₗ≤ₖ≤ᵤ C(n,k)pᵏ(1−p)ⁿ⁻ᵏ
- Related: DIST-BINOMIAL-001

**Binomial interval probability at least or at most.** `binomial_interval` applique la formule ci-dessus.
Paramètres — `lower` borne inférieure; `upper` borne supérieure; `n` nombre d’essais, de types ou d’objets; `p` probabilité de succès.

Exemple — Au moins un succès sur deux essais équitables a une masse 3/4.
Contre-exemple — Exactement un succès donne 1/2 dans le même modèle.

## DIST-GEOMETRIC-001 — Loi géométrique
- Source: ALEA, note M5, Penn State STAT 414 (external)
- Verification: provisional
- Applicability: k is the trial index starting from one. Independent trials with constant 0 < p <= 1.
- Formula: (1−p)ᵏ⁻¹p
- Related: DIST-GEOMETRIC-CDF-001

**Geometric pmf first success.** `geometric_pmf` applique la formule ci-dessus.
Paramètres — `k` effectif ou indice entier demandé; `p` probabilité de succès.

Exemple — Avec p = 1/2, le premier succès au troisième essai a une masse 1/8.
Contre-exemple — Compter les échecs avant le succès décale l'indice de un.

On compte l'essai réussi. Le nombre d'échecs vaut X−1. Pour X,
l'espérance est 1/p et la variance (1−p)/p².

## DIST-GEOMETRIC-CDF-001 — Répartition géométrique
- Source: ALEA, note M5, Penn State STAT 414 (external)
- Verification: provisional
- Applicability: Independent trials with constant positive p. The first trial has index one.
- Formula: 1−(1−p)^max(0,k)
- Related: DIST-GEOMETRIC-001

**Geometric cdf first success at most.** `geometric_cdf` applique la formule ci-dessus.
Paramètres — `k` effectif ou indice entier demandé; `p` probabilité de succès.

Exemple — Avec p = 1/2, un premier succès au plus au troisième essai a une masse 7/8.
Contre-exemple — Exactement au troisième essai donne 1/8.

## DIST-HYPERGEOMETRIC-001 — Loi hypergéométrique
- Source: ALEA, note M5, Penn State STAT 414 (external)
- Verification: provisional
- Applicability: Uniform draws without replacement from a positive finite population.
- Formula: C(S,k)C(N−S,d−k)/C(N,d)
- Related: DIST-BINOMIAL-001

**Hypergeometric pmf without replacement.** `hypergeometric_pmf` applique la formule ci-dessus.
Paramètres — `population` effectif total; `successes` effectif des objets marqués; `draws` nombre de tirages; `k` effectif ou indice entier demandé.

Exemple — Deux tirages parmi quatre objets dont deux marqués donnent exactement un marqué avec probabilité 2/3.
Contre-exemple — Des tirages avec remise changent la loi.

Avec N issues, S succès et d tirages, l'espérance est dS/N.
Pour N>1 la variance est d(S/N)(1−S/N)(N−d)/(N−1).
Pour N=1 la loi est déterministe.

## DIST-POISSON-001 — Loi de Poisson
- Source: ALEA, note M5, NIST/SEMATECH e-Handbook § 1.3.6.6 (external)
- Verification: provisional
- Applicability: Nonnegative rate for the specified exposure. k is an integer count.
- Formula: e⁻λ λᵏ/k!
- Related: DIST-BINOMIAL-001

**Poisson mass.** `poisson_pmf` applique la formule ci-dessus.
Paramètres — `rate` taux sur la durée choisie; `k` effectif ou indice entier demandé.

Exemple — Pour λ = 1, la masse de zéro vaut environ 0,367879.
Contre-exemple — Une intensité par minute doit être mise à l'échelle pour une heure.

L'espérance et la variance valent λ. Pour λ=0, X vaut zéro presque sûrement.

## RV-CONTINUOUS-DENSITY-001 — Densité et répartition continues
- Source: ALEA, AGENTS.md §§ 4–5
- Verification: provisional
- Applicability: Densité intégrable et non négative, d'intégrale totale 1.
- Formula: F(x) = ∫₋∞ˣ f(t) dt; P(l≤X≤u) = ∫ₗᵘ f(t) dt

La densité peut dépasser 1. C'est son intégrale qui donne une probabilité.
Une loi à densité attribue la masse zéro à chaque point. Pour les morceaux
de Bernstein, les coefficients non négatifs garantissent une densité
non négative. Sur [a,b], l'intégrale vaut (b−a) fois la moyenne des
coefficients. La constante de normalisation est l'inverse de l'aire totale.
Les valeurs aux points de raccordement n'affectent pas les intégrales.

## DIST-UNIFORM-PDF-001 — Densité uniforme
- Source: ALEA, note M5, NIST/SEMATECH e-Handbook § 1.3.6.6 (external)
- Verification: provisional
- Applicability: Continuous support [a,b] with a < b.
- Formula: 1/(b−a) sur [a,b]
- Related: PROB-UNIFORM-001

**Uniform pdf.** `uniform_pdf` applique la formule ci-dessus.
Paramètres — `x` point d’évaluation; `a` borne gauche du support; `b` borne droite du support.

Exemple — Sur [0,2], la densité en 1 vaut 1/2.
Contre-exemple — La probabilité ponctuelle vaut zéro.

## DIST-UNIFORM-CDF-001 — Répartition uniforme
- Source: ALEA, note M5, NIST/SEMATECH e-Handbook § 1.3.6.6 (external)
- Verification: provisional
- Applicability: Continuous support [a,b] with a < b.
- Formula: max(0,min(1,(x−a)/(b−a)))
- Related: PROB-UNIFORM-001

**Uniform cdf.** `uniform_cdf` applique la formule ci-dessus.
Paramètres — `x` point d’évaluation; `a` borne gauche du support; `b` borne droite du support.

Exemple — Sur [0,4], F(1) vaut 1/4.
Contre-exemple — La formule affine hors support peut dépasser un.

Le quantile est a+(b−a)p, avec a et b comme limites aux extrémités.

## DIST-UNIFORM-INTERVAL-001 — Intervalle uniforme
- Source: ALEA, note M5, NIST/SEMATECH e-Handbook § 1.3.6.6 (external)
- Verification: provisional
- Applicability: Continuous support [a,b] with a < b.
- Formula: longueur([ℓ,u]∩[a,b])/(b−a)
- Related: PROB-UNIFORM-001

**Uniform interval.** `uniform_interval` applique la formule ci-dessus.
Paramètres — `lower` borne inférieure; `upper` borne supérieure; `a` borne gauche du support; `b` borne droite du support.

Exemple — Avec X uniforme sur [0,4], l’intervalle [−1,1] a une masse 1/4.
Contre-exemple — La longueur hors support ne contribue pas.

## DIST-UNIFORM-MEAN-001 — Espérance uniforme
- Source: ALEA, note M5, NIST/SEMATECH e-Handbook § 1.3.6.6 (external)
- Verification: provisional
- Applicability: Continuous support [a,b] with a < b.
- Formula: (a+b)/2
- Related: PROB-UNIFORM-001

**Uniform mean.** `uniform_mean` applique la formule ci-dessus.
Paramètres — `a` borne gauche du support; `b` borne droite du support.

Exemple — Sur [0,4], l’espérance vaut 2.
Contre-exemple — Une densité non uniforme peut avoir une autre moyenne.

## DIST-UNIFORM-VAR-001 — Variance uniforme
- Source: ALEA, note M5, NIST/SEMATECH e-Handbook § 1.3.6.6 (external)
- Verification: provisional
- Applicability: Continuous support [a,b] with a < b.
- Formula: (b−a)²/12
- Related: PROB-UNIFORM-001

**Uniform variance.** `uniform_variance` applique la formule ci-dessus.
Paramètres — `a` borne gauche du support; `b` borne droite du support.

Exemple — Sur [0,6], la variance vaut 3.
Contre-exemple — La largeur seule a l’unité de X et non celle de sa variance.

## DIST-EXP-PDF-001 — Densité exponentielle
- Source: ALEA, note M5, NIST/SEMATECH e-Handbook § 1.3.6.6 (external)
- Verification: provisional
- Applicability: The rate is positive and the support starts at zero.
- Formula: λe⁻λˣ pour x≥0
- Related: DIST-EXP-CDF-001

**Exponential pdf.** `exponential_pdf` applique la formule ci-dessus.
Paramètres — `x` point d’évaluation; `rate` taux sur la durée choisie.

Exemple — Au taux 2, la densité en zéro vaut 2.
Contre-exemple — Une densité peut dépasser un.

## DIST-EXP-CDF-001 — Répartition exponentielle
- Source: ALEA, note M5, NIST/SEMATECH e-Handbook § 1.3.6.6 (external)
- Verification: provisional
- Applicability: The rate is positive and the support starts at zero.
- Formula: 1−e⁻λˣ pour x≥0
- Related: PROB-UNIFORM-001

**Exponential cdf.** `exponential_cdf` applique la formule ci-dessus.
Paramètres — `x` point d’évaluation; `rate` taux sur la durée choisie.

Exemple — Au taux 1, F(1) vaut environ 0,632121.
Contre-exemple — Pour x négatif, F(x) vaut zéro.

Le quantile vaut −log(1−p)/λ. Le taux λ est l’inverse de l’échelle.

## DIST-EXP-INTERVAL-001 — Intervalle exponentielle
- Source: ALEA, note M5, NIST/SEMATECH e-Handbook § 1.3.6.6 (external)
- Verification: provisional
- Applicability: The rate is positive and the support starts at zero.
- Formula: e⁻λmax(0,ℓ)−e⁻λmax(0,u)
- Related: DIST-EXP-CDF-001

**Exponential interval.** `exponential_interval` applique la formule ci-dessus.
Paramètres — `lower` borne inférieure; `upper` borne supérieure; `rate` taux sur la durée choisie.

Exemple — Au taux 1, P(0≤X≤1) vaut environ 0,632121.
Contre-exemple — Un intervalle entièrement négatif a une masse nulle.

Pour x≥0, la queue supérieure est exp(−λx). Sur le support,
elle peut être calculée directement pour éviter la soustraction à 1.

## DIST-EXP-MEAN-001 — Espérance exponentielle
- Source: ALEA, note M5, NIST/SEMATECH e-Handbook § 1.3.6.6 (external)
- Verification: provisional
- Applicability: The rate is positive and the support starts at zero.
- Formula: 1/λ
- Related: DIST-EXP-CDF-001

**Exponential mean.** `exponential_mean` applique la formule ci-dessus.
Paramètres — `rate` taux sur la durée choisie.

Exemple — Au taux 2, l’espérance vaut 1/2.
Contre-exemple — Le taux n’est pas le temps moyen.

## DIST-EXP-VAR-001 — Variance exponentielle
- Source: ALEA, note M5, NIST/SEMATECH e-Handbook § 1.3.6.6 (external)
- Verification: provisional
- Applicability: The rate is positive and the support starts at zero.
- Formula: 1/λ²
- Related: DIST-EXP-CDF-001

**Exponential variance.** `exponential_variance` applique la formule ci-dessus.
Paramètres — `rate` taux sur la durée choisie.

Exemple — Au taux 2, la variance vaut 1/4.
Contre-exemple — L’écart type vaut 1/2 dans cet exemple.

## DIST-NORMAL-PDF-001 — Densité normale
- Source: ALEA, note M5, NIST/SEMATECH e-Handbook § 1.3.6.6 (external)
- Verification: provisional
- Applicability: The mean is a location parameter and sigma is a positive standard deviation.
- Formula: e⁻ᶻ²/²/(σ√(2π)), z=(x−μ)/σ
- Related: DIST-NORMAL-CDF-001

**Normal pdf.** `normal_pdf` applique la formule ci-dessus.
Paramètres — `x` point d’évaluation; `mean` paramètre de position; `sigma` écart type.

Exemple — La densité normale standard en zéro vaut environ 0,398942.
Contre-exemple — La masse en zéro est nulle.

## DIST-NORMAL-CDF-001 — Répartition normale
- Source: ALEA, note M5, NIST/SEMATECH e-Handbook § 1.3.6.6 (external)
- Verification: provisional
- Applicability: The mean is a location parameter and sigma is a positive standard deviation.
- Formula: Φ((x−μ)/σ)
- Related: PROB-UNIFORM-001

**Normal cdf.** `normal_cdf` applique la formule ci-dessus.
Paramètres — `x` point d’évaluation; `mean` paramètre de position; `sigma` écart type.

Exemple — À la moyenne, F(μ) vaut environ 0,5.
Contre-exemple — Diviser par la variance change la standardisation.

La standardisation Z=(X−μ)/σ utilise l’écart type σ, et non la
variance σ². Le quantile est μ+σΦ⁻¹(p).

## DIST-NORMAL-INTERVAL-001 — Intervalle normale
- Source: ALEA, note M5, NIST/SEMATECH e-Handbook § 1.3.6.6 (external)
- Verification: provisional
- Applicability: The mean is a location parameter and sigma is a positive standard deviation.
- Formula: Φ((u−μ)/σ)−Φ((ℓ−μ)/σ)
- Related: DIST-NORMAL-CDF-001

**Normal interval.** `normal_interval` applique la formule ci-dessus.
Paramètres — `lower` borne inférieure; `upper` borne supérieure; `mean` paramètre de position; `sigma` écart type.

Exemple — Une normale standard est entre −1 et 1 avec probabilité environ 0,682689.
Contre-exemple — Une probabilité d’intervalle ne s’obtient pas en soustrayant les densités.

La queue supérieure utilise erfc(z/√2)/2, avec z=(x−μ)/σ.

## DIST-NORMAL-MEAN-001 — Espérance normale
- Source: ALEA, note M5, NIST/SEMATECH e-Handbook § 1.3.6.6 (external)
- Verification: provisional
- Applicability: The mean is a location parameter and sigma is a positive standard deviation.
- Formula: μ
- Related: DIST-NORMAL-CDF-001

**Normal mean.** `normal_mean` applique la formule ci-dessus.
Paramètres — `mean` paramètre de position; `sigma` écart type.

Exemple — Une normale de position 3 et d’écart type 2 a pour espérance 3.
Contre-exemple — La moyenne est indépendante de la valeur de l’écart type.

## DIST-NORMAL-VAR-001 — Variance normale
- Source: ALEA, note M5, NIST/SEMATECH e-Handbook § 1.3.6.6 (external)
- Verification: provisional
- Applicability: The mean is a location parameter and sigma is a positive standard deviation.
- Formula: σ²
- Related: DIST-NORMAL-CDF-001

**Normal variance.** `normal_variance` applique la formule ci-dessus.
Paramètres — `sigma` écart type.

Exemple — Avec σ = 2, la variance vaut 4.
Contre-exemple — σ est l’écart type et non la variance.

## ARITH-ADD-001 — Somme de deux quantités
- Source: ALEA, note M5, AGENTS.md § 4
- Verification: provisional
- Applicability: Exact rational operands. Les quantités additionnées doivent être compatibles.
- Formula: a+b
- Related: PROB-COMPLEMENT-001

**Exact rational add.** `add` applique la formule ci-dessus.
Paramètres — `a` premier opérande ou borne du support; `b` second opérande ou borne du support.

Exemple — Avec 1/2 et 1/3, la somme vaut 5/6.
Contre-exemple — Additionner des unités incompatibles n’a pas de sens.

## ARITH-SUBTRACT-001 — Différence de deux quantités
- Source: ALEA, note M5, AGENTS.md § 4
- Verification: provisional
- Applicability: Exact rational operands. Use compatible units and preserve operand order.
- Formula: a−b
- Related: PROB-COMPLEMENT-001

**Exact rational subtract.** `subtract` applique la formule ci-dessus.
Paramètres — `a` premier opérande ou borne du support; `b` second opérande ou borne du support.

Exemple — Un paiement 2 et une mise 1 donnent un gain net de 1.
Contre-exemple — Confondre paiement et gain net omet la mise.

## ARITH-MULTIPLY-001 — Produit de deux quantités
- Source: ALEA, note M5, AGENTS.md § 4
- Verification: provisional
- Applicability: Exact rational operands. Exact rational factors with an appropriate model.
- Formula: ab
- Related: PROB-COMPLEMENT-001

**Exact rational multiply.** `multiply` applique la formule ci-dessus.
Paramètres — `a` premier opérande ou borne du support; `b` second opérande ou borne du support.

Exemple — Le produit de 1/2 par 1/3 vaut 1/6.
Contre-exemple — Multiplier deux marginales ne prouve pas l’indépendance.

## ARITH-DIVIDE-001 — Quotient de deux quantités
- Source: ALEA, note M5, AGENTS.md § 4
- Verification: provisional
- Applicability: Exact rational operands. The denominator is a nonzero rational.
- Formula: a/b
- Related: PROB-COMPLEMENT-001

**Exact rational divide.** `divide` applique la formule ci-dessus.
Paramètres — `a` premier opérande ou borne du support; `b` second opérande ou borne du support.

Exemple — Diviser 1 par 4 donne 1/4.
Contre-exemple — Diviser par zéro est indéfini.

## ARITH-POWER-001 — Puissance entière
- Source: ALEA, note M5, AGENTS.md § 4
- Verification: provisional
- Applicability: Exact rational operands. Integer exponent. Negative powers require a nonzero base.
- Formula: aⁿ
- Related: PROB-COMPLEMENT-001

**Exact rational power.** `power` applique la formule ci-dessus.
Paramètres — `base` base rationnelle; `exponent` exposant entier.

Exemple — Élever 1/2 à −2 donne 4.
Contre-exemple — Zéro ne peut pas être élevé à un exposant négatif.

## ARITH-SUM-001 — Sommation rationnelle
- Source: ALEA, note M5, AGENTS.md § 4
- Verification: provisional
- Applicability: Exact rational operands. Finite sequence of compatible exact rational quantities.
- Formula: Σ xᵢ
- Related: PROB-COMPLEMENT-001

**Exact rational sum_exact.** `sum_exact` applique la formule ci-dessus.
Paramètres — `values` termes à sommer.

Exemple — La somme de 1/2 et 1/2 vaut 1.
Contre-exemple — Une somme de probabilités ne représente une union que pour des événements disjoints.

## DIST-HYPERGEOMETRIC-RANGE-001 — Intervalle hypergéométrique au moins ou au plus
- Source: ALEA, note M5, Penn State STAT 414 (external)
- Verification: provisional
- Applicability: Uniform sampling without replacement. Bounds include both endpoints.
- Formula: Σ C(S,k)C(N−S,d−k)/C(N,d)
- Related: DIST-HYPERGEOMETRIC-001, DIST-BINOMIAL-RANGE-001

**Hypergeometric interval.** `hypergeometric_interval` additionne les masses
entre `lower` et `upper` pour `draws` tirages parmi `population` objets
dont `successes` sont marqués. La somme est limitée au support de la loi.

Exemple — Deux tirages parmi quatre objets dont deux marqués donnent au moins
un objet marqué avec probabilité 5/6.
Contre-exemple — Des tirages avec remise de même proportion donnent 3/4.

## DIST-POISSON-RANGE-001 — Intervalle de Poisson au moins ou au plus
- Source: ALEA, note M5, NIST/SEMATECH e-Handbook § 1.3.6.6 (external)
- Verification: provisional
- Applicability: Nonnegative rate for the requested exposure. Finite closed integer interval.
- Formula: Σ e⁻λ λᵏ/k!
- Related: DIST-POISSON-001

**Poisson interval.** `poisson_interval` additionne les masses des valeurs
entières entre `lower` et `upper` avec le nombre moyen `rate` par intervalle
d’observation. Une borne inférieure de zéro donne une probabilité cumulative.

Exemple — Pour λ = 1, la probabilité d’au plus un événement vaut environ 0,735759.
Contre-exemple — Une intensité négative est incompatible avec ce modèle.

`poisson_cdf(k, rate)` inclut k. `poisson_survival(k, rate)` calcule
P(X>k). Pour P(X≥k), utiliser le seuil k−1. Les petites queues se
somment directement. Une borne géométrique contrôle le reste de la
série, en plus des erreurs d'arrondi en virgule flottante.

