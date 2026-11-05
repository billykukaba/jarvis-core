"""Local WebRTC media probe.

Signaling stays in call_signal.py. This module opens peer connections only
when aiortc is installed, and only inside an explicit loopback. A loopback
on one process is not a call between two devices. Nothing is written to disk.
"""

from __future__ import annotations

import asyncio
from fractions import Fraction
from typing import Any

STUN_SERVER = "stun:stun.l.google.com:19302"


def library_status() -> dict[str, Any]:
    try:
        import importlib.metadata as metadata

        version = metadata.version("aiortc")
        license_name = metadata.metadata("aiortc").get("License", "")
    except Exception:
        version = ""
        license_name = ""
    return {
        "installed": bool(version),
        "version": version,
        "license": license_name,
        "stun": STUN_SERVER,
        "turn_configured": False,
        "two_devices": False,
        "webrtc_media": False,
    }


async def loopback_audio(*, frames: int = 8) -> dict[str, Any]:
    """Negotiate SDP and ICE between two peers in this process, then close them."""
    status = library_status()
    if not status["installed"]:
        return {**status, "reason": "aiortc_absent", "sdp_negotiated": False, "ice_connected": False, "audio_frames": 0}
    from aiortc import RTCConfiguration, RTCPeerConnection, MediaStreamTrack
    from av import AudioFrame

    class Tone(MediaStreamTrack):
        kind = "audio"

        def __init__(self) -> None:
            super().__init__()
            self._pts = 0

        async def recv(self) -> AudioFrame:
            import numpy as np

            samples = 160
            tone = (np.sin(2 * np.pi * 440 * np.arange(samples) / 8000) * 8000).astype("int16")
            frame = AudioFrame(format="s16", layout="mono", samples=samples)
            frame.planes[0].update(tone.tobytes())
            frame.sample_rate = 8000
            frame.pts = self._pts
            frame.time_base = Fraction(1, 8000)
            self._pts += samples
            await asyncio.sleep(samples / 8000)
            return frame

    host_only = RTCConfiguration(iceServers=[])
    left = RTCPeerConnection(configuration=host_only)
    right = RTCPeerConnection(configuration=host_only)
    received: list[int] = []

    @right.on("track")
    def on_track(track: MediaStreamTrack) -> None:
        async def reader() -> None:
            while len(received) < frames:
                frame = await track.recv()
                received.append(frame.samples)
        asyncio.ensure_future(reader())

    left.addTrack(Tone())
    try:
        offer = await asyncio.wait_for(left.createOffer(), 5)
        await asyncio.wait_for(left.setLocalDescription(offer), 5)
        await asyncio.wait_for(right.setRemoteDescription(left.localDescription), 5)
        answer = await asyncio.wait_for(right.createAnswer(), 5)
        await asyncio.wait_for(right.setLocalDescription(answer), 5)
        await asyncio.wait_for(left.setRemoteDescription(right.localDescription), 5)
    except asyncio.TimeoutError:
        await left.close()
        await right.close()
        return {
            **status,
            "reason": "negotiation_timeout",
            "sdp_negotiated": False,
            "ice_state": "",
            "ice_connected": False,
            "audio_frames": 0,
            "video_frames": 0,
            "two_devices": False,
            "turn_configured": False,
            "webrtc_media": False,
            "recording": False,
            "audio_written": False,
        }
    deadline = asyncio.get_event_loop().time() + 4
    while len(received) < frames and asyncio.get_event_loop().time() < deadline:
        await asyncio.sleep(0.05)
    ice = right.iceConnectionState
    await left.close()
    await right.close()
    connected = ice in {"connected", "completed"} or len(received) >= frames
    return {
        **status,
        "reason": "" if received else "no_audio_frames",
        "sdp_negotiated": True,
        "ice_state": ice,
        "ice_connected": connected,
        "audio_frames": len(received),
        "video_frames": 0,
        "two_devices": False,
        "turn_configured": False,
        "webrtc_media": bool(received),
        "recording": False,
        "audio_written": False,
    }
