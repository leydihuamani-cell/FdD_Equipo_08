#include <WiFi.h>
#include <Wire.h>

const char *WIFI_SSID = "TU_WIFI_ACTUAL";
const char *WIFI_CLAVE = "TU_CONTRASENA_ACTUAL";

const uint16_t PUERTO_TCP = 3333;

const uint8_t LCD_DIRECCION = 0x27;
const uint8_t LCD_COLUMNAS = 16;
const uint8_t LCD_FILAS = 2;
const uint8_t PIN_SDA = 21;
const uint8_t PIN_SCL = 22;

const uint8_t NUM_COMPUERTAS = 3;
const uint8_t PIN_SERVO[NUM_COMPUERTAS] = {25, 26, 27};
const uint16_t SERVO_MIN_US = 500;
const uint16_t SERVO_MAX_US = 2500;

const uint8_t PIN_IR_CAMARA = 32;
const uint8_t PIN_INDUCTIVO = 33;
const uint8_t PIN_CAPACITIVO_PLASTICO = 14;
const uint8_t PIN_CAPACITIVO_PAPEL = 13;
const bool IR_ACTIVO_EN_BAJO = true;
const bool INDUCTIVO_ACTIVO_EN_BAJO = false;
const bool CAPACITIVOS_ACTIVO_EN_BAJO = true;
const unsigned long ANTIRREBOTE_MS = 30;

const uint8_t METAL = 0;
const uint8_t PAPEL = 1;
const uint8_t PLASTICO = 2;
const uint8_t NINGUNO = 255;
const char CODIGOS[3] = {'M', 'P', 'L'};
const char *NOMBRES[3] = {"METAL", "PAPEL", "PLASTICO"};

struct Compuerta {
  uint8_t material;
  uint8_t reposo;
  uint8_t activo;
  unsigned long retardoCamara;
  unsigned long retardoSensor;
  unsigned long abierta;
  bool programada;
  bool estaAbierta;
  unsigned long tAbrir;
  unsigned long tCerrar;
};

struct ResultadoCamara {
  uint8_t material;
  uint8_t confianza;
  unsigned long instante;
};

Compuerta compuertas[NUM_COMPUERTAS] = {
  {METAL, 90, 30, 2000, 800, 1200, false, false, 0, 0},
  {PAPEL, 90, 30, 2500, 1300, 1200, false, false, 0, 0},
  {PLASTICO, 90, 30, 3000, 1800, 1200, false, false, 0, 0},
};

const uint8_t MAX_PENDIENTES = 8;
ResultadoCamara pendientes[MAX_PENDIENTES];
uint8_t inicioPendientes = 0;
uint8_t largoPendientes = 0;

unsigned long validezCamaraMs = 15000;
unsigned long esperaSensoresMs = 3000;
unsigned long confirmacionMs = 150;

bool irLectura = false;
bool irEstable = false;
unsigned long irCambio = 0;

struct EnTransito {
  bool necesitaSensores;
  unsigned long instanteIr;
};

const uint8_t MAX_TRANSITO = 8;
EnTransito transito[MAX_TRANSITO];
uint8_t inicioTransito = 0;
uint8_t largoTransito = 0;

bool algunSensorLectura = false;
bool algunSensorEstable = false;
unsigned long algunSensorCambio = 0;

bool evaluando = false;
unsigned long finEvaluacion = 0;
unsigned long inicioEvaluacionUs = 0;
unsigned long inicioEvaluacionMs = 0;
bool vioInductivo = false;
unsigned long marcaPlastico = 0;
unsigned long marcaPapel = 0;

unsigned long contador[4] = {0, 0, 0, 0};

WiFiServer servidor(PUERTO_TCP);
WiFiClient cliente;
char bufferSerial[64];
uint8_t largoSerial = 0;
char bufferRed[64];
uint8_t largoRed = 0;
unsigned long ultimoIntentoWifi = 0;
bool wifiAnunciado = false;

bool lcdPresente = false;
char lcdCache[4][21];
const uint8_t LCD_RS = 0x01;
const uint8_t LCD_EN = 0x04;
const uint8_t LCD_LUZ = 0x08;

