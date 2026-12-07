from app.evaluation.accuracy import SCRIPT, score, script_terms


def test_scoring_counts_each_occurrence():
    assert score(["JVM", "JVM", "Spring Boot"], "The JVM and spring-boot.") == (2, ["JVM"])


def test_script_has_terms():
    assert "Callable" in script_terms(SCRIPT.read_text(encoding="utf-8"))
