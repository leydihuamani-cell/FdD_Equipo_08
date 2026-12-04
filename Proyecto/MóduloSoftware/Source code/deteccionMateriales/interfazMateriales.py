import csv
import json
import queue
import socket
import threading
import time
import tkinter as tk
from datetime import datetime
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

import cv2
import numpy as np
from PIL import Image, ImageTk

from controlESP32 import CODIGOS, DESCONECTADO, MATERIALES, Clasificador, ConexionESP32, material_canonico
from fuenteVideo import CamaraStream, url_stream
from selecta_web import Monitor

CARPETA = Path(__file__).resolve().parent
MODELO_POR_DEFECTO = CARPETA / "best_materiales.pt"
ARCHIVO_CONFIG = CARPETA / "configuracion.json"
ARCHIVO_CLASIFICADOS = CARPETA / "clasificados.csv"
CARPETA_CAPTURAS = CARPETA / "capturas"
IMGSZ = 512
IOU = 0.70
OPACIDAD = 0.45
MAX_REGISTRO = 200
PUERTO_INSTANCIA_UNICA = 47613

NOMBRES = {"metal": "Metal", "paper": "Papel", "plastic": "Plástico"}
NOMBRES_IMAGEN = {"metal": "Metal", "paper": "Papel", "plastic": "Plastico"}
COLORES_RGB = {"metal": (171, 71, 188), "paper": (30, 136, 229), "plastic": (251, 140, 0)}
COLORES_EXTRA = [(0, 200, 83), (229, 57, 53), (0, 172, 193), (124, 179, 66), (255, 202, 40)]

CONFIG_POR_DEFECTO = {
    "confianza": 0.50,
    "esp32": "",
    "tiempo_minimo": 2.0,
    "cuadros_confirmar": 3,
    "esperar_vacio": True,
    "validez_camara": 15000,
    "espera_sensores": 3000,
    "confirmacion_sensores": 150,
    "compuertas": [
        {"material": "metal", "reposo": 90, "activo": 30, "retardo_camara": 2000, "retardo_sensor": 800, "abierta": 1200},
        {"material": "paper", "reposo": 90, "activo": 30, "retardo_camara": 2500, "retardo_sensor": 1300, "abierta": 1200},
        {"material": "plastic", "reposo": 90, "activo": 30, "retardo_camara": 3000, "retardo_sensor": 1800, "abierta": 1200},
    ],
}

FONDO = "#f4f6f8"
PANEL = "#ffffff"
TEXTO = "#1f2933"
TEXTO_SUAVE = "#616e7c"
ACENTO = "#1e88e5"
VERDE = "#2e7d32"
ROJO = "#c62828"
FONDO_VIDEO = "#111418"


def nombre_clase(clase):
    return NOMBRES.get(clase, clase.capitalize())


def color_clase(clase, indice=0):
    return COLORES_RGB.get(clase, COLORES_EXTRA[indice % len(COLORES_EXTRA)])


def hex_color(rgb):
    return "#%02x%02x%02x" % rgb


def leer_imagen(ruta):
    datos = np.fromfile(str(ruta), dtype=np.uint8)
    return cv2.imdecode(datos, cv2.IMREAD_COLOR)


def guardar_imagen(ruta, imagen):
    ok, datos = cv2.imencode(Path(ruta).suffix or ".png", imagen)
    if ok:
        datos.tofile(str(ruta))
    return ok


def cargar_config():
    config = json.loads(json.dumps(CONFIG_POR_DEFECTO))
    if ARCHIVO_CONFIG.exists():
        try:
            guardada = json.loads(ARCHIVO_CONFIG.read_text(encoding="utf-8"))
            config.update({k: v for k, v in guardada.items() if k in config})
        except (ValueError, OSError):
            pass
    for defecto, compuerta in zip(CONFIG_POR_DEFECTO["compuertas"], config["compuertas"]):
        anterior = compuerta.pop("retardo", None)
        for clave, valor in defecto.items():
            compuerta.setdefault(clave, anterior if anterior is not None and clave.startswith("retardo") else valor)
    return config


class ImagenFija:
    def __init__(self, ruta):
        self.frame = leer_imagen(ruta)
        self.entregada = False

    def read(self):
        if self.frame is not None and not self.entregada:
            self.entregada = True
            return True, self.frame.copy()
        time.sleep(0.1)
        return False, None

    def isOpened(self):
        return self.frame is not None

    def release(self):
        pass


class VideoArchivo:
    def __init__(self, ruta):
        self.cap = cv2.VideoCapture(str(ruta))
        fps = self.cap.get(cv2.CAP_PROP_FPS)
        self.intervalo = 1 / fps if fps and fps > 1 else 1 / 25
        self.siguiente = time.time()

    def read(self):
        espera = self.siguiente - time.time()
        if espera > 0:
            time.sleep(espera)
        self.siguiente = max(self.siguiente + self.intervalo, time.time())
        ok, frame = self.cap.read()
        if not ok:
            self.cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
            ok, frame = self.cap.read()
        return ok, frame

    def isOpened(self):
        return self.cap.isOpened()

    def release(self):
        self.cap.release()


class CamaraUSB:
    def __init__(self, indice):
        self.cap = cv2.VideoCapture(indice, cv2.CAP_DSHOW)
        self.cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*"MJPG"))
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
        self.cap.set(cv2.CAP_PROP_FPS, 30)
        self.cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)

    def read(self):
        return self.cap.read()

    def isOpened(self):
        return self.cap.isOpened() and self.cap.read()[0]

    def release(self):
        self.cap.release()


class StreamESP32:
    def __init__(self, valor):
        self.url = url_stream(valor)
        self.cam = CamaraStream(self.url)

    def read(self):
        return self.cam.read(timeout=1)

    def isOpened(self):
        return self.cam.read(timeout=10)[0]

    def release(self):
        self.cam.release()


def extraer_detecciones(resultado, nombres):
    detecciones = []
    if resultado.boxes is None or len(resultado.boxes) == 0:
        return detecciones
    poligonos = resultado.masks.xy if resultado.masks is not None else [None] * len(resultado.boxes)
    cajas = resultado.boxes.xyxy.tolist()
    clases = resultado.boxes.cls.tolist()
    confianzas = resultado.boxes.conf.tolist()
    for caja, clase, confianza, poligono in zip(cajas, clases, confianzas, poligonos):
        detecciones.append({
            "clase": material_canonico(nombres[int(clase)]),
            "confianza": float(confianza),
            "caja": tuple(int(v) for v in caja),
            "poligono": poligono.astype(np.int32) if poligono is not None and len(poligono) >= 3 else None,
        })
    return detecciones


