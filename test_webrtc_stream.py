import argparse
import asyncio
import logging
import aiohttp
import sys
import os
from aiortc import RTCPeerConnection, RTCSessionDescription
from aiortc.contrib.media import MediaPlayer

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("webrtc-test")

# FastAPI default url for JumpCoach ML Backend
API_URL = "http://10.240.255.253:7999/api/v1/offer"

async def run(pc, player):
    # Playback termination event
    playback_ended = asyncio.Event()

    def on_ended():
        logger.info("Track ended.")
        playback_ended.set()

    @pc.on("iceconnectionstatechange")
    async def on_iceconnectionstatechange():
        logger.info(f"ICE connection state is {pc.iceConnectionState}")
        if pc.iceConnectionState in ["failed", "closed"]:
            await pc.close()
            playback_ended.set()

    # Add video and audio tracks to the peer connection
    if player.audio:
        pc.addTrack(player.audio)
        player.audio.on("ended", on_ended)
    if player.video:
        pc.addTrack(player.video)
        player.video.on("ended", on_ended)

    # Create offer
    logger.info("Creating WebRTC offer...")
    offer = await pc.createOffer()
    await pc.setLocalDescription(offer)

    # Send offer to server via HTTP POST
    logger.info(f"Sending offer to {API_URL}...")
    async with aiohttp.ClientSession() as session:
        payload = {
            "sdp": pc.localDescription.sdp,
            "type": pc.localDescription.type
        }
        
        try:
            async with session.post(API_URL, json=payload) as response:
                if response.status != 200:
                    logger.error(f"Failed to connect. HTTP Status: {response.status}")
                    text = await response.text()
                    logger.error(f"Response: {text}")
                    return
                
                logger.info("Received answer from server.")
                answer_data = await response.json()
                
                # Set remote description based on server answer
                answer = RTCSessionDescription(sdp=answer_data["sdp"], type=answer_data["type"])
                await pc.setRemoteDescription(answer)
                logger.info("WebRTC connection established. Streaming video...")
        except aiohttp.ClientConnectorError as e:
            logger.error(f"Could not connect to API server at {API_URL}.")
            logger.error("Please make sure the FastAPI backend is running.")
            return

    # Wait until the video track signals it has ended
    try:
        logger.info("Waiting for video playback to complete...")
        await playback_ended.wait()
        logger.info("Playback event triggered. Stopping WebRTC stream...")
        # Give it a brief moment to ensure final packets are sent
        await asyncio.sleep(1)
    except asyncio.CancelledError:
        pass


def main():
    parser = argparse.ArgumentParser(description="Test WebRTC Video Streaming for JumpCoach")
    parser.add_argument("--video", "-v", type=str, help="Path to the video file")
    parser.add_argument("--url", "-u", type=str, default="http://127.0.0.1:7999/api/v1/offer", help="API URL for /offer endpoint")
    
    args = parser.parse_args()

    video_path = args.video
    
    # Prompt the user if not provided in command line
    if not video_path:
        print("="*50)
        print("JumpCoach WebRTC Video Stream Tester")
        print("="*50)
        try:
            video_path = input("Enter video file path: ").strip()
        except KeyboardInterrupt:
            print("\nExiting...")
            sys.exit(0)

    if not video_path or not os.path.exists(video_path):
        logger.error(f"Error: Video file not found '{video_path}'")
        sys.exit(1)

    #global API_URL
    API_URL = args.url

    # Initialize RTCPeerConnection
    pc = RTCPeerConnection()

    # Use MediaPlayer to read the video file
    logger.info(f"Loading video from {video_path}")
    player = MediaPlayer(video_path)

    # Run the asyncio event loop
    loop = asyncio.get_event_loop()
    try:
        logger.info("Starting WebRTC stream... (Press Ctrl+C to stop)")
        loop.run_until_complete(run(pc, player))
    except KeyboardInterrupt:
        logger.info("Keyboard interrupt received. Stopping stream...")
    finally:
        loop.run_until_complete(pc.close())
        logger.info("WebRTC connection closed.")

if __name__ == "__main__":
    main()
