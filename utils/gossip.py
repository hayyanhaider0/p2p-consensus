# gossip.py - Contains all logic for gossiping and gossip replying.
import json
import uuid
import time
import utils.state as state

def generate_gossip_message():
    """
    Generates a gossip message with the correct host and ports.
    """
    return json.dumps({"command": "GOSSIP",
  "host": state.host,
  "port": state.PEER_PORT,
  "name": "kaiju",
  "id": str(uuid.uuid4()),
  "cliPort": state.PEER_PORT,    
  "webPort": state.WEB_PORT
})

def generate_gossip_reply():
    """
    Generates a gossip reply message with the correct host and ports.
    """
    return json.dumps({
  "command": "GOSSIP_REPLY",
  "host": state.host,
  "port": state.PEER_PORT,
  "name": "kaiju",
  "cliPort": state.PEER_PORT,      
  "webPort": state.WEB_PORT
})

def add_peer(message: str) -> bool:
    """
    Adds a peer to the peer list. If the peer already exists, updates its
    last received gossip.
    
    :param message: Received message from the peer.
    :return: True if the peer was added to the peer list.
    """
    try:
        data = json.loads(message)
        
        # Get sender details.
        received_host = data.get("host")
        received_port = data.get("port")

        # Ignore itself.
        if received_host == state.host and received_port == state.PEER_PORT:
            return False

        # Format details to put the sender in the peer list.
        name = data.get("name")
        key = (received_host, received_port)

        # If peer already exists, update its last gossip time.
        if key in state.peer_list:
            state.peer_list[(received_host, received_port)]["last_gossip"] = time.time()
            return False
        # Add the new peer.
        else:
            state.peer_list[key] = {
                "name": name,
                "last_gossip": time.time(),
                "last_message": None,
            }
            return True

    except Exception as e:
        print("[GOSSIP/add_peer] Error parsing message:", e)
        return False

def is_recent_gossip(id: str) -> bool:
    """
    Checks whether the received gossip was already received recently.
    
    :param id: Gossip message ID.
    :return: True if the gossip was received recently.
    """
    if id in state.recent_gossips:
        return True
    if len(state.recent_gossips) > 50:
        state.recent_gossips.pop(0)
    state.recent_gossips.append(id)
    return False