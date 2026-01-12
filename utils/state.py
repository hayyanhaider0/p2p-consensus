# state.py - includes some network and global state variables.
import time
from utils.ip import getIP

# Network variables.
host = getIP() 
PEER_PORT = 43523
WEB_PORT = 43521

# Database of words.
word_list = ["", "", "", "", ""]

peer_list = {
    # ------> Add well-known peers here to test the system.
}    

recent_gossips = [] # Recent gossips to avoid forwarding duplicates.

lie_value = None # Value to lie with.