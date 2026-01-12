# handlers.py - Handles API calls and information from the web client.
import os
import json
import uuid
import random
import socket
import utils.state as state
from utils.http import OK, NOT_FOUND, make_response
from utils.consensus import create_consensus_message

routes = {} # All avaiable API routes.

def request_mapping(method: str, resource:str):
    """
    Decorator function that creates functions and
    api endpoints at the same time.
    """
    def decorator(func):
        routes[(method, resource)] = func
        return func 
    return decorator

def handle_data(method:str, resource:str, headers:str, body:str):
    """
    Handles data received from the frontend web client.
    
    :param method: HTTP method of the API call.
    :param resource: HTTP endpoint.
    :param headers: HTTP headers.
    :param body: HTTP body.
    """

    # Handle API calls, if resource starts with /api.
    if resource.startswith("/api"):
        key = (method, resource)
        # Find method and resource in routes.
        if key in routes:
            handler = routes[key]
            response = handler(headers, body)
        else:
            response = make_response(NOT_FOUND, f"[HANDLERS/handle_data] Error: Resource {resource} not found.")
    
        return response
    # Search the file system for files if /api is not present.
    else:
        if resource == "/":
            resource = "/index.html"
        file_path = os.path.join(resource.lstrip("/"))
        if os.path.isfile(file_path):
            with open(file_path, "r") as f:
                content = f.read()
            return make_response(OK, content)
        else:
            return make_response(NOT_FOUND, f"[HANDLERS/handle_data] Error: File {file_path} not found")
        
@request_mapping("GET", "/api/peers")
def get_peers(_h, _b):
    """
    Gets the current peer list, modifies it, and sends it to
    the web client.
    """
    peers = [{
        "host": host, # Peer host/ip
        "port": port, # Peer port
        "name": info["name"], # Peer name
        "last_message": info["last_message"] # Peer's last message
    } for (host, port), info in state.peer_list.items()
    ]
    json_data = json.dumps({"peers": peers})
    return make_response(OK, json_data)

@request_mapping("GET", "/api/words")
def get_words(_h, _b):
    """
    Gets the current word list and sends it to the web client.
    """
    json_data = json.dumps({"words": state.word_list})
    return make_response(OK, json_data)

# handlers.py - Handles API calls and information from the web client.

import os
import json
import uuid
import random
import socket
import utils.state as state
from utils.http import OK, NOT_FOUND, make_response
from utils.consensus import create_consensus_message

routes = {} # All avaiable API routes.

def request_mapping(method: str, resource:str):
    """
    Decorator function that creates functions and
    api endpoints at the same time.
    """
    def decorator(func):
        routes[(method, resource)] = func
        return func 
    return decorator

def handle_data(method:str, resource:str, headers:str, body:str):
    """
    Handles data received from the frontend web client.
    
    :param method: HTTP method of the API call.
    :param resource: HTTP endpoint.
    :param headers: HTTP headers.
    :param body: HTTP body.
    """

    # Handle API calls, if resource starts with /api.
    if resource.startswith("/api"):
        key = (method, resource)
        # Find method and resource in routes.
        if key in routes:
            handler = routes[key]
            response = handler(headers, body)
        else:
            response = make_response(NOT_FOUND, f"[HANDLERS/handle_data] Error: Resource {resource} not found.")
    
        return response
    # Search the file system for files if /api is not present.
    else:
        if resource == "/":
            resource = "/index.html"
        file_path = os.path.join(resource.lstrip("/"))
        if os.path.isfile(file_path):
            with open(file_path, "r") as f:
                content = f.read()
            return make_response(OK, content)
        else:
            return make_response(NOT_FOUND, f"[HANDLERS/handle_data] Error: File {file_path} not found")
        
@request_mapping("GET", "/api/peers")
def get_peers(_h, _b):
    """
    Gets the current peer list, modifies it, and sends it to
    the web client.
    """
    peers = [{
        "host": host, # Peer host/ip
        "port": port, # Peer port
        "name": info["name"], # Peer name
        "last_message": info["last_message"] # Peer's last message
    } for (host, port), info in state.peer_list.items()
    ]
    json_data = json.dumps({"peers": peers})
    return make_response(OK, json_data)

@request_mapping("GET", "/api/words")
def get_words(_h, _b):
    """
    Gets the current word list and sends it to the web client.
    """
    json_data = json.dumps({"words": state.word_list})
    return make_response(OK, json_data)

@request_mapping("POST", "/api/consensus")
def run_consensus(_h, body):
    """
    Runs a consensus with a clamped number of peers.
    
    :param body: index={index}&word={word}, the index and word for the consensus.
    """
    max_allowed_peers = 10 # Max number of allowed peers to keep a manageable number of messages.
    om_level = int((min(max_allowed_peers, len(state.peer_list)) - 1) / 3) # Calculate the OM level.

    # Get the peer list for this consensus.
    consensus_peer_keys = random.sample(list(state.peer_list.keys()), min(max_allowed_peers, len(state.peer_list)))
    consensus_peer_list = [f"{peer_host}:{peer_port}" for peer_host, peer_port in consensus_peer_keys]

    # Parse the request body.
    params = {}
    line = body.split("&")
    for param in line:
        if "=" in param:
            k, v = param.split("=")
            params[k] = v.strip()

    index = params.get("index")
    value = params.get("word")

    consensus_id = str(uuid.uuid4())

    # Byzantine behavior: if lying, send different values to different peers.
    if state.lie_value:
        # Split peers into two groups.
        mid_point = len(consensus_peer_keys) // 2
        lie_peer_keys = consensus_peer_keys[:mid_point]
        truth_peer_keys = consensus_peer_keys[mid_point:]
        
        # Send lie value to first half.
        for peer_host, peer_port in lie_peer_keys:
            try:
                message = create_consensus_message(consensus_id, om_level, state.host, state.PEER_PORT, consensus_peer_list, int(index), state.lie_value, None)
                sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
                sock.sendto(json.dumps(message).encode(), (peer_host, peer_port))
                sock.close()
            except Exception as e:
                print("[HANDLERS/run_consensus] Error:", e)
        
        # Send truth value to second half.
        for peer_host, peer_port in truth_peer_keys:
            try:
                message = create_consensus_message(consensus_id, om_level, state.host, state.PEER_PORT, consensus_peer_list, int(index), value, None)
                sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
                sock.sendto(json.dumps(message).encode(), (peer_host, peer_port))
                sock.close()
            except Exception as e:
                print("[HANDLERS/run_consensus] Error:", e)
    else:
        # Honest behavior, send same value to all peers.
        message = create_consensus_message(consensus_id, om_level, state.host, state.PEER_PORT, consensus_peer_list, int(index), value, None)
        
        if not message:
            print("[HANDLERS/run_consensus] Error: Consensus message could not be created")

        for peer_host, peer_port in consensus_peer_keys:
            try:
                sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
                sock.sendto(json.dumps(message).encode(), (peer_host, peer_port))
                sock.close()
            except Exception as e:
                print("[HANDLERS/run_consensus] Error:", e)

    state.word_list[int(index)] = value 

    return make_response(OK)

@request_mapping("POST", "/api/lie")
def set_lie_value(_h, body):
    """
    Allows the node to lie with some word
    from the frontend interface.
    """

    # Parse the request body.
    params = {}
    for param in body.split("&"):
        if "=" in param:
            k, v = param.split("=")
            params[k] = v.strip()

    word = params.get("word", "")

    # Set the lie value.
    if word:
        state.lie_value = word
    else:
        state.lie_value = None

    return make_response(OK)