void decir(const String &texto) {
  Serial.println(texto);
  if (cliente && cliente.connected()) cliente.println(texto);
}

void lcdExpansor(uint8_t dato) {
  Wire.beginTransmission(LCD_DIRECCION);
  Wire.write(dato | LCD_LUZ);
  Wire.endTransmission();
}

void lcdNibble(uint8_t nibble, uint8_t modo) {
  uint8_t dato = (nibble & 0xF0) | modo;
  lcdExpansor(dato);
  lcdExpansor(dato | LCD_EN);
  delayMicroseconds(1);
  lcdExpansor(dato & ~LCD_EN);
  delayMicroseconds(50);
}

void lcdByte(uint8_t valor, uint8_t modo) {
  lcdNibble(valor & 0xF0, modo);
  lcdNibble((valor << 4) & 0xF0, modo);
}

void lcdComando(uint8_t comando) {
  lcdByte(comando, 0);
  if (comando <= 0x03) delay(2);
}

void lcdIniciar() {
  Wire.begin(PIN_SDA, PIN_SCL);
  Wire.beginTransmission(LCD_DIRECCION);
  lcdPresente = Wire.endTransmission() == 0;
  if (!lcdPresente) return;
  delay(50);
  lcdExpansor(0);
  delay(100);
  lcdNibble(0x30, 0);
  delayMicroseconds(4500);
  lcdNibble(0x30, 0);
  delayMicroseconds(4500);
  lcdNibble(0x30, 0);
  delayMicroseconds(150);
  lcdNibble(0x20, 0);
  lcdComando(0x28);
  lcdComando(0x0C);
  lcdComando(0x01);
  delay(2);
  lcdComando(0x06);
  memset(lcdCache, 0, sizeof(lcdCache));
}

void lcdLinea(uint8_t fila, const String &texto) {
  if (!lcdPresente || fila >= LCD_FILAS) return;
  char linea[21];
  uint8_t i = 0;
  for (; i < LCD_COLUMNAS && i < texto.length(); i++) linea[i] = texto[i];
  for (; i < LCD_COLUMNAS; i++) linea[i] = ' ';
  linea[LCD_COLUMNAS] = '\0';
  if (strcmp(linea, lcdCache[fila]) == 0) return;
  strcpy(lcdCache[fila], linea);
  static const uint8_t base[4] = {0x00, 0x40, 0x14, 0x54};
  lcdComando(0x80 | base[fila]);
  for (uint8_t c = 0; c < LCD_COLUMNAS; c++) lcdByte(linea[c], LCD_RS);
}

void pantallaEstado(const String &texto) {
  lcdLinea(0, texto);
}

void pantallaResultado(const String &texto) {
  lcdLinea(1, texto);
}

void pantallaExtra() {
  if (LCD_FILAS < 4) return;
  lcdLinea(2, "M" + String(contador[METAL]) + " P" + String(contador[PAPEL]) + " L" + String(contador[PLASTICO]) + " ?" + String(contador[3]));
  lcdLinea(3, WiFi.status() == WL_CONNECTED ? WiFi.localIP().toString() : String("Sin WiFi"));
}

void servoAngulo(uint8_t i, uint8_t angulo) {
  angulo = constrain(angulo, 0, 180);
  uint32_t pulso = SERVO_MIN_US + (uint32_t)(SERVO_MAX_US - SERVO_MIN_US) * angulo / 180;
  ledcWrite(PIN_SERVO[i], pulso * 16384UL / 20000UL);
}

void programarCompuerta(uint8_t i, unsigned long desde, unsigned long retardo) {
  Compuerta &c = compuertas[i];
  unsigned long abrir = desde + retardo;
  unsigned long cerrar = abrir + c.abierta;
  if (c.programada || c.estaAbierta) {
    if ((long)(cerrar - c.tCerrar) > 0) c.tCerrar = cerrar;
    if (!c.estaAbierta && (long)(abrir - c.tAbrir) < 0) c.tAbrir = abrir;
  } else {
    c.tAbrir = abrir;
    c.tCerrar = cerrar;
  }
  c.programada = true;
}

