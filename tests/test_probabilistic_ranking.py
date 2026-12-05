"""Check mathematical features, multilabel scores and retrieval boundaries."""

from pathlib import Path

from alea.config import load_settings
from alea.retrieval import retrieve
from alea.retrieval.probabilistic import ConceptRanker, features
from alea.retrieval.vocabulary import Vocabulary

ROOT = Path(__file__).resolve().parents[1]


def test_features_and_multilabel_ranking() -> None:
    vocabulary = Vocabulary(ROOT / "config/vocabulary.toml")
    tokens = features("P(A|B), [0; 1[, au moins 2 sans remise, X < 4", vocabulary)
    assert {
        "conditional",
        "@left_closed",
        "@right_open",
        "@strict",
        "atleast",
        "replaceno",
    } <= tokens.keys()
    model = ConceptRanker.fit(
        vocabulary,
        [
            ("conditional conditional", ("COND-CONDITIONAL-001", "COND-BAYES-001")),
            ("combination", ("COMB-COMBINATION-001",)),
        ],
    )
    scores = model.scores("probabilité conditionnelle")
    assert scores["COND-CONDITIONAL-001"] == scores["COND-BAYES-001"]
    assert scores["COND-BAYES-001"] > scores["COMB-COMBINATION-001"]
    assert model.scores("zzyyxx") == {}
    settings = load_settings(ROOT / "config/default.toml", environ={}).rag
    baseline = retrieve("zzyyxx", settings)
    assert retrieve("zzyyxx", settings, ranker=model) == baseline
    result = retrieve(
        "probabilité conditionnelle",
        settings,
        ranker=model,
        registry={},
        excluded_sources=("COND-BAYES-001",),
    )
    assert result.tools == ()
    assert "COND-BAYES-001" not in {hit.concept.source_id for hit in result.hits}
    assert result.context_units <= settings.context_token_budget


def test_fixed_head_keeps_first_bm25_candidate() -> None:
    settings = load_settings(ROOT / "config/default.toml", environ={}).rag
    vocabulary = Vocabulary(settings.vocabulary_path)
    question = "Combien de permutations avec des lettres répétées ?"
    ranker = ConceptRanker.fit(
        vocabulary,
        [
            ("permutation avec les lettres", ("COND-BAYES-001",)),
            ("conditional probability", ("DIST-NORMAL-001",)),
        ],
    )
    baseline = retrieve(question, settings)
    preserved = retrieve(question, settings, ranker=ranker, preserve_bm25_head=True)
    assert baseline.hits
    assert preserved.hits[0] == baseline.hits[0]
    if baseline.tools:
        assert preserved.tools[0].id == baseline.tools[0].id
    assert preserved.context_units <= settings.context_token_budget


def test_runtime_artifact_uses_only_frozen_development_counts(tmp_path: Path) -> None:
    import json
    import shutil
    from dataclasses import replace

    from alea.agent import solve
    from alea.agent.provider import DEMO_QUESTIONS
    from alea.evaluation.fit_ranking import build_ranker

    settings = load_settings(ROOT / "config/default.toml", environ={})
    source = settings.evaluation.dataset_dir / "reference-v1"
    for path in (source / "manifest.json", *source.glob("*-development.jsonl")):
        shutil.copyfile(path, tmp_path / path.name)
    fit = tmp_path / "fit.json"
    artifact = build_ranker(tmp_path, settings.rag.vocabulary_path)
    fit.write_text(json.dumps(artifact), encoding="utf-8")
    enabled = replace(
        settings, reasoning=replace(settings.reasoning, ranking_fit_path=str(fit))
    )
    question = DEMO_QUESTIONS["win"]
    experimental = solve(question, enabled)
    assert experimental.ranking_method == "naive_bayes_with_bm25_head"
    assert experimental.ranking_fallback is None
    assert experimental.solution().schema_version == "1.0"
    artifact["training_split"] = "held-out"
    fit.write_text(json.dumps(artifact), encoding="utf-8")
    fallback = solve(question, enabled)
    assert fallback.ranking_fallback == "incompatible_fit"
    assert fallback.ranking_method == "bm25"
    assert fallback.solution() == solve(question, settings).solution()
