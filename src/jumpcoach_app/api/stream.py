from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from aiortc import RTCPeerConnection, RTCSessionDescription
import logging

logger = logging.getLogger(__name__)

router = APIRouter()

# Store active peer connections
pcs = set()


class Offer(BaseModel):
    sdp: str
    type: str


@router.post("/offer")
async def offer(params: Offer):
    """
    Handle incoming WebRTC SDP offers from the frontend.
    """
    logger.info("Received WebRTC offer.")
    
    # Define an RTCPeerConnection
    pc = RTCPeerConnection()
    pcs.add(pc)

    @pc.on("iceconnectionstatechange")
    async def on_iceconnectionstatechange():
        logger.info(f"ICE connection state is {pc.iceConnectionState}")
        if pc.iceConnectionState == "failed":
            await pc.close()
            pcs.discard(pc)

    @pc.on("track")
    def on_track(track):
        logger.info(f"Track {track.kind} received")
        
        if track.kind == "video":
            # For now, we will just read frames in the background
            # This is where we will hook into our ML pipeline later
            @track.on("ended")
            async def on_ended():
                logger.info(f"Track {track.kind} ended")
                
            async def process_track():
                from aiortc.mediastreams import MediaStreamError
                try:
                    while True:
                        #frame = await track.recv()
                        # Currently we just log to indicate receiving frames.
                        # Do heavy ML processing on `frame` here
                        # frame.to_ndarray(format="bgr24") -> returns the target numpy array
                        pass 
                except MediaStreamError:
                    logger.info(f"Track {track.kind} has reached the end of the stream.")
                except Exception as e:
                    logger.error(f"Error processing track: {e}")
                    
            import asyncio
            asyncio.create_task(process_track())


    try:
        # Create an RTCSessionDescription from the offer
        offer_sdp = RTCSessionDescription(sdp=params.sdp, type=params.type)
        
        # Set the remote description
        await pc.setRemoteDescription(offer_sdp)
        
        # Create the local answer
        answer = await pc.createAnswer()
        
        # Set the local description
        await pc.setLocalDescription(answer)
        
        # Return the answer to the frontend
        return {"sdp": pc.localDescription.sdp, "type": pc.localDescription.type}
        
    except Exception as e:
        logger.error(f"Error handling offer: {e}")
        await pc.close()
        pcs.discard(pc)
        raise HTTPException(status_code=500, detail=str(e))