void actualizarCompuertas() {
  unsigned long ahora = millis();
  for (uint8_t i = 0; i < NUM_COMPUERTAS; i++) {
    Compuerta &c = compuertas[i];
    if (!c.programada) continue;
    if (!c.estaAbierta && (long)(ahora - c.tAbrir) >= 0) {
      servoAngulo(i, c.activo);
      c.estaAbierta = true;
      decir("ABRE," + String(i + 1));
    }
    if (c.estaAbierta && (long)(ahora - c.tCerrar) >= 0) {
      servoAngulo(i, c.reposo);
      c.estaAbierta = false;
      c.programada = false;
      decir("CIERRA," + String(i + 1));
    }
  }
}

int compuertaDe(uint8_t material) {
  for (uint8_t i = 0; i < NUM_COMPUERTAS; i++) {
    if (compuertas[i].material == material) return i;
  }
  return -1;
}

uint8_t materialDeCodigo(char codigo) {
  for (uint8_t i = 0; i < 3; i++) {
    if (CODIGOS[i] == codigo) return i;
  }
  return NINGUNO;
}

void descartarVencidos() {
  unsigned long ahora = millis();
  while (largoPendientes > 0) {
    ResultadoCamara &r = pendientes[inicioPendientes];
    if (ahora - r.instante <= validezCamaraMs) break;
    decir(String("DESCARTA,") + CODIGOS[r.material]);
    inicioPendientes = (inicioPendientes + 1) % MAX_PENDIENTES;
    largoPendientes--;
  }
}

void decidir(uint8_t material, const char *origen, unsigned long desde) {
  int compuerta = material == NINGUNO ? -1 : compuertaDe(material);
  contador[material == NINGUNO ? 3 : material]++;
  if (compuerta >= 0) {
    Compuerta &c = compuertas[compuerta];
    bool porCamara = strcmp(origen, "CAMARA") == 0;
    programarCompuerta(compuerta, desde, porCamara ? c.retardoCamara : c.retardoSensor);
  }
  String codigo = material == NINGUNO ? String("X") : String(CODIGOS[material]);
  decir(String("PASO,") + origen + "," + codigo + "," + String(compuerta + 1));
  if (material == NINGUNO) {
    pantallaResultado("NO IDENTIFICADO");
  } else {
    String texto = String(NOMBRES[material]) + (strcmp(origen, "CAMARA") == 0 ? "-camara" : "-sensor");
    pantallaResultado(texto);
  }
  pantallaEstado("Esperando objeto");
  pantallaExtra();
}

bool activoEnBajo(uint8_t pin) {
  return pin == PIN_INDUCTIVO ? INDUCTIVO_ACTIVO_EN_BAJO : CAPACITIVOS_ACTIVO_EN_BAJO;
}

bool leerSensor(uint8_t pin) {
  bool alto = digitalRead(pin) == HIGH;
  return activoEnBajo(pin) ? !alto : alto;
}

void configurarEntradaSensor(uint8_t pin) {
  pinMode(pin, activoEnBajo(pin) ? INPUT_PULLUP : INPUT_PULLDOWN);
}

bool hayQuienEspereSensores() {
  for (uint8_t i = 0; i < largoTransito; i++) {
    if (transito[(inicioTransito + i) % MAX_TRANSITO].necesitaSensores) return true;
  }
  return false;
}

void agregarTransito(bool necesitaSensores, unsigned long instanteIr) {
  if (largoTransito >= MAX_TRANSITO) {
    EnTransito viejo = transito[inicioTransito];
    inicioTransito = (inicioTransito + 1) % MAX_TRANSITO;
    largoTransito--;
    if (viejo.necesitaSensores) {
      decir("SENSORES,0,0,0,-,0,0");
      decidir(NINGUNO, "NINGUNO", viejo.instanteIr);
    }
  }
  transito[(inicioTransito + largoTransito) % MAX_TRANSITO] = {necesitaSensores, instanteIr};
  largoTransito++;
}

EnTransito sacarTransito() {
  EnTransito t = transito[inicioTransito];
  inicioTransito = (inicioTransito + 1) % MAX_TRANSITO;
  largoTransito--;
  return t;
}

