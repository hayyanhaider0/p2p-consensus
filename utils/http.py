# utils/http.py - Contains a helper function to generate appropriate responses.
BAD = """HTTP/1.1 400 Bad Request
Content-Length: {}

"""
NOT_FOUND = """HTTP/1.1 404 Not Found
Content-Length: {}

"""
OK = """HTTP/1.1 200 OK
Content-Length: {}

"""
COOKIE = """HTTP/1.1 200 OK
Set-Cookie: {}; Path=/; HttpOnly
Content-Length: {}

"""

def make_response(header_template, content = "", cookie = None):
    if cookie:
        header = COOKIE.format(cookie, len(content))
    else:
        header = header_template.format(len(content))
    response = f"{header}{content}"
    
    return response.encode()
