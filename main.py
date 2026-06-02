import machine

import config
from machine_control import MachineController
from user_code_manager import UserCodeManager
from web_server import WebServer
from wifi_manager import WiFiManager


def main():
    machine.freq(125000000)

    config_data = config.load_config()
    machine_controller = MachineController(config_data)
    user_code_manager = UserCodeManager(config_data, machine_controller)

    print("Starting PICO-CUT...")
    if not machine_controller.home_cut_motor():
        print("Warning: cutter homing failed:", machine_controller.status()["error"])

    wifi = WiFiManager(config_data)
    network_info = wifi.start()
    print("Network mode:", network_info["mode"])
    print("SSID:", network_info["ssid"])
    print("Open:", "http://{}/".format(network_info["ip"]))

    server = WebServer(machine_controller, wifi, user_code_manager, config_data)
    server.serve_forever()


main()