void muestrearSensores() {
  unsigned long marca = micros() - inicioEvaluacionUs + 1;
  vioInductivo |= leerSensor(PIN_INDUCTIVO);
  if (marcaPlastico == 0 && leerSensor(PIN_CAPACITIVO_PLASTICO)) marcaPlastico = marca;
  if (marcaPapel == 0 && leerSensor(PIN_CAPACITIVO_PAPEL)) marcaPapel = marca;
}

void iniciarEvaluacion() {
  evaluando = true;
  finEvaluacion = millis() + confirmacionMs;
  inicioEvaluacionUs = micros();
  inicioEvaluacionMs = millis();
  vioInductivo = false;
  marcaPlastico = 0;
  marcaPapel = 0;
  muestrearSensores();
}

void terminarEvaluacion() {
  evaluando = false;
  if (largoTransito == 0) return;
  EnTransito objeto = sacarTransito();
  if (!objeto.necesitaSensores) {
    decir("SENSOR_IGNORADO");
    return;
  }
  char primero = '-';
  if (marcaPlastico && marcaPapel) {
    if (marcaPlastico < marcaPapel) primero = 'L';
    else if (marcaPapel < marcaPlastico) primero = 'P';
    else primero = '=';
  } else if (marcaPlastico) {
    primero = 'L';
  } else if (marcaPapel) {
    primero = 'P';
  }
  decir("SENSORES," + String(vioInductivo) + "," + String(marcaPlastico != 0) + "," + String(marcaPapel != 0) + "," +
        String(primero) + "," + String(marcaPlastico ? (marcaPlastico - 1) / 1000 : 0) + "," +
        String(marcaPapel ? (marcaPapel - 1) / 1000 : 0));
  uint8_t material = NINGUNO;
  if (vioInductivo) material = METAL;
  else if (primero == 'L') material = PLASTICO;
  else if (primero == 'P') material = PAPEL;
  decidir(material, material == NINGUNO ? "NINGUNO" : "SENSORES", inicioEvaluacionMs);
}

void descartarTransitoVencido() {
  unsigned long ahora = millis();
  while (!evaluando && largoTransito > 0) {
    EnTransito &primero = transito[inicioTransito];
    if (ahora - primero.instanteIr < esperaSensoresMs) break;
    EnTransito objeto = sacarTransito();
    if (objeto.necesitaSensores) {
      decir("SENSORES,0,0,0,-,0,0");
      decidir(NINGUNO, "NINGUNO", objeto.instanteIr);
    }
  }
}

void objetoPasaCamara() {
  unsigned long instanteIr = millis();
  descartarVencidos();
  if (largoPendientes > 0) {
    ResultadoCamara r = pendientes[inicioPendientes];
    inicioPendientes = (inicioPendientes + 1) % MAX_PENDIENTES;
    largoPendientes--;
    agregarTransito(false, instanteIr);
    decir(String("IR_CAMARA,") + CODIGOS[r.material] + "," + String(largoPendientes));
    return;
  }
  agregarTransito(true, instanteIr);
  decir("ESPERA_SENSORES");
  pantallaEstado("Esperando sensor");
}

void revisarSensores() {
  unsigned long ahora = millis();
  bool alto = digitalRead(PIN_IR_CAMARA) == HIGH;
  bool lectura = IR_ACTIVO_EN_BAJO ? !alto : alto;
  if (lectura != irLectura) {
    irLectura = lectura;
    irCambio = ahora;
  }
  if (lectura != irEstable && ahora - irCambio >= ANTIRREBOTE_MS) {
    irEstable = lectura;
    if (lectura) objetoPasaCamara();
  }

  bool alguno = leerSensor(PIN_INDUCTIVO) || leerSensor(PIN_CAPACITIVO_PLASTICO) || leerSensor(PIN_CAPACITIVO_PAPEL);
  if (alguno != algunSensorLectura) {
    algunSensorLectura = alguno;
    algunSensorCambio = ahora;
  }
  if (alguno != algunSensorEstable && ahora - algunSensorCambio >= ANTIRREBOTE_MS) {
    algunSensorEstable = alguno;
    if (alguno && !evaluando && largoTransito > 0) iniciarEvaluacion();
  }

  if (evaluando) {
    muestrearSensores();
    if ((long)(ahora - finEvaluacion) >= 0) terminarEvaluacion();
  }
  descartarTransitoVencido();
}

