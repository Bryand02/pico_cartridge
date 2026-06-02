import network
import utime


class WiFiManager:
    def __init__(self, config_data):
        self.config_data = config_data
        self.sta = network.WLAN(network.STA_IF)
        self.ap = network.WLAN(network.AP_IF)
        self.mode = "AP"
        self.ip_address = config_data["ap_ip"]

    def _configure_ap(self):
        ap_ssid = self.config_data["ap_ssid"]
        ap_password = self.config_data["ap_password"]
        ap_ip = self.config_data["ap_ip"]

        self.sta.active(False)
        self.ap.active(True)
        self.ap.config(essid=ap_ssid, password=ap_password, authmode=network.AUTH_WPA_WPA2_PSK)

        try:
            self.ap.ifconfig((ap_ip, "255.255.255.0", ap_ip, ap_ip))
        except Exception:
            pass

        self.mode = "AP"
        self.ip_address = ap_ip
        return {
            "mode": self.mode,
            "ip": self.ip_address,
            "ssid": ap_ssid,
        }

    def _connect_station(self):
        wifi = self.config_data.get("wifi", {})
        ssid = wifi.get("ssid", "")
        password = wifi.get("password", "")

        if not ssid:
            return False

        self.ap.active(False)
        self.sta.active(True)

        if self.sta.isconnected():
            self.sta.disconnect()

        self.sta.connect(ssid, password)

        for _ in range(20):
            if self.sta.isconnected():
                self.mode = "STA"
                self.ip_address = self.sta.ifconfig()[0]
                return True
            utime.sleep_ms(500)

        self.sta.active(False)
        return False

    def start(self):
        if self._connect_station():
            return {
                "mode": self.mode,
                "ip": self.ip_address,
                "ssid": self.config_data["wifi"]["ssid"],
            }
        return self._configure_ap()

    def connection_status(self):
        if self.mode == "STA" and self.sta.isconnected():
            return {
                "mode": "STA",
                "ip": self.sta.ifconfig()[0],
                "ssid": self.config_data["wifi"]["ssid"],
            }
        return {
            "mode": "AP",
            "ip": self.config_data["ap_ip"],
            "ssid": self.config_data["ap_ssid"],
        }
