#include "esp_camera.h"
#include <WiFi.h>
#include "esp_http_server.h"

const char* ssid = "TU_WIFI_ACTUAL";
const char* password = "TU_CONTRASENA_ACTUAL";

#define PWDN_GPIO_NUM 32
#define RESET_GPIO_NUM -1
#define XCLK_GPIO_NUM 0
#define SIOD_GPIO_NUM 26
#define SIOC_GPIO_NUM 27
#define Y9_GPIO_NUM 35
#define Y8_GPIO_NUM 34
#define Y7_GPIO_NUM 39
#define Y6_GPIO_NUM 36
#define Y5_GPIO_NUM 21
#define Y4_GPIO_NUM 19
#define Y3_GPIO_NUM 18
#define Y2_GPIO_NUM 5
#define VSYNC_GPIO_NUM 25
#define HREF_GPIO_NUM 23
#define PCLK_GPIO_NUM 22
#define FLASH_GPIO_NUM 4

#define PART_BOUNDARY "123456789000000000000987654321"
static const char* TIPO_STREAM = "multipart/x-mixed-replace;boundary=" PART_BOUNDARY;
static const char* SEPARADOR = "\r\n--" PART_BOUNDARY "\r\n";
static const char* CABECERA_PARTE = "Content-Type: image/jpeg\r\nContent-Length: %u\r\n\r\n";

httpd_handle_t servidorWeb = NULL;
httpd_handle_t servidorStream = NULL;

esp_err_t manejarStream(httpd_req_t* req) {
  esp_err_t res = httpd_resp_set_type(req, TIPO_STREAM);
  if (res != ESP_OK) return res;
  httpd_resp_set_hdr(req, "Access-Control-Allow-Origin", "*");
  char cabecera[64];
  while (true) {
    camera_fb_t* fb = esp_camera_fb_get();
    if (!fb) {
      Serial.println("Error al capturar cuadro");
      res = ESP_FAIL;
      break;
    }
    size_t largo = snprintf(cabecera, sizeof(cabecera), CABECERA_PARTE, fb->len);
    res = httpd_resp_send_chunk(req, SEPARADOR, strlen(SEPARADOR));
    if (res == ESP_OK) res = httpd_resp_send_chunk(req, cabecera, largo);
    if (res == ESP_OK) res = httpd_resp_send_chunk(req, (const char*)fb->buf, fb->len);
    esp_camera_fb_return(fb);
    if (res != ESP_OK) break;
  }
  return res;
}

esp_err_t manejarFoto(httpd_req_t* req) {
  camera_fb_t* fb = esp_camera_fb_get();
  if (!fb) {
    httpd_resp_send_500(req);
    return ESP_FAIL;
  }
  httpd_resp_set_type(req, "image/jpeg");
  httpd_resp_set_hdr(req, "Content-Disposition", "inline; filename=foto.jpg");
  esp_err_t res = httpd_resp_send(req, (const char*)fb->buf, fb->len);
  esp_camera_fb_return(fb);
  return res;
}

esp_err_t manejarFlash(httpd_req_t* req) {
  char consulta[16] = {0};
  char valor[4] = {0};
  if (httpd_req_get_url_query_str(req, consulta, sizeof(consulta)) == ESP_OK &&
      httpd_query_key_value(consulta, "on", valor, sizeof(valor)) == ESP_OK) {
    digitalWrite(FLASH_GPIO_NUM, atoi(valor) ? HIGH : LOW);
  }
  httpd_resp_sendstr(req, "OK");
  return ESP_OK;
}

esp_err_t manejarInicio(httpd_req_t* req) {
  String ip = WiFi.localIP().toString();
  String html = "<html><head><meta name='viewport' content='width=device-width'></head>"
                "<body style='margin:0;background:#111;color:#eee;font-family:sans-serif;text-align:center'>"
                "<h3>ESP32-CAM</h3><img src='http://" + ip + ":81/stream' style='max-width:100%'>"
                "<p><a style='color:#6cf' href='/foto'>Foto</a> | "
                "<a style='color:#6cf' href='/flash?on=1'>Flash on</a> | "
                "<a style='color:#6cf' href='/flash?on=0'>Flash off</a></p></body></html>";
  httpd_resp_set_type(req, "text/html");
  return httpd_resp_send(req, html.c_str(), html.length());
}

