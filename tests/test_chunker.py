from field_deploy.ingest.chunker import chunk_documents


def test_short_document_not_split():
    docs = [{"content": "Short text", "metadata": {"source": "test"}}]
    chunks = chunk_documents(docs, chunk_size=100)
    assert len(chunks) == 1
    assert chunks[0]["content"] == "Short text"
    assert chunks[0]["metadata"]["chunk_index"] == 0


def test_long_document_split():
    text = "word " * 500  # ~2500 chars
    docs = [{"content": text.strip(), "metadata": {"source": "test"}}]
    chunks = chunk_documents(docs, chunk_size=200, chunk_overlap=50)
    assert len(chunks) > 1
    for i, chunk in enumerate(chunks):
        assert chunk["metadata"]["chunk_index"] == i


def test_overlap_creates_redundancy():
    text = "A" * 100 + " " + "B" * 100 + " " + "C" * 100
    docs = [{"content": text, "metadata": {}}]
    chunks = chunk_documents(docs, chunk_size=120, chunk_overlap=30)
    assert len(chunks) >= 2


def test_metadata_preserved():
    docs = [{"content": "Some text", "metadata": {"source": "file.pdf", "page": 1}}]
    chunks = chunk_documents(docs, chunk_size=1000)
    assert chunks[0]["metadata"]["source"] == "file.pdf"
    assert chunks[0]["metadata"]["page"] == 1


def test_empty_input():
    assert chunk_documents([]) == []
