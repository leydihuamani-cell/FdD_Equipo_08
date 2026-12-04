import queue
import threading
import unicodedata

import serial

DESCONECTADO = "__DESCONECTADO__"
PUERTO_TCP = 3333
CODIGOS = {"metal": "M", "paper": "P", "plastic": "L"}
MATERIALES = {codigo: material for material, codigo in CODIGOS.items()}
SINONIMOS = {
    "metal": "metal", "metales": "metal", "lata": "metal", "latas": "metal", "aluminio": "metal",
    "paper": "paper", "papel": "paper", "papeles": "paper", "carton": "paper", "cardboard": "paper",
    "plastic": "plastic", "plastico": "plastic", "plasticos": "plastic",
}


def material_canonico(nombre):
    texto = unicodedata.normalize("NFKD", str(nombre)).encode("ascii", "ignore").decode().strip().lower()
    return SINONIMOS.get(texto, texto)


def direccion(valor):
    valor = valor.strip()
    if valor.lower().startswith(("socket://", "com", "/dev/")):
        return valor
    if ":" in valor:
        return f"socket://{valor}"
    return f"socket://{valor}:{PUERTO_TCP}"


class ConexionESP32:
    def __init__(self):
        self.serial = None
        self.destino = None
        self.mensajes = queue.Queue()
        self._candado = threading.Lock()

    @property
    def conectado(self):
        return self.serial is not None

    def conectar(self, valor, baudios=115200):
        self.desconectar()
        destino = direccion(valor)
        conexion = serial.serial_for_url(destino, baudrate=baudios, timeout=0.2, write_timeout=2)
        self.serial = conexion
        self.destino = destino
        threading.Thread(target=self._leer, args=(conexion,), daemon=True).start()

    def _leer(self, conexion):
        pendiente = b""
        while self.serial is conexion:
            try:
                datos = conexion.read(max(1, conexion.in_waiting))
            except Exception as e:
                if self.serial is conexion:
                    self.serial = None
                    self.mensajes.put(f"{DESCONECTADO},{e}")
                return
            if not datos:
                continue
            pendiente += datos
            while b"\n" in pendiente:
                linea, pendiente = pendiente.split(b"\n", 1)
                texto = linea.decode("utf-8", errors="ignore").strip()
                if texto:
                    self.mensajes.put(texto)

    def enviar(self, linea):
        conexion = self.serial
        if conexion is None:
            return False
        try:
            with self._candado:
                conexion.write((linea + "\n").encode("ascii", errors="ignore"))
            return True
        except Exception as e:
            self.serial = None
            self.mensajes.put(f"{DESCONECTADO},{e}")
            return False

    def desconectar(self):
        conexion = self.serial
        self.serial = None
        self.destino = None
        if conexion is not None:
            try:
                conexion.close()
            except Exception:
                pass


class Clasificador:
    def __init__(self, tiempo_minimo=2.0, cuadros_confirmar=3, esperar_vacio=True, cuadros_vacio=3):
        self.tiempo_minimo = tiempo_minimo
        self.cuadros_confirmar = cuadros_confirmar
        self.esperar_vacio = esperar_vacio
        self.cuadros_vacio = cuadros_vacio
        self.reiniciar()

    def reiniciar(self):
        self.clase_racha = None
        self.racha = 0
        self.confianza_racha = 0.0
        self.vacios = 0
        self.armado = True
        self.ultimo_envio = float("-inf")
        self.ultima_confianza = 0.0

    def restante(self, ahora):
        return max(0.0, self.tiempo_minimo - (ahora - self.ultimo_envio))

    def analizando(self, ahora):
        return self.racha > 0 and (self.armado or not self.esperar_vacio) and self.restante(ahora) <= 0

    def estado(self, ahora):
        if self.restante(ahora) > 0:
            return f"Espera {self.restante(ahora):.1f} s"
        if self.esperar_vacio and not self.armado:
            return "Esperando zona vacía"
        if self.racha:
            return f"Confirmando {self.racha}/{self.cuadros_confirmar}"
        return "Listo"

    def procesar(self, detecciones, ahora):
        if detecciones:
            mejor = max(detecciones, key=lambda d: d["confianza"])
            self.vacios = 0
            if mejor["clase"] == self.clase_racha:
                self.racha += 1
                self.confianza_racha = max(self.confianza_racha, mejor["confianza"])
            else:
                self.clase_racha = mejor["clase"]
                self.racha = 1
                self.confianza_racha = mejor["confianza"]
        else:
            self.vacios += 1
            self.racha = 0
            self.clase_racha = None
            self.confianza_racha = 0.0
            if self.vacios >= self.cuadros_vacio:
                self.armado = True
        if not self.esperar_vacio:
            self.armado = True
        if self.armado and self.restante(ahora) <= 0 and self.racha >= self.cuadros_confirmar:
            clase = self.clase_racha
            self.ultima_confianza = self.confianza_racha
            self.ultimo_envio = ahora
            self.racha = 0
            self.confianza_racha = 0.0
            self.armado = False
            return clase
        return None
