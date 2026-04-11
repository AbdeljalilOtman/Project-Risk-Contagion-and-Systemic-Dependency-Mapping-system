from graphrag_finance.retrieval.text_to_cypher import TextToCypherPlanner


def test_plan_extracts_sector_and_percent() -> None:
    planner = TextToCypherPlanner()
    plan = planner.plan("If the automotive sector experiences a 20% downturn, which regional banks are most at risk?")

    assert plan.sector_name is not None
    assert "automotive" in plan.sector_name.lower()
    assert plan.downturn_percent == 20.0
    assert plan.target_institution_type == "RegionalBank"


def test_plan_extracts_sector_without_sector_keyword() -> None:
    planner = TextToCypherPlanner()
    plan = planner.plan("If Commercial Real Estate weakens, which institutions are at risk through secondary dependencies?")

    assert plan.sector_name is not None
    assert plan.sector_name.lower() == "commercial real estate"
    assert plan.target_institution_type == "Institution"