void iniciarServidores() {
  httpd_config_t config = HTTPD_DEFAULT_CONFIG();
  config.server_port = 80;
  httpd_uri_t inicio = { "/", HTTP_GET, manejarInicio, NULL };
  httpd_uri_t foto = { "/foto", HTTP_GET, manejarFoto, NULL };
  httpd_uri_t flash = { "/flash", HTTP_GET, manejarFlash, NULL };
  if (httpd_start(&servidorWeb, &config) == ESP_OK) {
    httpd_register_uri_handler(servidorWeb, &inicio);
    httpd_register_uri_handler(servidorWeb, &foto);
    httpd_register_uri_handler(servidorWeb, &flash);
  }

  config.server_port = 81;
  config.ctrl_port += 1;
  httpd_uri_t stream = { "/stream", HTTP_GET, manejarStream, NULL };
  if (httpd_start(&servidorStream, &config) == ESP_OK) {
    httpd_register_uri_handler(servidorStream, &stream);
  }
}

bool iniciarCamara() {
  camera_config_t config;
  config.ledc_channel = LEDC_CHANNEL_0;
  config.ledc_timer = LEDC_TIMER_0;
  config.pin_d0 = Y2_GPIO_NUM;
  config.pin_d1 = Y3_GPIO_NUM;
  config.pin_d2 = Y4_GPIO_NUM;
  config.pin_d3 = Y5_GPIO_NUM;
  config.pin_d4 = Y6_GPIO_NUM;
  config.pin_d5 = Y7_GPIO_NUM;
  config.pin_d6 = Y8_GPIO_NUM;
  config.pin_d7 = Y9_GPIO_NUM;
  config.pin_xclk = XCLK_GPIO_NUM;
  config.pin_pclk = PCLK_GPIO_NUM;
  config.pin_vsync = VSYNC_GPIO_NUM;
  config.pin_href = HREF_GPIO_NUM;
  config.pin_sccb_sda = SIOD_GPIO_NUM;
  config.pin_sccb_scl = SIOC_GPIO_NUM;
  config.pin_pwdn = PWDN_GPIO_NUM;
  config.pin_reset = RESET_GPIO_NUM;
  config.xclk_freq_hz = 20000000;
  config.pixel_format = PIXFORMAT_JPEG;
  config.grab_mode = CAMERA_GRAB_LATEST;

  if (psramFound()) {
    config.frame_size = FRAMESIZE_VGA;
    config.jpeg_quality = 10;
    config.fb_count = 2;
    config.fb_location = CAMERA_FB_IN_PSRAM;
  } else {
    config.frame_size = FRAMESIZE_QVGA;
    config.jpeg_quality = 12;
    config.fb_count = 1;
    config.fb_location = CAMERA_FB_IN_DRAM;
  }

  if (esp_camera_init(&config) != ESP_OK) return false;

  sensor_t* s = esp_camera_sensor_get();
  s->set_vflip(s, 0);
  s->set_hmirror(s, 0);
  s->set_whitebal(s, 1);
  s->set_exposure_ctrl(s, 1);
  s->set_gain_ctrl(s, 1);
  return true;
}

void setup() {
  Serial.begin(115200);
  pinMode(FLASH_GPIO_NUM, OUTPUT);
  digitalWrite(FLASH_GPIO_NUM, LOW);

  if (!iniciarCamara()) {
    Serial.println("Error al iniciar la camara, reiniciando");
    delay(2000);
    ESP.restart();
  }

  WiFi.mode(WIFI_STA);
  WiFi.setSleep(false);
  WiFi.begin(ssid, password);
  Serial.print("Conectando a WiFi");
  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
    Serial.print(".");
  }
  Serial.println();

  iniciarServidores();

  String ip = WiFi.localIP().toString();
  Serial.println("Pagina:  http://" + ip + "/");
  Serial.println("Stream:  http://" + ip + ":81/stream");
  Serial.println("Foto:    http://" + ip + "/foto");
}

void loop() {
  if (WiFi.status() != WL_CONNECTED) {
    WiFi.reconnect();
    delay(5000);
  }
  delay(1000);
}