class VentanaCompuertas:
    def __init__(self, app):
        self.app = app
        self.ventana = tk.Toplevel(app.raiz)
        self.ventana.title("Configurar compuertas")
        self.ventana.configure(bg=PANEL)
        self.ventana.resizable(False, False)
        self.ventana.transient(app.raiz)

        marco = ttk.Frame(self.ventana, style="Panel.TFrame", padding=16)
        marco.pack(fill=tk.BOTH, expand=True)
        ttk.Label(marco, text="Compuertas (servos de 180°)", style="Titulo.TLabel").grid(row=0, column=0, columnspan=8, sticky=tk.W)
        ttk.Label(marco, style="Suave.TLabel", wraplength=860, justify=tk.LEFT,
                  text="Si la cámara reconoce el objeto, la compuerta de su material espera el retardo desde la cámara, "
                       "gira al ángulo activo, se queda así el tiempo abierta y vuelve a reposo. Si no lo reconoce, al pasar "
                       "el IR se espera a que el objeto llegue a cualquier sensor; desde ese momento cuenta el retardo desde "
                       "el sensor. Si ningún sensor lo detecta, ninguna compuerta se mueve."
                  ).grid(row=1, column=0, columnspan=9, sticky=tk.W, pady=(2, 12))

        titulos = ("Compuerta", "Material", "Reposo (°)", "Activo (°)", "Retardo\ndesde cámara (ms)",
                   "Retardo\ndesde sensor (ms)", "Abierta (ms)", "", "")
        for columna, titulo in enumerate(titulos):
            ttk.Label(marco, text=titulo, style="Panel.TLabel").grid(row=2, column=columna, padx=6, sticky=tk.W)

        opciones = [nombre_clase(c) for c in CODIGOS]
        self.filas = []
        for i, compuerta in enumerate(app.config["compuertas"]):
            fila = 3 + i
            ttk.Label(marco, text=str(i + 1), style="Titulo.TLabel").grid(row=fila, column=0, padx=6, pady=4)
            material = tk.StringVar(value=nombre_clase(compuerta["material"]))
            ttk.Combobox(marco, textvariable=material, values=opciones, state="readonly", width=10).grid(row=fila, column=1, padx=6)
            variables = {"material": material}
            for columna, (clave, maximo, paso) in enumerate((("reposo", 180, 5), ("activo", 180, 5),
                                                              ("retardo_camara", 60000, 100), ("retardo_sensor", 60000, 100),
                                                              ("abierta", 30000, 100)), start=2):
                variable = tk.IntVar(value=int(compuerta[clave]))
                ttk.Spinbox(marco, from_=0, to=maximo, increment=paso, textvariable=variable, width=8).grid(row=fila, column=columna, padx=6)
                variables[clave] = variable
            ttk.Button(marco, text="Probar", command=lambda n=i: self.probar(n)).grid(row=fila, column=7, padx=(10, 4))
            ttk.Button(marco, text="Simular cámara", command=lambda n=i: self.simular_camara(n)).grid(row=fila, column=8, padx=4)
            self.filas.append(variables)

        generales = ttk.Frame(marco, style="Panel.TFrame")
        generales.grid(row=6, column=0, columnspan=9, sticky=tk.W, pady=(14, 0))
        self.var_validez = tk.IntVar(value=int(app.config["validez_camara"]))
        self.var_espera = tk.IntVar(value=int(app.config["espera_sensores"]))
        self.var_confirmacion = tk.IntVar(value=int(app.config["confirmacion_sensores"]))
        for fila, (texto, variable, minimo, maximo, paso, ayuda) in enumerate((
                ("Validez del resultado de cámara (ms)", self.var_validez, 100, 60000, 500,
                 "Tiempo máximo desde que la cámara reconoce el objeto hasta que pasa el IR."),
                ("Espera máxima hasta los sensores (ms)", self.var_espera, 100, 60000, 500,
                 "Si un objeto no reconocido pasa el IR y no llega a ningún sensor en este tiempo, queda no identificado."),
                ("Confirmación entre sensores (ms)", self.var_confirmacion, 0, 2000, 50,
                 "Tras activarse el primer sensor, espera este tiempo por si el inductivo también se activa (metal)."))):
            ttk.Label(generales, text=texto, style="Panel.TLabel").grid(row=fila, column=0, sticky=tk.W, pady=(0, 6))
            ttk.Spinbox(generales, from_=minimo, to=maximo, increment=paso, textvariable=variable, width=8).grid(row=fila, column=1, padx=8, pady=(0, 6))
            ttk.Label(generales, text=ayuda, style="Suave.TLabel").grid(row=fila, column=2, sticky=tk.W, pady=(0, 6))

        botones = ttk.Frame(marco, style="Panel.TFrame")
        botones.grid(row=7, column=0, columnspan=9, sticky=tk.EW, pady=(14, 0))
        ttk.Button(botones, text="Simular paso por IR", command=self.simular_ir).pack(side=tk.LEFT)
        ttk.Button(botones, text="Cerrar", command=self.ventana.destroy).pack(side=tk.RIGHT)
        ttk.Button(botones, text="Guardar y enviar", style="Acento.TButton", command=self.guardar).pack(side=tk.RIGHT, padx=8)

    def leer(self):
        inverso = {nombre_clase(c): c for c in CODIGOS}
        compuertas = []
        try:
            for variables in self.filas:
                claves = ("reposo", "activo", "retardo_camara", "retardo_sensor", "abierta")
                compuerta = {clave: int(variables[clave].get()) for clave in claves}
                compuerta["material"] = inverso[variables["material"].get()]
                for clave in ("reposo", "activo"):
                    compuerta[clave] = max(0, min(180, compuerta[clave]))
                for clave in ("retardo_camara", "retardo_sensor"):
                    compuerta[clave] = max(0, min(60000, compuerta[clave]))
                compuerta["abierta"] = max(0, min(30000, compuerta["abierta"]))
                compuertas.append(compuerta)
            generales = {
                "validez_camara": max(100, min(60000, int(self.var_validez.get()))),
                "espera_sensores": max(100, min(60000, int(self.var_espera.get()))),
                "confirmacion_sensores": max(0, min(2000, int(self.var_confirmacion.get()))),
            }
        except (tk.TclError, ValueError, KeyError):
            messagebox.showerror("Compuertas", "Revisa los valores: deben ser números enteros.", parent=self.ventana)
            return None
        materiales = [c["material"] for c in compuertas]
        if len(set(materiales)) != len(materiales):
            messagebox.showerror("Compuertas", "Cada compuerta debe tener un material distinto.", parent=self.ventana)
            return None
        return compuertas, generales

    def guardar(self):
        datos = self.leer()
        if datos is None:
            return False
        self.app.config["compuertas"] = datos[0]
        self.app.config.update(datos[1])
        self.app.guardar_config()
        self.app.reconstruir_clases()
        if self.app.esp32.conectado:
            self.app.enviar_config_esp32()
            self.app.registrar("Configuración de compuertas enviada")
        else:
            self.app.registrar("Configuración de compuertas guardada (ESP32 desconectado)")
        return True

    def probar(self, indice):
        if self.app.exigir_esp32(self.ventana) and self.guardar():
            self.app.esp32.enviar(f"T,{indice + 1}")

    def simular_camara(self, indice):
        if self.app.exigir_esp32(self.ventana) and self.guardar():
            material = self.app.config["compuertas"][indice]["material"]
            self.app.enviar_objeto(material, 0.99, simulado=True)

    def simular_ir(self):
        if self.app.exigir_esp32(self.ventana):
            self.app.esp32.enviar("I")
            self.app.registrar("Paso por IR simulado")


