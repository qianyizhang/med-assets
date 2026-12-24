"""Shared loopback server for local viewers."""

import sys
from http.server import ThreadingHTTPServer


class WorkbenchServer(ThreadingHTTPServer):
    request_queue_size = 32

    def handle_error(self, request, client_address):
        # A browser can cancel an in-flight asset when its document reloads.
        if not isinstance(sys.exception(), (BrokenPipeError, ConnectionResetError)):
            super().handle_error(request, client_address)
