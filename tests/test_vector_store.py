from core.vector_store import generate_chunk_id


def test_same_video_chunk_generates_same_id():
    first_id = generate_chunk_id("video-123", 0)
    second_id = generate_chunk_id("video-123", 0)

    assert first_id == second_id


def test_different_chunks_generate_different_ids():
    first_id = generate_chunk_id("video-123", 0)
    second_id = generate_chunk_id("video-123", 1)

    assert first_id != second_id


def test_different_videos_generate_different_ids():
    first_id = generate_chunk_id("video-123", 0)
    second_id = generate_chunk_id("video-456", 0)

    assert first_id != second_id