class Aplicacion:
    def __init__(self, raiz):
        self.raiz = raiz
        self.raiz.title("Detección y clasificación de materiales")
        self.raiz.geometry("1340x880")
        self.raiz.minsize(1060, 820)
        self.raiz.configure(bg=FONDO)

        self.config = cargar_config()
        self.tareas_ui = queue.Queue()
        self.candado = threading.Lock()
        self.activo = True
        self.fuente = None
        self.descripcion_fuente = "Sin fuente"
        self.generacion = 0
        self.frame = None
        self.frame_id = 0
        self.resultado = None
        self.resultado_procesado = None
        self.congelado = None
        self.modelo = None
        self.ruta_modelo = None
        self.nombres_modelo = {}
        self.modelo_nuevo = False
        self.error_modelo = None
        self.fps_fuente = 0.0
        self.fps_modelo = 0.0
        self.ms_modelo = 0.0
        self.conf = float(self.config["confianza"])
        self.pausado = False
        self.visibles = []
        self.ultimo_dibujo = None
        self.ultima_actualizacion = 0.0
        self.imagen_tk = None
        self.filtros = {}
        self.filas_clase = {}
        self.por_camara = {}
        self.por_sensores = {}
        self.no_identificados = 0
        self.pendientes = 0
        self.estado_vision = None
        self.esp32_listo = False
        self.conectando = False
        self.esp32 = ConexionESP32()
        self.monitor = Monitor()
        self.clasificador = Clasificador(self.config["tiempo_minimo"], self.config["cuadros_confirmar"], self.config["esperar_vacio"])
        self.ventana_compuertas = None

        self.var_fuente = tk.StringVar(value="http://172.23.186.56:81/stream")
        self.var_conf = tk.DoubleVar(value=self.conf)
        self.var_mascaras = tk.BooleanVar(value=True)
        self.var_cajas = tk.BooleanVar(value=False)
        self.var_etiquetas = tk.BooleanVar(value=True)
        self.var_estado = tk.StringVar(value="Cargando modelo...")
        self.var_total = tk.StringVar(value="0")
        self.var_esp32 = tk.StringVar(value=self.config["esp32"])
        self.var_tiempo = tk.DoubleVar(value=self.config["tiempo_minimo"])
        self.var_confirmar = tk.IntVar(value=self.config["cuadros_confirmar"])
        self.var_vacio = tk.BooleanVar(value=self.config["esperar_vacio"])
        self.var_auto = tk.BooleanVar(value=False)
        self.var_estado_envio = tk.StringVar(value="Envío automático apagado")
        self.var_pendientes = tk.StringVar(value="")
        self.var_no_identificados = tk.StringVar(value="No identificados: 0")

        self.configurar_estilos()
        self.construir_interfaz()

        threading.Thread(target=self.bucle_captura, daemon=True).start()
        threading.Thread(target=self.bucle_inferencia, daemon=True).start()

        if MODELO_POR_DEFECTO.exists():
            self.cargar_modelo(MODELO_POR_DEFECTO)
        else:
            self.var_estado.set("No se encontró best_materiales.pt: usa 'Cambiar modelo'")

        self.raiz.protocol("WM_DELETE_WINDOW", self.cerrar)
        self.raiz.bind("<space>", lambda e: self.alternar_pausa() if not isinstance(e.widget, (tk.Entry, ttk.Entry)) else None)
        self.raiz.after(30, self.refrescar)

    def configurar_estilos(self):
        estilo = ttk.Style()
        estilo.theme_use("clam")
        estilo.configure(".", background=FONDO, foreground=TEXTO, font=("Segoe UI", 10))
        estilo.configure("Panel.TFrame", background=PANEL)
        estilo.configure("Panel.TLabel", background=PANEL, foreground=TEXTO)
        estilo.configure("Suave.TLabel", background=PANEL, foreground=TEXTO_SUAVE, font=("Segoe UI", 9))
        estilo.configure("Titulo.TLabel", background=PANEL, foreground=TEXTO, font=("Segoe UI Semibold", 11))
        estilo.configure("Valor.TLabel", background=PANEL, foreground=ACENTO, font=("Segoe UI Semibold", 11))
        estilo.configure("Grande.TLabel", background=PANEL, foreground=TEXTO, font=("Segoe UI Semibold", 22))
        estilo.configure("Conteo.TLabel", background=PANEL, foreground=TEXTO, font=("Segoe UI Semibold", 13))
        estilo.configure("Conectado.TLabel", background=PANEL, foreground=VERDE, font=("Segoe UI Semibold", 9))
        estilo.configure("Desconectado.TLabel", background=PANEL, foreground=ROJO, font=("Segoe UI Semibold", 9))
        estilo.configure("Barra.TFrame", background=FONDO)
        estilo.configure("Estado.TLabel", background=FONDO, foreground=TEXTO_SUAVE, font=("Segoe UI", 9))
        estilo.configure("Panel.TCheckbutton", background=PANEL, foreground=TEXTO)
        estilo.map("Panel.TCheckbutton", background=[("active", PANEL)])
        estilo.configure("Auto.TCheckbutton", background=PANEL, foreground=TEXTO, font=("Segoe UI Semibold", 10))
        estilo.map("Auto.TCheckbutton", background=[("active", PANEL)])
        estilo.configure("Panel.Horizontal.TScale", background=PANEL)
        estilo.configure("Acento.TButton", background=ACENTO, foreground="#ffffff", borderwidth=0, padding=(12, 6))
        estilo.map("Acento.TButton", background=[("active", "#1565c0"), ("disabled", "#90caf9")])
        estilo.configure("TButton", padding=(10, 5))
        estilo.configure("Treeview", rowheight=22, font=("Segoe UI", 9))
        estilo.configure("Treeview.Heading", font=("Segoe UI Semibold", 9))

    def construir_interfaz(self):
        barra = ttk.Frame(self.raiz, style="Barra.TFrame", padding=(12, 10))
        barra.pack(side=tk.TOP, fill=tk.X)

        ttk.Label(barra, text="Cámara:", style="Estado.TLabel").pack(side=tk.LEFT)
        combo = ttk.Combobox(barra, textvariable=self.var_fuente, width=26,
                             values=["0", "1", "2", "172.23.186.56", "http://172.23.186.56:81/stream"])
        combo.pack(side=tk.LEFT, padx=(6, 6))
        combo.bind("<Return>", lambda e: self.conectar_fuente())
        ttk.Button(barra, text="Conectar", style="Acento.TButton", command=self.conectar_fuente).pack(side=tk.LEFT)
        ttk.Button(barra, text="Abrir imagen", command=self.abrir_imagen).pack(side=tk.LEFT, padx=(12, 0))
        ttk.Button(barra, text="Abrir video", command=self.abrir_video).pack(side=tk.LEFT, padx=(6, 0))
        ttk.Button(barra, text="Desconectar", command=self.desconectar_fuente).pack(side=tk.LEFT, padx=(6, 0))

        ttk.Button(barra, text="Cambiar modelo", command=self.elegir_modelo).pack(side=tk.RIGHT)
        self.etiqueta_modelo = ttk.Label(barra, text="Modelo: -", style="Estado.TLabel")
        self.etiqueta_modelo.pack(side=tk.RIGHT, padx=(0, 10))

        estado = ttk.Frame(self.raiz, style="Barra.TFrame", padding=(12, 4))
        estado.pack(side=tk.BOTTOM, fill=tk.X)
        ttk.Label(estado, textvariable=self.var_estado, style="Estado.TLabel").pack(side=tk.LEFT)

        cuerpo = ttk.Frame(self.raiz, style="Barra.TFrame", padding=(12, 0, 12, 0))
        cuerpo.pack(side=tk.TOP, fill=tk.BOTH, expand=True)

        panel = ttk.Frame(cuerpo, style="Panel.TFrame", padding=(14, 12), width=400)
        panel.pack(side=tk.RIGHT, fill=tk.Y, padx=(12, 0))
        panel.pack_propagate(False)

        self.lienzo = tk.Canvas(cuerpo, bg=FONDO_VIDEO, highlightthickness=0)
        self.lienzo.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.item_imagen = self.lienzo.create_image(0, 0, anchor=tk.NW)
        self.item_mensaje = self.lienzo.create_text(0, 0, text="Conecta una cámara o abre una imagen",
                                                    fill="#9aa5b1", font=("Segoe UI", 13))

        self.construir_panel(panel)

    def construir_panel(self, panel):
        fila_total = ttk.Frame(panel, style="Panel.TFrame")
        fila_total.pack(fill=tk.X)
        ttk.Label(fila_total, text="Materiales", style="Titulo.TLabel").pack(side=tk.LEFT, pady=(8, 0))
        ttk.Label(fila_total, text=" objetos en vista", style="Suave.TLabel").pack(side=tk.RIGHT, pady=(12, 0))
        ttk.Label(fila_total, textvariable=self.var_total, style="Grande.TLabel").pack(side=tk.RIGHT)

        self.marco_clases = ttk.Frame(panel, style="Panel.TFrame")
        self.marco_clases.pack(fill=tk.X, pady=(2, 0))
        ttk.Label(self.marco_clases, text="Cargando clases...", style="Suave.TLabel").pack(anchor=tk.W)
        ttk.Label(panel, textvariable=self.var_no_identificados, style="Suave.TLabel").pack(anchor=tk.E)

        ttk.Separator(panel).pack(fill=tk.X, pady=6)

        fila = ttk.Frame(panel, style="Panel.TFrame")
        fila.pack(fill=tk.X)
        ttk.Label(fila, text="Confianza mínima", style="Panel.TLabel").pack(side=tk.LEFT)
        self.valor_conf = ttk.Label(fila, text=f"{self.conf:.2f}", style="Valor.TLabel")
        self.valor_conf.pack(side=tk.RIGHT)
        ttk.Scale(panel, from_=0.05, to=0.95, variable=self.var_conf, command=self.cambiar_conf,
                  style="Panel.Horizontal.TScale").pack(fill=tk.X, pady=(2, 4))
        opciones = ttk.Frame(panel, style="Panel.TFrame")
        opciones.pack(fill=tk.X)
        ttk.Checkbutton(opciones, text="Máscaras", variable=self.var_mascaras, style="Panel.TCheckbutton").pack(side=tk.LEFT)
        ttk.Checkbutton(opciones, text="Cajas", variable=self.var_cajas, style="Panel.TCheckbutton").pack(side=tk.LEFT, padx=8)
        ttk.Checkbutton(opciones, text="Etiquetas", variable=self.var_etiquetas, style="Panel.TCheckbutton").pack(side=tk.LEFT)

        ttk.Separator(panel).pack(fill=tk.X, pady=8)

        cabecera = ttk.Frame(panel, style="Panel.TFrame")
        cabecera.pack(fill=tk.X)
        ttk.Label(cabecera, text="ESP32", style="Titulo.TLabel").pack(side=tk.LEFT)
        self.etiqueta_esp32 = ttk.Label(cabecera, text="● Desconectado", style="Desconectado.TLabel")
        self.etiqueta_esp32.pack(side=tk.RIGHT)
        fila = ttk.Frame(panel, style="Panel.TFrame")
        fila.pack(fill=tk.X, pady=(4, 0))
        ttk.Label(fila, text="IP", style="Panel.TLabel").pack(side=tk.LEFT, padx=(0, 6))
        entrada = ttk.Entry(fila, textvariable=self.var_esp32)
        entrada.pack(side=tk.LEFT, fill=tk.X, expand=True)
        entrada.bind("<Return>", lambda e: self.alternar_esp32())
        self.boton_esp32 = ttk.Button(fila, text="Conectar", command=self.alternar_esp32)
        self.boton_esp32.pack(side=tk.LEFT, padx=(6, 0))

        ttk.Separator(panel).pack(fill=tk.X, pady=8)

        ttk.Label(panel, text="Control de tiempo", style="Titulo.TLabel").pack(anchor=tk.W)
        rejilla = ttk.Frame(panel, style="Panel.TFrame")
        rejilla.pack(fill=tk.X, pady=(4, 0))
        ttk.Label(rejilla, text="Tiempo mínimo entre objetos (s)", style="Panel.TLabel").grid(row=0, column=0, sticky=tk.W)
        ttk.Spinbox(rejilla, from_=0, to=60, increment=0.5, textvariable=self.var_tiempo, width=6,
                    command=self.aplicar_tiempos).grid(row=0, column=1, sticky=tk.E, pady=2)
        ttk.Label(rejilla, text="Cuadros seguidos para confirmar", style="Panel.TLabel").grid(row=1, column=0, sticky=tk.W)
        ttk.Spinbox(rejilla, from_=1, to=30, increment=1, textvariable=self.var_confirmar, width=6,
                    command=self.aplicar_tiempos).grid(row=1, column=1, sticky=tk.E, pady=2)
        rejilla.columnconfigure(0, weight=1)
        for hijo in rejilla.winfo_children():
            if isinstance(hijo, ttk.Spinbox):
                hijo.bind("<FocusOut>", lambda e: self.aplicar_tiempos())
                hijo.bind("<Return>", lambda e: self.aplicar_tiempos())
        ttk.Checkbutton(panel, text="Esperar a que la zona quede vacía", variable=self.var_vacio,
                        style="Panel.TCheckbutton", command=self.aplicar_tiempos).pack(anchor=tk.W, pady=(2, 0))
        ttk.Checkbutton(panel, text="Envío automático al ESP32", variable=self.var_auto,
                        style="Auto.TCheckbutton", command=self.alternar_auto).pack(anchor=tk.W, pady=(4, 0))
        ttk.Label(panel, textvariable=self.var_estado_envio, style="Suave.TLabel").pack(anchor=tk.W)

        fila = ttk.Frame(panel, style="Panel.TFrame")
        fila.pack(fill=tk.X, pady=(6, 0))
        ttk.Button(fila, text="Compuertas…", command=self.abrir_compuertas).pack(side=tk.LEFT, expand=True, fill=tk.X)
        ttk.Button(fila, text="Reiniciar ESP32", command=self.reiniciar_esp32).pack(side=tk.LEFT, expand=True, fill=tk.X, padx=(4, 0))

        botones = ttk.Frame(panel, style="Panel.TFrame")
        botones.pack(side=tk.BOTTOM, fill=tk.X, pady=(6, 0))
        self.boton_pausa = ttk.Button(botones, text="Pausar", command=self.alternar_pausa)
        self.boton_pausa.pack(side=tk.LEFT, expand=True, fill=tk.X)
        ttk.Button(botones, text="Captura", command=self.guardar_captura).pack(side=tk.LEFT, expand=True, fill=tk.X, padx=(4, 0))

        ttk.Separator(panel).pack(fill=tk.X, pady=(8, 4))
        cabecera = ttk.Frame(panel, style="Panel.TFrame")
        cabecera.pack(fill=tk.X)
        ttk.Label(cabecera, text="Registro", style="Titulo.TLabel").pack(side=tk.LEFT)
        ttk.Label(cabecera, textvariable=self.var_pendientes, style="Suave.TLabel").pack(side=tk.RIGHT)
        marco = ttk.Frame(panel, style="Panel.TFrame")
        marco.pack(fill=tk.BOTH, expand=True, pady=(4, 0))
        self.registro = ttk.Treeview(marco, columns=("hora", "evento"), show="headings", height=4)
        self.registro.heading("hora", text="Hora")
        self.registro.heading("evento", text="Evento")
        self.registro.column("hora", width=64, minwidth=64, anchor=tk.CENTER, stretch=False)
        self.registro.column("evento", width=260, minwidth=200, anchor=tk.W, stretch=True)
        desplazar = ttk.Scrollbar(marco, orient=tk.VERTICAL, command=self.registro.yview)
        self.registro.configure(yscrollcommand=desplazar.set)
        desplazar.pack(side=tk.RIGHT, fill=tk.Y)
        self.registro.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

    def compuerta_de(self, clase):
        for i, compuerta in enumerate(self.config["compuertas"]):
            if compuerta["material"] == clase:
                return i + 1
        return None

    def reconstruir_clases(self):
        for hijo in self.marco_clases.winfo_children():
            hijo.destroy()
        self.filas_clase = {}
        cabecera = ttk.Frame(self.marco_clases, style="Panel.TFrame")
        cabecera.pack(fill=tk.X)
        for texto in ("sensores", "cámara", "en vista"):
            ttk.Label(cabecera, text=texto, style="Suave.TLabel", width=10, anchor=tk.E).pack(side=tk.RIGHT)
        for indice, clase in self.nombres_modelo.items():
            if clase not in self.filtros:
                self.filtros[clase] = tk.BooleanVar(value=True)
            fila = ttk.Frame(self.marco_clases, style="Panel.TFrame")
            fila.pack(fill=tk.X, pady=1)
            ttk.Checkbutton(fila, variable=self.filtros[clase], style="Panel.TCheckbutton").pack(side=tk.LEFT)
            muestra = tk.Canvas(fila, width=14, height=14, bg=PANEL, highlightthickness=0)
            muestra.create_rectangle(1, 1, 13, 13, fill=hex_color(color_clase(clase, indice)), outline="")
            muestra.pack(side=tk.LEFT, padx=(0, 6))
            compuerta = self.compuerta_de(clase)
            texto = nombre_clase(clase) + (f"  · comp. {compuerta}" if compuerta else "  · sin compuerta")
            ttk.Label(fila, text=texto, style="Panel.TLabel").pack(side=tk.LEFT)
            etiquetas = {}
            for clave in ("sensores", "camara", "vista"):
                etiqueta = ttk.Label(fila, text="0", style="Conteo.TLabel", width=6, anchor=tk.E)
                etiqueta.pack(side=tk.RIGHT, padx=(0, 6))
                etiquetas[clave] = etiqueta
            self.filas_clase[clase] = etiquetas

    def cambiar_conf(self, _):
        self.conf = round(self.var_conf.get(), 2)
        self.valor_conf.configure(text=f"{self.conf:.2f}")
        self.config["confianza"] = self.conf

    def aplicar_tiempos(self):
        try:
            tiempo = max(0.0, float(self.var_tiempo.get()))
            confirmar = max(1, int(self.var_confirmar.get()))
        except (tk.TclError, ValueError):
            return
        self.clasificador.tiempo_minimo = tiempo
        self.clasificador.cuadros_confirmar = confirmar
        self.clasificador.esperar_vacio = self.var_vacio.get()
        self.config.update({"tiempo_minimo": tiempo, "cuadros_confirmar": confirmar, "esperar_vacio": self.var_vacio.get()})
        self.guardar_config()

    def guardar_config(self):
        try:
            ARCHIVO_CONFIG.write_text(json.dumps(self.config, indent=2, ensure_ascii=False), encoding="utf-8")
        except OSError as e:
            self.registrar(f"No se pudo guardar la configuración: {e}")

    def registrar(self, texto):
        self.registro.insert("", 0, values=(datetime.now().strftime("%H:%M:%S"), texto))
        hijos = self.registro.get_children()
        if len(hijos) > MAX_REGISTRO:
            self.registro.delete(*hijos[MAX_REGISTRO:])

    def alternar_esp32(self):
        if self.conectando:
            return
        if self.esp32.conectado:
            self.esp32.desconectar()
            self.esp32_listo = False
            self.var_auto.set(False)
            self.var_estado_envio.set("Envío automático apagado")
            self.actualizar_estado_esp32()
            self.registrar("ESP32 desconectado")
            return
        valor = self.var_esp32.get().strip()
        if not valor:
            messagebox.showwarning("ESP32", "Escribe la IP del ESP32 (aparece en la LCD al encender).")
            return
        self.conectando = True
        self.etiqueta_esp32.configure(text="● Conectando...", style="Desconectado.TLabel")

        def tarea():
            try:
                self.esp32.conectar(valor)
                error = None
            except Exception as e:
                error = str(e)
            self.tareas_ui.put(lambda: self.fin_conexion(valor, error))

        threading.Thread(target=tarea, daemon=True).start()

    def fin_conexion(self, valor, error):
        self.conectando = False
        if error:
            self.actualizar_estado_esp32()
            messagebox.showerror("ESP32", f"No se pudo conectar con {valor}.\n\n{error}\n\n"
                                          "Revisa que el ESP32 esté encendido, en la misma red WiFi, y que la IP "
                                          "sea la que muestra su pantalla.")
            return
        self.config["esp32"] = valor
        self.guardar_config()
        self.esp32_listo = True
        self.pendientes = 0
        self.estado_vision = None
        self.enviar_config_esp32()
        self.esp32.enviar("S")
        self.actualizar_estado_esp32()
        self.registrar(f"Conectado a {self.esp32.destino.replace('socket://', '')}, configuración enviada")

    def actualizar_estado_esp32(self):
        if self.conectando:
            return
        if self.esp32.conectado:
            destino = self.esp32.destino.replace("socket://", "")
            texto = f"● {destino}" + ("" if self.esp32_listo else " (iniciando)")
            self.etiqueta_esp32.configure(text=texto, style="Conectado.TLabel")
            self.boton_esp32.configure(text="Desconectar")
            self.var_pendientes.set(f"Reconocidos antes del IR: {self.pendientes}")
        else:
            self.etiqueta_esp32.configure(text="● Desconectado", style="Desconectado.TLabel")
            self.boton_esp32.configure(text="Conectar")
            self.var_pendientes.set("")

    def enviar_config_esp32(self):
        for i, c in enumerate(self.config["compuertas"], start=1):
            self.esp32.enviar(f"C,{i},{CODIGOS[c['material']]},{c['reposo']},{c['activo']},"
                              f"{c['retardo_camara']},{c['retardo_sensor']},{c['abierta']}")
        self.esp32.enviar(f"P,{self.config['validez_camara']},{self.config['espera_sensores']},{self.config['confirmacion_sensores']}")

    def exigir_esp32(self, padre=None):
        if self.esp32.conectado:
            return True
        messagebox.showwarning("ESP32", "Conecta primero el ESP32.", parent=padre or self.raiz)
        return False

    def reiniciar_esp32(self):
        if self.exigir_esp32():
            self.esp32.enviar("R")
            self.pendientes = 0
            self.clasificador.reiniciar()
            self.registrar("ESP32 reiniciado: compuertas en reposo y resultados pendientes borrados")

    def abrir_compuertas(self):
        if self.ventana_compuertas and self.ventana_compuertas.ventana.winfo_exists():
            self.ventana_compuertas.ventana.lift()
            return
        self.ventana_compuertas = VentanaCompuertas(self)

    def alternar_auto(self):
        if self.var_auto.get():
            if not self.esp32.conectado:
                self.var_auto.set(False)
                self.exigir_esp32()
                return
            self.clasificador.reiniciar()
            self.estado_vision = None
            self.registrar("Envío automático activado")
        else:
            self.var_estado_envio.set("Envío automático apagado")
            if self.esp32.conectado:
                self.esp32.enviar("E,VACIO")
            self.registrar("Envío automático desactivado")

    def enviar_objeto(self, clase, confianza, simulado=False):
        codigo = CODIGOS.get(clase)
        if codigo is None:
            self.registrar(f"{nombre_clase(clase)} no se puede enviar al ESP32")
            return
        if not self.esp32.enviar(f"O,{codigo},{round(confianza * 100)}"):
            self.registrar(f"No se pudo enviar {nombre_clase(clase)}: ESP32 desconectado")
            return
        origen = "simulado" if simulado else f"{confianza:.0%}"
        self.registrar(f"Cámara reconoce {nombre_clase(clase)} ({origen})")
        if not simulado:
            nuevo = not ARCHIVO_CLASIFICADOS.exists()
            try:
                with ARCHIVO_CLASIFICADOS.open("a", newline="", encoding="utf-8-sig") as archivo:
                    escritor = csv.writer(archivo, delimiter=";")
                    if nuevo:
                        escritor.writerow(["fecha", "material", "confianza", "fuente"])
                    escritor.writerow([datetime.now().isoformat(timespec="seconds"), nombre_clase(clase),
                                       f"{confianza:.3f}", self.descripcion_fuente])
            except OSError:
                pass

    def enviar_estado_vision(self, ahora):
        estado = "ANALIZANDO" if self.clasificador.analizando(ahora) else "VACIO"
        if estado != self.estado_vision and self.esp32.enviar(f"E,{estado}"):
            self.estado_vision = estado

    def procesar_mensajes_esp32(self):
        self.monitor.connection(self.esp32.conectado and self.esp32_listo)
        while not self.esp32.mensajes.empty():
            mensaje = self.esp32.mensajes.get_nowait()
            partes = mensaje.split(",")
            tipo = partes[0]
            try:
                if tipo == DESCONECTADO:
                    self.esp32_listo = False
                    self.var_auto.set(False)
                    self.var_estado_envio.set("Envío automático apagado")
                    self.registrar("Se perdió la conexión con el ESP32")
                elif tipo == "LISTO":
                    self.esp32_listo = True
                    self.enviar_config_esp32()
                    self.estado_vision = None
                    self.registrar("ESP32 listo, configuración enviada")
                elif tipo == "CAMARA":
                    self.pendientes = int(partes[3])
                elif tipo == "PASO":
                    origen, codigo, compuerta = partes[1], partes[2], int(partes[3])
                    material = MATERIALES.get(codigo)
                    self.monitor.decision(codigo)
                    if origen == "CAMARA":
                        self.por_camara[material] = self.por_camara.get(material, 0) + 1
                    elif origen == "SENSORES":
                        self.por_sensores[material] = self.por_sensores.get(material, 0) + 1
                    if material is None:
                        self.no_identificados += 1
                        self.registrar("Objeto NO IDENTIFICADO: no llegó a ningún sensor a tiempo")
                    else:
                        destino = f"compuerta {compuerta} programada" if compuerta else "sin compuerta asignada"
                        fuente = "cámara" if origen == "CAMARA" else "sensores"
                        self.registrar(f"{nombre_clase(material)} por {fuente} → {destino}")
                elif tipo == "IR_CAMARA":
                    self.pendientes = int(partes[2])
                    material = MATERIALES.get(partes[1])
                    self.registrar(f"Pasó el IR: {nombre_clase(material) if material else partes[1]} ya clasificado por cámara")
                elif tipo == "ESPERA_SENSORES":
                    self.registrar("Pasó el IR un objeto sin reconocer: esperando a que llegue a un sensor")
                elif tipo == "SENSOR_IGNORADO":
                    self.registrar("Sensor activado por un objeto ya clasificado por cámara (ignorado)")
                elif tipo == "SENSORES":
                    texto = f"Sensores: inductivo {partes[1]}, cap. plástico {partes[2]}, cap. papel {partes[3]}"
                    if len(partes) >= 7 and partes[2] == "1" and partes[3] == "1":
                        primero = {"L": "plástico", "P": "papel", "=": "empate"}.get(partes[4], partes[4])
                        texto += f" · primero: {primero} (plástico {partes[5]} ms, papel {partes[6]} ms)"
                    self.registrar(texto)
                elif tipo == "DESCARTA":
                    self.pendientes = max(0, self.pendientes - 1)
                    material = MATERIALES.get(partes[1])
                    self.registrar(f"{nombre_clase(material) if material else partes[1]} reconocido por cámara no pasó por el IR "
                                   "dentro de la validez (su compuerta ya se activó)")
                elif tipo == "ABRE":
                    self.registrar(f"Compuerta {partes[1]} abierta")
                elif tipo == "CIERRA":
                    self.registrar(f"Compuerta {partes[1]} en reposo")
                elif tipo == "OK" and partes[1:2] == ["R"]:
                    self.pendientes = 0
                elif tipo == "OK" and partes[1:2] == ["C"] and len(partes) >= 8:
                    self.registrar(f"ESP32 guardó compuerta {partes[2]}: {partes[3]}°→{partes[4]}°, retardo cámara "
                                   f"{partes[5]} ms, retardo sensor {partes[6]} ms, abierta {partes[7]} ms")
                elif tipo == "IR":
                    self.registrar(f"Estado: IR {partes[1]}, inductivo {partes[2]}, cap. plástico {partes[3]}, cap. papel {partes[4]}")
                elif tipo == "PENDIENTES":
                    self.pendientes = int(partes[1])
                elif tipo == "ERROR":
                    self.registrar(f"ESP32: error {','.join(partes[1:])}")
            except (IndexError, ValueError):
                self.registrar(f"ESP32: {mensaje}")
        self.actualizar_estado_esp32()

    def cargar_modelo(self, ruta):
        self.var_estado.set(f"Cargando modelo {Path(ruta).name}...")

        def tarea():
            try:
                from ultralytics import YOLO
                modelo = YOLO(str(ruta))
                modelo.predict(np.zeros((480, 640, 3), np.uint8), imgsz=IMGSZ, verbose=False)
            except Exception as e:
                self.error_modelo = f"No se pudo cargar el modelo: {e}"
                return
            with self.candado:
                self.modelo = modelo
                self.ruta_modelo = Path(ruta)
                self.nombres_modelo = {i: material_canonico(n) for i, n in modelo.names.items()}
                self.resultado = None
                self.modelo_nuevo = True
                self.error_modelo = None

        threading.Thread(target=tarea, daemon=True).start()

    def elegir_modelo(self):
        ruta = filedialog.askopenfilename(title="Elegir modelo YOLO", initialdir=str(CARPETA),
                                          filetypes=[("Modelo YOLO", "*.pt"), ("Todos", "*.*")])
        if ruta:
            self.cargar_modelo(ruta)

    def cambiar_fuente(self, creador, descripcion):
        self.desconectar_fuente()
        self.var_estado.set(f"Conectando a {descripcion}...")
        self.lienzo.itemconfigure(self.item_mensaje, text=f"Conectando a {descripcion}...")

        def tarea():
            error = ""
            try:
                fuente = creador()
                abierta = fuente.isOpened()
            except Exception as e:
                fuente, abierta, error = None, False, str(e)
            if not abierta:
                if fuente:
                    fuente.release()
                self.tareas_ui.put(lambda: self.fallo_conexion(descripcion, error))
                return
            with self.candado:
                self.generacion += 1
                self.fuente = fuente
                self.descripcion_fuente = descripcion
                self.frame = None
                self.resultado = None
                self.congelado = None
            self.clasificador.reiniciar()

        threading.Thread(target=tarea, daemon=True).start()

    def fallo_conexion(self, descripcion, error):
        self.var_estado.set(f"No se pudo abrir {descripcion}")
        self.lienzo.itemconfigure(self.item_mensaje, text=f"No se pudo abrir {descripcion}")
        detalle = f"\n\n{error}" if error else ""
        messagebox.showerror("Cámara",
                             f"No se pudo abrir {descripcion}.{detalle}\n\n"
                             "Cámara USB: prueba otro número (0, 1, 2).\n"
                             "ESP32-CAM: revisa la IP y cierra el stream en el navegador.")

    def conectar_fuente(self):
        valor = self.var_fuente.get().strip()
        if not valor:
            return
        if valor.isdigit():
            self.cambiar_fuente(lambda: CamaraUSB(int(valor)), f"cámara USB {valor}")
        else:
            self.cambiar_fuente(lambda: StreamESP32(valor), url_stream(valor))

    def abrir_imagen(self):
        ruta = filedialog.askopenfilename(title="Abrir imagen",
                                          filetypes=[("Imágenes", "*.jpg *.jpeg *.png *.bmp *.webp"), ("Todos", "*.*")])
        if ruta:
            self.cambiar_fuente(lambda: ImagenFija(ruta), Path(ruta).name)

    def abrir_video(self):
        ruta = filedialog.askopenfilename(title="Abrir video",
                                          filetypes=[("Videos", "*.mp4 *.avi *.mov *.mkv"), ("Todos", "*.*")])
        if ruta:
            self.cambiar_fuente(lambda: VideoArchivo(ruta), Path(ruta).name)

    def desconectar_fuente(self):
        with self.candado:
            fuente = self.fuente
            self.fuente = None
            self.generacion += 1
            self.frame = None
            self.resultado = None
            self.congelado = None
            self.descripcion_fuente = "Sin fuente"
        if fuente:
            threading.Thread(target=fuente.release, daemon=True).start()
        self.lienzo.itemconfigure(self.item_imagen, image="")
        self.lienzo.itemconfigure(self.item_mensaje, text="Conecta una cámara o abre una imagen")

    def bucle_captura(self):
        contador, inicio = 0, time.time()
        while self.activo:
            with self.candado:
                fuente, generacion = self.fuente, self.generacion
            if fuente is None:
                time.sleep(0.05)
                continue
            try:
                ok, frame = fuente.read()
            except Exception:
                ok, frame = False, None
            if not ok or frame is None:
                continue
            with self.candado:
                if generacion != self.generacion:
                    continue
                self.frame = frame
                self.frame_id += 1
            contador += 1
            transcurrido = time.time() - inicio
            if transcurrido >= 1:
                self.fps_fuente = contador / transcurrido
                contador, inicio = 0, time.time()

    def bucle_inferencia(self):
        ultima_clave = None
        while self.activo:
            with self.candado:
                frame, frame_id, modelo, generacion = self.frame, self.frame_id, self.modelo, self.generacion
            clave = (generacion, frame_id, self.conf, id(modelo))
            if frame is None or modelo is None or self.pausado or clave == ultima_clave:
                time.sleep(0.01)
                continue
            inicio = time.time()
            try:
                resultado = modelo.predict(frame, imgsz=IMGSZ, conf=self.conf, iou=IOU, verbose=False)[0]
                detecciones = extraer_detecciones(resultado, modelo.names)
            except Exception as e:
                self.error_modelo = f"Error en la detección: {e}"
                time.sleep(0.5)
                continue
            duracion = time.time() - inicio
            with self.candado:
                if generacion == self.generacion and modelo is self.modelo:
                    self.resultado = (frame, detecciones)
            self.ms_modelo = duracion * 1000
            instantaneo = 1 / max(duracion, 1e-6)
            self.fps_modelo = 0.8 * self.fps_modelo + 0.2 * instantaneo if self.fps_modelo else instantaneo
            ultima_clave = clave

    def dibujar(self, frame, detecciones):
        imagen = frame.copy()
        indices = {clase: i for i, clase in self.nombres_modelo.items()}
        if self.var_mascaras.get():
            capa = imagen.copy()
            for d in detecciones:
                if d["poligono"] is not None:
                    r, g, b = color_clase(d["clase"], indices.get(d["clase"], 0))
                    cv2.fillPoly(capa, [d["poligono"]], (b, g, r))
            imagen = cv2.addWeighted(capa, OPACIDAD, imagen, 1 - OPACIDAD, 0)
        grosor = max(2, round(max(imagen.shape[:2]) / 500))
        escala_texto = max(0.5, max(imagen.shape[:2]) / 1400)
        for d in detecciones:
            r, g, b = color_clase(d["clase"], indices.get(d["clase"], 0))
            color = (b, g, r)
            x1, y1, x2, y2 = d["caja"]
            if d["poligono"] is not None and self.var_mascaras.get():
                cv2.polylines(imagen, [d["poligono"]], True, color, grosor)
            if self.var_cajas.get() or d["poligono"] is None:
                cv2.rectangle(imagen, (x1, y1), (x2, y2), color, grosor)
            if self.var_etiquetas.get():
                texto = f"{NOMBRES_IMAGEN.get(d['clase'], d['clase'])} {d['confianza']:.0%}"
                (tw, th), base = cv2.getTextSize(texto, cv2.FONT_HERSHEY_SIMPLEX, escala_texto, 2)
                ty = max(y1, th + base + 4)
                cv2.rectangle(imagen, (x1, ty - th - base - 4), (x1 + tw + 8, ty), color, -1)
                cv2.putText(imagen, texto, (x1 + 4, ty - base - 2), cv2.FONT_HERSHEY_SIMPLEX,
                            escala_texto, (255, 255, 255), 2, cv2.LINE_AA)
        return imagen

    def mostrar(self, imagen):
        ancho_l = max(self.lienzo.winfo_width(), 1)
        alto_l = max(self.lienzo.winfo_height(), 1)
        alto, ancho = imagen.shape[:2]
        escala = min(ancho_l / ancho, alto_l / alto)
        nuevo = (max(int(ancho * escala), 1), max(int(alto * escala), 1))
        interpolacion = cv2.INTER_AREA if escala < 1 else cv2.INTER_LINEAR
        vista = cv2.cvtColor(cv2.resize(imagen, nuevo, interpolation=interpolacion), cv2.COLOR_BGR2RGB)
        self.imagen_tk = ImageTk.PhotoImage(Image.fromarray(vista))
        self.lienzo.coords(self.item_imagen, (ancho_l - nuevo[0]) // 2, (alto_l - nuevo[1]) // 2)
        self.lienzo.itemconfigure(self.item_imagen, image=self.imagen_tk)
        self.lienzo.itemconfigure(self.item_mensaje, text="")

    def refrescar(self):
        if not self.activo:
            return
        while not self.tareas_ui.empty():
            self.tareas_ui.get_nowait()()
        if self.modelo_nuevo:
            self.modelo_nuevo = False
            self.reconstruir_clases()
            self.etiqueta_modelo.configure(text=f"Modelo: {self.ruta_modelo.name}")
            sin_compuerta = [c for c in self.nombres_modelo.values() if self.compuerta_de(c) is None]
            if sin_compuerta:
                self.registrar("Sin compuerta: " + ", ".join(nombre_clase(c) for c in sin_compuerta) + ". Revisa Compuertas…")

        self.procesar_mensajes_esp32()

        with self.candado:
            crudo = self.frame
            resultado = self.resultado
            modelo = self.modelo
        if self.pausado and self.congelado is not None:
            frame, detecciones = self.congelado
        elif modelo is not None and resultado is not None:
            frame, detecciones = resultado
        else:
            frame, detecciones = crudo, []

        self.lienzo.coords(self.item_mensaje, self.lienzo.winfo_width() // 2, self.lienzo.winfo_height() // 2)
        if frame is not None:
            self.visibles = [d for d in detecciones if self.filtros.get(d["clase"]) is None or self.filtros[d["clase"]].get()]
            self.ultimo_dibujo = self.dibujar(frame, self.visibles)
            self.mostrar(self.ultimo_dibujo)
        else:
            self.visibles = []

        ahora = time.time()
        if resultado is not None and resultado is not self.resultado_procesado and not self.pausado:
            self.resultado_procesado = resultado
            if self.var_auto.get() and self.esp32.conectado:
                clase = self.clasificador.procesar(self.visibles, ahora)
                if clase is not None:
                    self.enviar_objeto(clase, self.clasificador.ultima_confianza)
                self.enviar_estado_vision(ahora)

        if ahora - self.ultima_actualizacion > 0.2:
            self.ultima_actualizacion = ahora
            self.actualizar_panel(frame)
        self.raiz.after(30, self.refrescar)

    def actualizar_panel(self, frame):
        vista = {}
        for d in self.visibles:
            vista[d["clase"]] = vista.get(d["clase"], 0) + 1
        for clase, etiquetas in self.filas_clase.items():
            etiquetas["vista"].configure(text=str(vista.get(clase, 0)))
            etiquetas["camara"].configure(text=str(self.por_camara.get(clase, 0)))
            etiquetas["sensores"].configure(text=str(self.por_sensores.get(clase, 0)))
        self.var_total.set(str(len(self.visibles)))
        self.var_no_identificados.set(f"No identificados: {self.no_identificados}")

        if self.var_auto.get():
            self.var_estado_envio.set(self.clasificador.estado(time.time()))

        if not self.error_modelo:
            partes = [self.descripcion_fuente]
            if frame is not None:
                partes.append(f"{frame.shape[1]}x{frame.shape[0]}")
            if self.fuente is not None and not isinstance(self.fuente, ImagenFija):
                partes.append(f"Video {self.fps_fuente:.0f} fps")
            if self.modelo is not None:
                partes.append(f"Modelo {self.ms_modelo:.0f} ms ({self.fps_modelo:.0f} fps)")
            elif self.ruta_modelo is None:
                partes.append("Cargando modelo...")
            partes.append(f"Confianza {self.conf:.2f}")
            if self.pausado:
                partes.append("PAUSADO")
            self.var_estado.set("   |   ".join(partes))
        else:
            self.var_estado.set(self.error_modelo)

    def alternar_pausa(self):
        self.pausado = not self.pausado
        if self.pausado:
            with self.candado:
                origen = self.resultado if self.modelo is not None and self.resultado else (self.frame, [])
            self.congelado = origen if origen[0] is not None else None
            self.boton_pausa.configure(text="Reanudar")
        else:
            self.congelado = None
            self.boton_pausa.configure(text="Pausar")

    def guardar_captura(self):
        if self.ultimo_dibujo is None:
            return
        CARPETA_CAPTURAS.mkdir(exist_ok=True)
        ruta = CARPETA_CAPTURAS / f"materiales_{datetime.now():%Y%m%d_%H%M%S}.png"
        guardar_imagen(ruta, self.ultimo_dibujo)
        self.registrar(f"Captura guardada: {ruta.name}")

    def cerrar(self):
        self.monitor.close()
        self.activo = False
        self.guardar_config()
        if self.esp32.conectado:
            self.esp32.enviar("E,VACIO")
        self.esp32.desconectar()
        with self.candado:
            fuente = self.fuente
            self.fuente = None
        if fuente:
            fuente.release()
        self.raiz.destroy()


def reservar_instancia():
    candado = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        candado.bind(("127.0.0.1", PUERTO_INSTANCIA_UNICA))
        candado.listen(1)
    except OSError:
        candado.close()
        return None
    return candado


if __name__ == "__main__":
    instancia = reservar_instancia()
    if instancia is None:
        aviso = tk.Tk()
        aviso.withdraw()
        messagebox.showwarning("Detección de materiales",
                               "La interfaz ya está abierta en otra ventana.\n\n"
                               "Solo puede haber una abierta, porque la ESP32-CAM y el ESP32 aceptan "
                               "una sola conexión. Ciérrala antes de abrir otra.")
        aviso.destroy()
        raise SystemExit(1)
    raiz = tk.Tk()
    Aplicacion(raiz)
    raiz.mainloop()
    instancia.close()
