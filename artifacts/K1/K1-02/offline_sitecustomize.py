import sys

def guard(event, args):
    if event in {'socket.connect', 'socket.getaddrinfo', 'socket.gethostbyname', 'socket.gethostbyaddr'}:
        raise PermissionError('K1-02 offline audit: ' + event)
sys.addaudithook(guard)
