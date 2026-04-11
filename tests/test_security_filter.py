from graphrag_finance.models import Relationship
from graphrag_finance.pipeline.security import RelationFilter


def test_relation_filter_rejects_invalid_relations() -> None:
    f = RelationFilter()
    result = f.filter(
        [
            Relationship(
                src_label="Company",
                src_key="c1",
                dst_label="RiskFactor",
                dst_key="r1",
                rel_type="VULNERABLE_TO",
                confidence=0.8,
            ),
            Relationship(
                src_label="Company",
                src_key="c1",
                dst_label="RiskFactor",
                dst_key="r2",
                rel_type="UNKNOWN_REL",
                confidence=0.99,
            ),
            Relationship(
                src_label="Company",
                src_key="c1",
                dst_label="RiskFactor",
                dst_key="r3",
                rel_type="VULNERABLE_TO",
                confidence=0.1,
            ),
        ]
    )

    assert len(result.accepted) == 1
    assert len(result.rejected) == 2
