import socket, json, time, os

IP = "181.66.159.216"
PUERTO = 27017

def consultar(peticion):
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.settimeout(4)
    s.sendto(peticion, (IP, PUERTO))
    datos, _ = s.recvfrom(4096)
    if len(datos) > 5 and datos[4:5] == b'A':
        challenge = datos[5:9]
        if peticion[4:5] == b'U':
            s.sendto(peticion[:5] + challenge, (IP, PUERTO))
        else:
            s.sendto(peticion + challenge, (IP, PUERTO))
        datos, _ = s.recvfrom(4096)
    s.close()
    return datos

def leer_texto(datos, pos):
    fin = datos.index(b'\x00', pos)
    return datos[pos:fin].decode('utf-8', 'replace'), fin + 1

def estado_servidor():
    datos = consultar(b'\xff\xff\xff\xffTSource Engine Query\x00')
    tipo = datos[4:5]
    if tipo == b'I':
        pos = 6
        nombre, pos = leer_texto(datos, pos)
        mapa, pos = leer_texto(datos, pos)
        carpeta, pos = leer_texto(datos, pos)
        juego, pos = leer_texto(datos, pos)
        pos += 2
        jugadores = datos[pos]; maximo = datos[pos+1]
        return mapa, jugadores, maximo
    if tipo == b'm':
        pos = 5
        direccion, pos = leer_texto(datos, pos)
        nombre, pos = leer_texto(datos, pos)
        mapa, pos = leer_texto(datos, pos)
        carpeta, pos = leer_texto(datos, pos)
        juego, pos = leer_texto(datos, pos)
        jugadores = datos[pos]; maximo = datos[pos+1]
        return mapa, jugadores, maximo
    raise Exception('Respuesta inesperada: ' + repr(tipo))

def lista_jugadores():
    datos = consultar(b'\xff\xff\xff\xffU\xff\xff\xff\xff')
    if datos[4:5] != b'D':
        return []
    cantidad = datos[5]
    pos = 6
    nombres = []
    for _ in range(cantidad):
        pos += 1
        nombre, pos = leer_texto(datos, pos)
        pos += 8
        if nombre:
            nombres.append(nombre)
    return nombres

try:
    mapa, jugadores, maximo = estado_servidor()
    nuevo = {
        "online": True,
        "mapa": mapa,
        "jugadores": jugadores,
        "maximo": maximo,
        "nombres": lista_jugadores(),
        "actualizado": int(time.time())
    }
except Exception as e:
    print('Error consultando:', e)
    nuevo = {"online": False, "mapa": "", "jugadores": 0, "maximo": 20,
             "nombres": [], "actualizado": int(time.time())}

viejo = {}
if os.path.exists('estado.json'):
    try:
        viejo = json.load(open('estado.json'))
    except:
        viejo = {}

def sin_fecha(d):
    return {k: v for k, v in d.items() if k != 'actualizado'}

if sin_fecha(viejo) != sin_fecha(nuevo):
    json.dump(nuevo, open('estado.json', 'w'), ensure_ascii=False)
    print('Estado actualizado:', nuevo)
else:
    print('Sin cambios')
