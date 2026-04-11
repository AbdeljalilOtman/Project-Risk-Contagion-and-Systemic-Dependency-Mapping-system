from graphrag_finance.pipeline.chunking import chunk_text


def test_chunk_text_generates_overlap() -> None:
    text = " ".join([f"token{i}" for i in range(50)])
    chunks = chunk_text(text, chunk_size=20, overlap_ratio=0.2)

    assert len(chunks) >= 3
    first = chunks[0].split()
    second = chunks[1].split()
    overlap = set(first[-4:]).intersection(set(second[:6]))
    assert overlap


def test_chunk_text_short_input() -> None:
    text = "short text"
    chunks = chunk_text(text, chunk_size=100, overlap_ratio=0.15)
    assert chunks == ["short text"]
