"""Puente de solo lectura; no abre otra conexión al ESP32 ni controla actuadores."""
import json, threading, time, uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

class Monitor:
    def __init__(self):
        self.lock = threading.Lock()
        self.online = False
        self.last = None
        self.events = []
        monitor = self
        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                if self.path != '/snapshot':
                    self.send_error(404); return
                with monitor.lock:
                    data = json.dumps(dict(online=monitor.online,lastSeen=monitor.last,events=monitor.events)).encode()
                self.send_response(200)
                self.send_header('Content-Type','application/json')
                self.send_header('Cache-Control','no-store')
                self.end_headers(); self.wfile.write(data)
            def log_message(self,*args): pass
        self.server = ThreadingHTTPServer(('127.0.0.1',8765), Handler)
        threading.Thread(target=self.server.serve_forever,daemon=True).start()
    def connection(self, online):
        with self.lock:
            self.online = bool(online)
            if online: self.last = int(time.time()*1000)
    def decision(self, code):
        cat = {'M':'metal','P':'papel','L':'plastico','X':'no_reconocido'}.get(code)
        if cat is None: return
        with self.lock:
            self.events.append(dict(id=uuid.uuid4().hex,category=cat,ts=int(time.time()*1000),stored=False))
    def close(self):
        self.server.shutdown(); self.server.server_close()
