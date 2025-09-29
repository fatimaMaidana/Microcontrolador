import board
import time
import digitalio
import analogio
import json
import time
import wifi
import socketpool
import adafruit_minimqtt.adafruit_minimqtt as MQTT

# Configuraci�n de RED
SSID = "wfrre-Docentes"
PASSWORD = "20$tscFrre.24"
BROKER = "10.13.100.154"  
NOMBRE_EQUIPO = "benders"
DESCOVERY_TOPIC = "descubrir"
TOPIC = f"sensores/{NOMBRE_EQUIPO}"

print(f"Intentando conectar a {SSID}...")
try:
    wifi.radio.connect(SSID, PASSWORD)
    print(f"Conectado a {SSID}")
    print(f"Direccion IP: {wifi.radio.ipv4_address}")
except Exception as e:
    print(f"Error al conectar a WiFi: {e}")
    while True:
        pass 

# Configuracion MQTT 
pool = socketpool.SocketPool(wifi.radio)

def connect(client, userdata, flags, rc):
    print("Conectado al broker MQTT")
    client.publish(DESCOVERY_TOPIC, json.dumps({"equipo":NOMBRE_EQUIPO,"magnitudes": ["luz", "inclinacion"]}))

mqtt_client = MQTT.MQTT(
    broker=BROKER,
    port=1883,
    socket_pool=pool
)

mqtt_client.on_connect = connect
mqtt_client.connect()

# Usamos estas varaibles globales para controlar cada cuanto publicamos
last_pub = 0
PUB_INTERVAL = 5  
def publish():
    global last_pub
    now = time.monotonic()
    print(sensor_luz.value)
    if now - last_pub >= PUB_INTERVAL:
        try:
            luz_topic = f"{TOPIC}/luz" 
            mqtt_client.publish(luz_topic, str(sensor_luz.value))
            
            incl_topic = f"{TOPIC}/inclinacion" 
            mqtt_client.publish(incl_topic, str(sensor_inclinacion.value))
            
            last_pub = now
          
        except Exception as e:
            print(f"Error publicando MQTT: {e}")


# --- LED y Buzzer ---
led = digitalio.DigitalInOut(board.GP15)
led.direction = digitalio.Direction.OUTPUT

buzzer = digitalio.DigitalInOut(board.GP14)
buzzer.direction = digitalio.Direction.OUTPUT

# --- Sensores ---
sensor_luz = analogio.AnalogIn(board.GP26)
sensor_inclinacion = digitalio.DigitalInOut(board.GP27)
sensor_inclinacion.direction = digitalio.Direction.INPUT
sensor_inclinacion.pull = digitalio.Pull.DOWN

# --- Display 7 segmentos ---
segmentos = {
    "a": digitalio.DigitalInOut(board.GP4),
    "b": digitalio.DigitalInOut(board.GP5),
    "c": digitalio.DigitalInOut(board.GP8),
    "d": digitalio.DigitalInOut(board.GP7),
    "e": digitalio.DigitalInOut(board.GP6),
    "f": digitalio.DigitalInOut(board.GP3),
    "g": digitalio.DigitalInOut(board.GP2),
}

# Configurar pines del display como salida
for seg in segmentos.values():
    seg.direction = digitalio.Direction.OUTPUT

# --- Numeros para el display ---
numeros = {
    0: ["a","b","c","d","e","f"],
    1: ["b","c"],
    2: ["a","b","d","e","g"],
    3: ["a","b","c","d","g"]
}

def apagar_display():
    for seg in segmentos.values():
        seg.value = False

def mostrar_numero(n):
    apagar_display()
    if n in numeros:
        for seg in numeros[n]:
            segmentos[seg].value = True

def beep(times):
    for _ in range(times):
        buzzer.value = True
        time.sleep(0.2)
        buzzer.value = False
        time.sleep(0.2)

def blink_led(times):
    for _ in range(times):
        led.value = True
        time.sleep(0.2)
        led.value = False
        time.sleep(0.2)

# --- Variables ---
estado = 0
umbral_luz = 20000
tilt_count = 0
luz_eventos = 0
ultimo_tilt = 0
luz_activa = False

# --- Estado inicial ---
mostrar_numero(0)
print("Estado inicial: 0 (Normal)")

# --- Bucle principal ---
while True:
    tilt_val = sensor_inclinacion.value
    luz_val = sensor_luz.value

    # Mostrar valores
    # print(f"Luz: {luz_val} | Tilt: {tilt_count} veces | Estado: {estado}")

    # --- Detectar transicion del tilt ---
    if tilt_val == 1 and ultimo_tilt == 0:
        tilt_count += 1
        ultimo_tilt = 1
        if estado < 1:
            estado = 1
            mostrar_numero(1)
            beep(3)
    elif tilt_val == 0:
        ultimo_tilt = 0

    # --- Detectar transicion de luz ---
    if luz_val > umbral_luz and not luz_activa:
        luz_eventos += 1
        luz_activa = True
        if luz_eventos == 1 and estado < 2:
            estado = 2
            mostrar_numero(2)
            blink_led(5)
            beep(3)
        elif luz_eventos >= 2 and tilt_count > 0:
            estado = 3
            mostrar_numero(3)
            blink_led(5)
            beep(5)
    elif luz_val <= umbral_luz:
        luz_activa = False
    publish()
    time.sleep(0.2)
