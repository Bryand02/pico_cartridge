# pico_cartridge

`pico_cartridge` es una plataforma para `Raspberry Pi Pico W` con dos capas:

- Un firmware principal que corre directamente en la `Pico W`, aloja una web local y permite dos modos dentro de la misma interfaz:
  - `Workspace`: escribir, guardar, ejecutar y detener codigo MicroPython de usuario.
  - `PICO-CUT`: controlar una maquina de corte con dos motores stepper, jog manual, homing, corte manual y trabajos repetitivos.
- Un dashboard opcional en `server/` para detectar dispositivos, mostrar estado y, si quieres, embeber la web local de la Pico dentro de `Pico Cartridge` en tu PC.

## Estructura

```text
pico_cartridge/
├── .gitignore
├── README.md
├── config.py
├── index.html
├── machine_control.py
├── main.py
├── user_code.py
├── user_code_manager.py
├── web_server.py
├── wifi_manager.py
└── server/
    ├── package.json
    ├── package-lock.json
    ├── server.js
    ├── mqtt.js
    ├── local-broker.js
    ├── database.js
    ├── routes/
    │   ├── devices.js
    │   └── projects.js
    ├── public/
    │   ├── index.html
    │   ├── style.css
    │   └── app.js
    └── data/
        ├── devices.json
        └── projects.json
```

## Firmware principal para Pico W

Estos son los archivos que debes subir a la raiz de la `Raspberry Pi Pico W` usando `Thonny`:

- `main.py`
- `config.py`
- `machine_control.py`
- `wifi_manager.py`
- `web_server.py`
- `user_code_manager.py`
- `user_code.py`
- `index.html`

## Que hace el firmware principal

Cuando cargas ese firmware en la Pico W:

- Arranca en `WiFi station mode` si ya tiene credenciales guardadas.
- Si no tiene configuracion valida, crea un `Access Point`.
- Aloja una web principal directamente desde la propia Pico W.
- Desde la web puedes:
  - editar y guardar codigo MicroPython
  - ejecutar y detener ese codigo
  - cambiar al modulo `PICO-CUT`
  - mover dos motores stepper manualmente
  - hacer `cut once`
  - hacer `home cutter`
  - calibrar `steps/mm`
  - ver el estado de los finales de carrera

## Credenciales AP por defecto

Si no hay configuracion WiFi previa:

- SSID: `PicoCut-Setup`
- Password: `picocut123`
- URL: `http://192.168.4.1`

## Pines usados por PICO-CUT

Configurados en `config.py`:

- Feed step: `GP2`
- Feed dir: `GP3`
- Feed enable: `GP4`
- Cut step: `GP5`
- Cut dir: `GP6`
- Cut enable: `GP7`
- Cut open limit: `GP8`
- Cut closed limit: `GP9`
- Material sensor: `GP10`
- Status LED: `GP25`

## Dashboard opcional en PC

La carpeta `server/` contiene un dashboard opcional en `Node.js` para ejecutar en tu computador.

Sirve para:

- detectar dispositivos
- mostrar estado
- elegir modulos
- embeber la web local de `PICO-CUT` solo cuando selecciones ese modulo

### Instalar y ejecutar

Desde `server/`:

```bash
npm install
npm start
```

Luego abre:

```text
http://localhost:3000
```

## Notas

- El dashboard de PC no reemplaza la web principal de la Pico W. La web principal vive en la propia placa.
- `PICO-CUT` es opcional dentro de la interfaz principal. No domina todo el sistema si no lo eliges.
- La detencion de `user_code.py` es cooperativa: el codigo de usuario debe consultar `cartridge.should_stop()` si quieres poder pararlo limpiamente.

## Siguiente mejora recomendada

- Crear carga dinamica real de modulos para que `PICO-CUT`, `Sensors Lab` y otros modos vivan como plugins dentro del firmware principal.