long campo(char *&cursor) {
  char *coma = strchr(cursor, ',');
  if (coma) *coma = '\0';
  long valor = atol(cursor);
  cursor = coma ? coma + 1 : cursor + strlen(cursor);
  return valor;
}

char campoLetra(char *&cursor) {
  char letra = cursor[0];
  char *coma = strchr(cursor, ',');
  cursor = coma ? coma + 1 : cursor + strlen(cursor);
  return letra;
}

void enviarEstado() {
  decir("IR," + String(irEstable) + "," + String(leerSensor(PIN_INDUCTIVO)) + "," +
        String(leerSensor(PIN_CAPACITIVO_PLASTICO)) + "," + String(leerSensor(PIN_CAPACITIVO_PAPEL)));
  decir("PENDIENTES," + String(largoPendientes));
}

void procesarComando(char *linea) {
  char tipo = linea[0];
  char *cursor = linea[1] == ',' ? linea + 2 : linea + 1;

  if (tipo == 'E') {
    if (strncmp(cursor, "ANALIZANDO", 10) == 0) pantallaEstado("Analizando...");
    else if (largoPendientes == 0 && !hayQuienEspereSensores()) pantallaEstado("Esperando objeto");
  } else if (tipo == 'O') {
    uint8_t material = materialDeCodigo(campoLetra(cursor));
    long confianza = campo(cursor);
    if (material == NINGUNO) {
      decir("ERROR,material");
      return;
    }
    descartarVencidos();
    if (largoPendientes >= MAX_PENDIENTES) {
      inicioPendientes = (inicioPendientes + 1) % MAX_PENDIENTES;
      largoPendientes--;
    }
    uint8_t pos = (inicioPendientes + largoPendientes) % MAX_PENDIENTES;
    pendientes[pos] = {material, (uint8_t)constrain(confianza, 0, 100), millis()};
    largoPendientes++;
    decir(String("CAMARA,") + CODIGOS[material] + "," + String(confianza) + "," + String(largoPendientes));
    decidir(material, "CAMARA", millis());
    pantallaEstado("Cam " + String(NOMBRES[material]) + " " + String(confianza) + "%");
  } else if (tipo == 'C') {
    long numero = campo(cursor);
    if (numero < 1 || numero > NUM_COMPUERTAS) {
      decir("ERROR,compuerta");
      return;
    }
    Compuerta &c = compuertas[numero - 1];
    uint8_t material = materialDeCodigo(campoLetra(cursor));
    if (material != NINGUNO) c.material = material;
    long reposo = campo(cursor);
    long activo = campo(cursor);
    long retardoCamara = campo(cursor);
    long retardoSensor = campo(cursor);
    long abierta = campo(cursor);
    c.reposo = constrain(reposo, 0, 180);
    c.activo = constrain(activo, 0, 180);
    c.retardoCamara = constrain(retardoCamara, 0, 60000);
    c.retardoSensor = constrain(retardoSensor, 0, 60000);
    c.abierta = constrain(abierta, 0, 30000);
    if (!c.estaAbierta) servoAngulo(numero - 1, c.reposo);
    decir("OK,C," + String(numero) + "," + String(c.reposo) + "," + String(c.activo) + "," +
          String(c.retardoCamara) + "," + String(c.retardoSensor) + "," + String(c.abierta));
  } else if (tipo == 'P') {
    long validez = campo(cursor);
    long espera = campo(cursor);
    long confirmacion = campo(cursor);
    validezCamaraMs = constrain(validez, 100, 60000);
    esperaSensoresMs = constrain(espera, 100, 60000);
    confirmacionMs = constrain(confirmacion, 0, 2000);
    decir("OK,P," + String(validezCamaraMs) + "," + String(esperaSensoresMs) + "," + String(confirmacionMs));
  } else if (tipo == 'T') {
    long numero = campo(cursor);
    if (numero < 1 || numero > NUM_COMPUERTAS) {
      decir("ERROR,compuerta");
      return;
    }
    Compuerta &c = compuertas[numero - 1];
    c.tAbrir = millis();
    c.tCerrar = c.tAbrir + c.abierta;
    c.programada = true;
    decir("OK,T," + String(numero));
  } else if (tipo == 'I') {
    objetoPasaCamara();
  } else if (tipo == 'R') {
    largoPendientes = 0;
    inicioPendientes = 0;
    largoTransito = 0;
    inicioTransito = 0;
    evaluando = false;
    for (uint8_t i = 0; i < NUM_COMPUERTAS; i++) {
      compuertas[i].programada = false;
      compuertas[i].estaAbierta = false;
      servoAngulo(i, compuertas[i].reposo);
    }
    pantallaEstado("Esperando objeto");
    pantallaResultado("");
    decir("OK,R");
  } else if (tipo == 'S') {
    enviarEstado();
  } else {
    decir("ERROR,comando");
  }
}

