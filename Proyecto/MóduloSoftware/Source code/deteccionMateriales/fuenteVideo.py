import threading
import time
import urllib.request

import cv2
import numpy as np


class CamaraStream:
    def __init__(self, url, tiempo_espera=5):
        self.url = url
        self.tiempo_espera = tiempo_espera
        self.fps = 0.0
        self.error = None
        self.conectado = False
        self._frame = None
        self._numero = 0
        self._entregado = 0
        self._condicion = threading.Condition()
        self._activo = True
        self._hilo = threading.Thread(target=self._leer, daemon=True)
        self._hilo.start()

    def _leer(self):
        while self._activo:
            try:
                with urllib.request.urlopen(self.url, timeout=self.tiempo_espera) as respuesta:
                    self.conectado = True
                    self.error = None
                    self._consumir(respuesta)
            except Exception as e:
                self.error = str(e)
            self.conectado = False
            if self._activo:
                time.sleep(1)

    def _consumir(self, respuesta):
        leer = respuesta.read1 if hasattr(respuesta, "read1") else respuesta.read
        buffer = bytearray()
        cuadros, inicio = 0, time.time()
        while self._activo:
            datos = leer(65536)
            if not datos:
                return
            buffer.extend(datos)
            while True:
                a = buffer.find(b"\xff\xd8")
                if a == -1:
                    buffer.clear()
                    break
                b = buffer.find(b"\xff\xd9", a + 2)
                if b == -1:
                    if a > 0:
                        del buffer[:a]
                    break
                jpg = bytes(buffer[a:b + 2])
                del buffer[:b + 2]
                frame = cv2.imdecode(np.frombuffer(jpg, np.uint8), cv2.IMREAD_COLOR)
                if frame is None:
                    continue
                with self._condicion:
                    self._frame = frame
                    self._numero += 1
                    self._condicion.notify_all()
                cuadros += 1
                transcurrido = time.time() - inicio
                if transcurrido >= 1:
                    self.fps = cuadros / transcurrido
                    cuadros, inicio = 0, time.time()
            if len(buffer) > 4_000_000:
                buffer.clear()

    def read(self, timeout=2.0):
        with self._condicion:
            if not self._condicion.wait_for(lambda: self._numero != self._entregado or not self._activo, timeout):
                return False, None
            if self._frame is None:
                return False, None
            self._entregado = self._numero
            return True, self._frame.copy()

    def isOpened(self):
        return self._activo

    def get(self, propiedad):
        if self._frame is None:
            return 0
        if propiedad == cv2.CAP_PROP_FRAME_WIDTH:
            return self._frame.shape[1]
        if propiedad == cv2.CAP_PROP_FRAME_HEIGHT:
            return self._frame.shape[0]
        if propiedad == cv2.CAP_PROP_FPS:
            return self.fps
        return 0

    def set(self, propiedad, valor):
        return False

    def release(self):
        self._activo = False
        with self._condicion:
            self._condicion.notify_all()


def url_stream(valor):
    valor = valor.strip()
    if valor.startswith(("http://", "https://")):
        return valor
    if ":" in valor:
        return f"http://{valor}/stream"
    return f"http://{valor}:81/stream"


def url_base(url):
    sin_protocolo = url.split("://", 1)[-1]
    host = sin_protocolo.split("/", 1)[0].split(":", 1)[0]
    return f"http://{host}"


def abrir_fuente(valor, ancho=1280, alto=720, fps=30):
    valor = str(valor).strip()
    if valor.isdigit():
        cap = cv2.VideoCapture(int(valor), cv2.CAP_DSHOW)
        cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*"MJPG"))
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, ancho)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, alto)
        cap.set(cv2.CAP_PROP_FPS, fps)
        cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        return cap, f"camara USB {valor}"
    url = url_stream(valor)
    return CamaraStream(url), url
