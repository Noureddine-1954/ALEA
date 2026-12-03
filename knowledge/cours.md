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

## COMB-ARRANGEMENT-001 — Arrangements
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
les objets de multiplicités mᵢ. Les deux A de AAB sont indiscernables,
d'où 3!/2! = 3 mots. Les étiqueter séparément donnerait six ordres.

## COMB-COMBINATION-001 — Combinaisons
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

## COMB-STIRLING-001 — Approximation de Stirling
- Source: ALEA, note M1, AGENTS.md §§ 4–7
- Verification: provisional
- Applicability: Integer n ≥ 1, leading asymptotic term, result within float range.
- Formula: n! ≈ √(2πn) (n/e)^n


Pour n entier ≥ 1, `stirling_approximation` estime n! par √(2πn)(n/e)ⁿ.
Le rapport entre l'estimation et n! tend vers 1 quand n augmente.
Pour n = 5, l'estimation vaut environ 118,02 et la valeur exacte vaut 120.

## PROB-UNIFORM-001 — Équiprobabilité
- Source: ALEA, note M1, AGENTS.md §§ 4–7
- Verification: provisional
- Applicability: Finite nonempty equiprobable universe, event A ⊆ Ω.
- Formula: |A|/|Ω|


`uniform_probability` calcule |A|/|Ω| dans un univers fini, non vide,
à issues équiprobables. Deux faces sur six donnent 1/3 pour un dé équilibré.
Un dé biaisé exige les masses individuelles des faces favorables.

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