void acumular(char c, char *buffer, uint8_t &largo) {
  if (c == '\r') return;
  if (c == '\n') {
    buffer[largo] = '\0';
    if (largo > 0) procesarComando(buffer);
    largo = 0;
  } else if (largo < 63) {
    buffer[largo++] = c;
  }
}

void atenderRed() {
  if (WiFi.status() != WL_CONNECTED) {
    wifiAnunciado = false;
    if (millis() - ultimoIntentoWifi > 10000) {
      ultimoIntentoWifi = millis();
      WiFi.disconnect();
      WiFi.begin(WIFI_SSID, WIFI_CLAVE);
    }
    return;
  }
  if (!wifiAnunciado) {
    wifiAnunciado = true;
    Serial.println("WIFI," + WiFi.localIP().toString());
    pantallaResultado(WiFi.localIP().toString());
    pantallaExtra();
  }
  if (servidor.hasClient()) {
    if (cliente) cliente.stop();
    cliente = servidor.accept();
    cliente.setNoDelay(true);
    largoRed = 0;
    decir("LISTO," + WiFi.localIP().toString());
  }
  while (cliente && cliente.available()) acumular(cliente.read(), bufferRed, largoRed);
}

void setup() {
  Serial.begin(115200);
  pinMode(PIN_IR_CAMARA, IR_ACTIVO_EN_BAJO ? INPUT_PULLUP : INPUT_PULLDOWN);
  configurarEntradaSensor(PIN_INDUCTIVO);
  configurarEntradaSensor(PIN_CAPACITIVO_PLASTICO);
  configurarEntradaSensor(PIN_CAPACITIVO_PAPEL);
  bool alto = digitalRead(PIN_IR_CAMARA) == HIGH;
  irLectura = IR_ACTIVO_EN_BAJO ? !alto : alto;
  irEstable = irLectura;

  for (uint8_t i = 0; i < NUM_COMPUERTAS; i++) {
    ledcAttach(PIN_SERVO[i], 50, 14);
    servoAngulo(i, compuertas[i].reposo);
  }

  lcdIniciar();
  pantallaEstado("Clasificador");
  pantallaResultado("Conectando WiFi");
  if (!lcdPresente) Serial.println("ERROR,lcd_no_encontrada");

  WiFi.mode(WIFI_STA);
  WiFi.setSleep(false);
  WiFi.begin(WIFI_SSID, WIFI_CLAVE);
  unsigned long inicio = millis();
  while (WiFi.status() != WL_CONNECTED && millis() - inicio < 15000) delay(250);
  ultimoIntentoWifi = millis();
  servidor.begin();
  servidor.setNoDelay(true);

  pantallaEstado("Esperando objeto");
  if (WiFi.status() != WL_CONNECTED) pantallaResultado("Sin WiFi");
  Serial.println("LISTO");
}

void loop() {
  while (Serial.available()) acumular(Serial.read(), bufferSerial, largoSerial);
  atenderRed();
  revisarSensores();
  actualizarCompuertas();
}
