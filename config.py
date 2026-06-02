import os

try:
    import ujson as json
except ImportError:
    import json


CONFIG_FILE = "config.json"

DEFAULT_CONFIG = {
    "machine_name": "PICO-CARTRIDGE",
    "default_module": "generic",
    "steps_per_mm": 80.0,
    "ap_ssid": "PicoCut-Setup",
    "ap_password": "picocut123",
    "ap_ip": "192.168.4.1",
    "user_code_file": "user_code.py",
    "wifi": {
        "ssid": "",
        "password": "",
    },
    "pins": {
        "feed_step": 2,
        "feed_dir": 3,
        "feed_enable": 4,
        "cut_step": 5,
        "cut_dir": 6,
        "cut_enable": 7,
        "cut_open_limit": 8,
        "cut_closed_limit": 9,
        "material_sensor": 10,
        "status_led": 25,
    },
    "timing": {
        "feed_pulse_us": 500,
        "cut_pulse_us": 700,
        "cut_timeout_ms": 5000,
        "sensor_debounce_ms": 30,
    },
}


def _deep_copy(value):
    if isinstance(value, dict):
        result = {}
        for key in value:
            result[key] = _deep_copy(value[key])
        return result
    if isinstance(value, list):
        return [_deep_copy(item) for item in value]
    return value


def _merge_defaults(source, defaults):
    merged = _deep_copy(defaults)
    for key in source:
        if isinstance(source[key], dict) and isinstance(merged.get(key), dict):
            merged[key] = _merge_defaults(source[key], merged[key])
        else:
            merged[key] = source[key]
    return merged


def config_exists():
    try:
        os.stat(CONFIG_FILE)
        return True
    except OSError:
        return False


def load_config():
    if not config_exists():
        return _deep_copy(DEFAULT_CONFIG)

    try:
        with open(CONFIG_FILE, "r") as handle:
            data = json.load(handle)
        return _merge_defaults(data, DEFAULT_CONFIG)
    except Exception:
        return _deep_copy(DEFAULT_CONFIG)


def save_config(config):
    with open(CONFIG_FILE, "w") as handle:
        json.dump(config, handle)


def update_wifi_settings(ssid, password):
    config = load_config()
    config["wifi"]["ssid"] = ssid
    config["wifi"]["password"] = password
    save_config(config)
    return config


def update_steps_per_mm(steps_per_mm):
    config = load_config()
    config["steps_per_mm"] = float(steps_per_mm)
    save_config(config)
    return config
