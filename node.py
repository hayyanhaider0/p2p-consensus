# node.py - The entry point script to run the P2P node.
import sys
import socket
import select
import time
import random
import json
import utils.state as state
from utils.handlers import handle_data
from utils.gossip import generate_gossip_message, generate_gossip_reply, add_peer, is_recent_gossip
from utils.consensus import run_subconsensus

# ================== Constants ==================
GOSSIP_INTERVAL = 60 # 1 minute.
DROP_INTERVAL = 60 * 2 # 2 minutes.
last_gossip = 0 # Initialize last gossip time.

if len(sys.argv) > 1:
    state.PEER_PORT = int(sys.argv[1])
    # The web port also changes to allow you to check the web interface for each local node.
    # ------> Uncomment the next code chunk to test locally.
    # if state.PEER_PORT == 43523:
    #     state.peer_list = {}
    # else:
    #     state.peer_list = {(state.host, 43523): {"name": "Main", "last_gossip": time.time(), "last_message": None}}
    # state.WEB_PORT = state.PEER_PORT - 2
    # There are more instructions to run this locally in utils/state.py

# ================== Functions ================== 
def parse_data(data):
    """
    Parses the received data from the web client.
    """
    try:
        # Get method and resource from the received data.
        lines = data.split("\n")
        tokens = lines[0].split(" ")
        method = tokens[0]
        path = tokens[1].split("?")
        resource = path[0]

        headers = {}
        i = 1
        while lines[i].strip() != "":
            if ":" in lines[i]:
                k, v = lines[i].split(":", 1)
                headers[k.strip()] = v.strip()
                i += 1
        i+=1

        body = lines[i] if i < len(lines) else "" # Get request body.

        return handle_data(method, resource, headers, body)
    except Exception as e:
        print("[NODE/parse_data] Error:", e)

def attempt_initial_gossip():
    """
    Sends an initial gossip message to 2 randomly selected peers
    in the peer list. Exits if none are reachable.
    """
    message = generate_gossip_message()
    peers = list(state.peer_list.items())
    random.shuffle(peers)

    successful = 0
    tried = 0

    for (host, port), info in peers:
        tried += 1
        try:
            peer_socket.sendto(message.encode(), (host, port))
            print(f"[NODE][SENT] GOSSIP: {info['name']} ({host}:{port})")

            peer_socket.settimeout(2)
            try:
                data, _ = peer_socket.recvfrom(4096)
                reply = json.loads(data.decode())
                if reply.get("command") == "GOSSIP_REPLY":
                    print(f"[NODE][RCVD] GOSSIP_REPLY: {info['name']}")
                    successful += 1
            except TimeoutError:
                print(f"[NODE][INIT] No reply from {info['name']}")
            
            if successful >= 2:
                break  # Stop once 2 peers have responded.

        except Exception as e:
            print(f"[NODE][INIT] Failed to gossip with {info['name']}: {e}")

    peer_socket.settimeout(None)  # Reset timeout.

    if successful == 0:
        print("[NODE][INIT] No reachable peers. Exiting...")
        peer_socket.close()
        sys.exit(1)

# Bind peer socket.
peer_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
peer_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
peer_socket.bind((state.host, state.PEER_PORT))

# Bind web socket.
web_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
web_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
web_socket.bind(("", state.WEB_PORT))
web_socket.settimeout(1)
web_socket.listen()

# Input sockets for select.
inputs = [peer_socket, web_socket]

# Startup message.
print(f"""=========================================================
[NODE] Peer-to-Peer node is running on port {state.PEER_PORT}
[NODE] Web Interface is running on {state.host}:{state.WEB_PORT}
=========================================================""")

# Initial gossip messages.
attempt_initial_gossip()

