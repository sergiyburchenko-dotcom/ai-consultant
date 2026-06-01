"""Test WebRTC streamer."""
import pytest
import pytest_asyncio


@pytest.mark.asyncio
async def test_streamer_initialize():
    from services.webrtc_streamer import WebRTCStreamer

    streamer = WebRTCStreamer()
    await streamer.initialize()
    assert streamer._initialized
    assert len(streamer.peers) == 0
    await streamer.shutdown()
    assert not streamer._initialized


@pytest.mark.asyncio
async def test_create_and_close_peer():
    from services.webrtc_streamer import WebRTCStreamer

    streamer = WebRTCStreamer()
    await streamer.initialize()

    info = await streamer.create_peer(avatar_id="test_avatar")
    assert "session_id" in info
    assert info["avatar_id"] == "test_avatar"
    sid = info["session_id"]

    stats = streamer.get_stats(sid)
    assert stats["session_id"] == sid
    assert stats["frames_pushed"] == 0

    await streamer.close_peer(sid)
    assert sid not in streamer.peers

    await streamer.shutdown()


@pytest.mark.asyncio
async def test_handle_offer_unknown_session():
    from services.webrtc_streamer import WebRTCStreamer

    streamer = WebRTCStreamer()
    await streamer.initialize()

    with pytest.raises(ValueError):
        await streamer.handle_offer("nonexistent", "sdp")

    await streamer.shutdown()


@pytest.mark.asyncio
async def test_list_peers():
    from services.webrtc_streamer import WebRTCStreamer

    streamer = WebRTCStreamer()
    await streamer.initialize()

    await streamer.create_peer(avatar_id="a1")
    await streamer.create_peer(avatar_id="a2")

    peers = streamer.list_peers()
    assert len(peers) == 2

    await streamer.shutdown()
