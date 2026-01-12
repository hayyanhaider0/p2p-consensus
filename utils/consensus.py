# consensus.py - contains all consensus related functions.
import json
import uuid
import utils.state as state
from utils.ip import getIP

consensus_tracker = {} # Initialize a consensus tracker.

def run_subconsensus(json_data, host, port, socket):
    """
    Runs a subconsensus on the received JSON data.
    Checks whether consensus has finished, finalizes
    the majority value updates the word list.
    If the consensus has not finished, sends a subconsensus
    message to all the applicable peers.
    """

    # Parse the received JSON.
    consensus_id = json_data.get("id")
    omlevel = json_data.get("omlevel")
    initiator = json_data.get("initiator")
    consensus_peers = json_data.get("peers")
    word_index = json_data.get("index")
    value = json_data.get("value")
    parent_consensus_id = json_data.get("parentid")

    # Create a new tracker if consensus ID doesn't exist.
    if omlevel > 0 and consensus_id not in consensus_tracker:
        consensus_tracker[consensus_id] = {
            "expected_peers": consensus_peers.copy(),
            "received_values": {},
            "parent_consensus_id": parent_consensus_id
        }

    # Add the initiator's value to the dictionary of received values (for non-leaf).
    if omlevel > 0:
        consensus_tracker[consensus_id]["received_values"][initiator] = value
        
    # Leaf consensus case.
    if omlevel == 0:
        # If this is a leaf subconsensus, check the received values.
        if parent_consensus_id:
            tracker_key = parent_consensus_id
            
            # Create tracker for parent if it doesn't exist.
            if tracker_key not in consensus_tracker:
                consensus_tracker[tracker_key] = {
                    "expected_peers": consensus_peers.copy(),
                    "received_values": {},
                    "parent_consensus_id": None 
                }
            
            # Add this value to the parent tracker.
            consensus_tracker[tracker_key]["received_values"][initiator] = value
            
            received = len(consensus_tracker[tracker_key]["received_values"])
            expected = len(consensus_tracker[tracker_key]["expected_peers"])
            # If we receive some value from more than 50% of the expected peers.
            threshold = expected // 2 + 1

            # Check if we have all values.
            if received >= threshold:
                majority_value = calculate_majority(tracker_key, threshold)
                state.word_list[word_index] = majority_value
        else:
            # This is a root consensus.
            # Record the value directly.
            state.word_list[word_index] = value
    # Normal case. If statement exists to ignore negative OM level case.
    elif omlevel > 0:
        # Calculate new values for the subconsensus.
        new_omlevel = omlevel - 1
        new_consensus_peer_list = [p for p in consensus_peers if p != initiator]
        # If it is a root consensus, start a new subconsensus.
        if not parent_consensus_id:
            new_parent_consensus_id = consensus_id
            new_consensus_id = str(uuid.uuid4())
        else:
            # If it's already a subconsensus.
            new_parent_consensus_id = parent_consensus_id
            new_consensus_id = consensus_id

        # Get my address.
        ip = getIP()
        my_addr = f"{ip}:{port}"

        # Create message and send to all applicable peers.
        send_value = state.lie_value if state.lie_value else value
        message = create_consensus_message(new_consensus_id, new_omlevel, host, port, new_consensus_peer_list, word_index, send_value, new_parent_consensus_id)
        
        for peer in new_consensus_peer_list:
            if peer == my_addr:
                continue
            peer_host, peer_port = peer.split(":")
            socket.sendto(json.dumps(message).encode(), (peer_host, int(peer_port)))


def calculate_majority(consensus_id: str, threshold: int):
    """
    Calculates the word with the highest count in
    some consensus.
    """
    # Get the received values in the consensus tracker.
    received_values = consensus_tracker[consensus_id]["received_values"]
    value_counts = {} # Initialize dictionary to count values.
    
    # Compute count of each value.
    for v in received_values.values():
        value_counts[v] = value_counts.get(v, 0) + 1 # Update counts.
    
    # Find the highest count.
    max_count = max(value_counts.values())
    # Put the winners in an array if they have the highest count.
    winners = [v for v, c in value_counts.items() if c == max_count]

    # Return "STALE" if there is a tie.
    if len(winners) != 1:
        return "STALE"
    
    # If threshold is reached by some value, return it.
    if max_count >= threshold:
        return winners[0]

    # Return the highest count value if there is only 1.
    return winners[0]

def create_consensus_message(consensus_id, om_level, host, port, consensus_peer_list, index, value, parent_consensus_id):
    """
    Creates a new consensus message.
    """
    return { 
  "command": "CONSENSUS",
  "id": consensus_id,
  "omlevel": om_level,
  "initiator": f"{host}:{port}",
  "peers": consensus_peer_list,
  "index": index,
  "value": value,
  "parentid": parent_consensus_id
}