# ================== Main Loop ==================
while True:
    readable, _, _ = select.select(inputs, [], [], 1)
    for sock in readable:
        try:
            # If the socket is the peer socket.
            if sock == peer_socket:
                # Receive data from peer.
                data, addr = sock.recvfrom(4096)

                # Decode the data and parse JSON.
                decoded_data = data.decode()
                json_data = json.loads(decoded_data)

                # Try to extract command from the message.
                try:
                    command = json_data.get("command")
                except:
                    print("[NODE] Error: Command could not be parsed.")
                    pass

                # Log the received command.
                print(f"[NODE][RCVD] {command or 'Unknown command'}: {addr}")

                
                # Match the command and handle accordingly.
                match command:
                    # GOSSIP message received.
                    case "GOSSIP":
                        gossip_id = json_data.get("id") # Extract gossip ID.
                        is_recent = is_recent_gossip(gossip_id) if gossip_id else print("[NODE] Error: Malformed GOSSIP message.")  # Check if gossip is recent (last 50 GOSSIPs).
                        is_new_peer = add_peer(decoded_data) # Check if peer is new, add to peer_list if not.

                        # Send a GOSSIP_REPLY if the peer is new.
                        if is_new_peer:
                            reply = generate_gossip_reply()
                            sock.sendto(reply.encode(), addr)

                        # Forward the GOSSIP to up to 5 random peers if not recent.
                        if not is_recent:
                            hosts = [h for h in state.peer_list.keys() if h[0] != host or h[1] != state.PEER_PORT]
                            peers = random.sample(hosts, min(5, len(hosts)))
                            for peer_host in peers:
                                sock.sendto(decoded_data.encode(), peer_host)
                            continue

                    # GOSSIP_REPLY message received.
                    case "GOSSIP_REPLY":
                        # Add peer to peer_list.
                        is_new_peer = add_peer(decoded_data)

                    # CONSENSUS message received.
                    case "CONSENSUS":
                        # Run a subconsensus if possible.
                        run_subconsensus(json_data, host, state.PEER_PORT, sock)

                        # Update initiator's last message.
                        initiator = json_data.get("initiator")
                        word_index = int(json_data.get("index"))
                        value = json_data.get("value")
                        initiator_host, initiator_port = initiator.split(":")
                        initiator_port = int(initiator_port)
                        if (initiator_host, initiator_port) in state.peer_list:
                            state.peer_list[(initiator_host, initiator_port)]["last_message"] = f"[{word_index}] {value}"

                    # Command not found case.
                    case _:
                        print("[NODE][RCVD] Error: Command not found.")
                        print(decoded_data)

            # If the socket is the web socket.
            elif sock == web_socket:
                # Accept connection from web client.
                conn, addr = web_socket.accept()

                # Handle web client connection.
                with conn:
                    # Receive data from web client.
                    data = conn.recv(4096).decode()
                    # Generate a response based on the received data.
                    response = parse_data(data)
                    # Send the response back to the web client.
                    conn.sendall(response)
        
        # Handle exceptions.
        except KeyboardInterrupt:
            print("\n[NODE] Shutting down node.")
            peer_socket.close()
            exit(0)
        except Exception as e:
            pass
            print("[NODE/select] Error:", e)
    
    # Periodically send GOSSIP messages to upto 5 random peers.
    if time.time() - last_gossip > GOSSIP_INTERVAL:
        message = generate_gossip_message()
        
        peers = random.sample(list(state.peer_list.items()), min(5, len(state.peer_list)))
        for (host, port), info in peers:
            try:
                peer_socket.sendto(message.encode(), (host, port))
                print(f"[NODE][SENT] GOSSIP: {info['name']} ({host}:{port})")
            except Exception as e:
                print("[NODE/sendto] Error:", e)

        last_gossip = time.time()

    # Drop peers that have not gossiped within DROP_INTERVAL.
    for (host, port), info in list(state.peer_list.items()):
        if time.time() - info["last_gossip"] > DROP_INTERVAL:
            print(f"[NODE][DROPPED] {info['name']} ({host}:{port})")
            del state.peer_list[(host, port)]
