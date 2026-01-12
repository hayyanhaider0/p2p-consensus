# ip.py - includes a get IP function.
import socket

def getIP():
    """Based on answer by fatal_error on Stack Overflow
    https://stackoverflow.com/a/28950776/22658427
    """
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.settimeout(0)
    try:
        # doesn't even have to be reachable
        s.connect(('10.0.0.0', 1))
        ip = s.getsockname()[0]
    except Exception:
        ip = '127.0.0.1'
    finally:
        s.close()
    return ip