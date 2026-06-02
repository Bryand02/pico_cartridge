import gc
import socket

try:
    import ujson as json
except ImportError:
    import json

import config


class WebServer:
    def __init__(self, machine_controller, wifi_manager, user_code_manager, config_data):
        self.machine = machine_controller
        self.wifi_manager = wifi_manager
        self.user_code = user_code_manager
        self.config_data = config_data
        self.address = ("0.0.0.0", 80)

    def _read_index_html(self):
        with open("index.html", "r") as handle:
            return handle.read()

    def _send_response(self, client, status, content_type, body):
        if isinstance(body, str):
            body_bytes = body.encode("utf-8")
        else:
            body_bytes = body

        headers = [
            "HTTP/1.1 {}".format(status),
            "Content-Type: {}".format(content_type),
            "Content-Length: {}".format(len(body_bytes)),
            "Connection: close",
            "Cache-Control: no-store",
            "",
            "",
        ]
        client.sendall("\r\n".join(headers).encode("utf-8"))
        client.sendall(body_bytes)

    def _json_response(self, client, status_code, payload):
        self._send_response(client, status_code, "application/json", json.dumps(payload))

    def _parse_request(self, client):
        client_file = client.makefile("rwb", 0)
        request_line = client_file.readline().decode("utf-8").strip()
        if not request_line:
            return None

        method, path, _ = request_line.split(" ", 2)
        headers = {}

        while True:
            line = client_file.readline().decode("utf-8")
            if not line or line == "\r\n":
                break
            key, value = line.split(":", 1)
            headers[key.strip().lower()] = value.strip()

        body = b""
        content_length = int(headers.get("content-length", "0"))
        if content_length > 0:
            body = client_file.read(content_length)

        return {
            "method": method,
            "path": path,
            "headers": headers,
            "body": body,
        }

    def _parse_json_body(self, request):
        body = request.get("body", b"")
        if not body:
            return {}
        return json.loads(body.decode("utf-8"))

    def _handle_status(self, client):
        payload = self.machine.status()
        payload["network"] = self.wifi_manager.connection_status()
        payload["module"] = self.config_data.get("default_module", "generic")
        payload["user_code"] = self.user_code.status()
        self._json_response(client, "200 OK", payload)

    def _handle_get_code(self, client):
        self._json_response(client, "200 OK", {
            "ok": True,
            "filename": self.user_code.filename,
            "code": self.user_code.load_code(),
            "user_code": self.user_code.status(),
        })

    def _handle_save_code(self, client, request):
        data = self._parse_json_body(request)
        code = data.get("code", "")
        self.user_code.save_code(code)
        self._json_response(client, "200 OK", {
            "ok": True,
            "message": "Code saved",
            "user_code": self.user_code.status(),
        })

    def _handle_run_code(self, client):
        ok, message = self.user_code.run()
        status = "200 OK" if ok else "400 Bad Request"
        self._json_response(client, status, {
            "ok": ok,
            "message": message,
            "user_code": self.user_code.status(),
        })

    def _handle_stop_code(self, client):
        ok, message = self.user_code.stop()
        self._json_response(client, "200 OK", {
            "ok": ok,
            "message": message,
            "user_code": self.user_code.status(),
        })

    def _handle_start(self, client, request):
        job = self._parse_json_body(request)
        ok, message = self.machine.start_job(job)
        status = "200 OK" if ok else "400 Bad Request"
        self._json_response(client, status, {"ok": ok, "message": message, "status": self.machine.status()})

    def _handle_pause(self, client):
        ok, message = self.machine.pause_job()
        status = "200 OK" if ok else "400 Bad Request"
        self._json_response(client, status, {"ok": ok, "message": message, "status": self.machine.status()})

    def _handle_resume(self, client):
        ok, message = self.machine.resume_job()
        status = "200 OK" if ok else "400 Bad Request"
        self._json_response(client, status, {"ok": ok, "message": message, "status": self.machine.status()})

    def _handle_stop(self, client):
        ok, message = self.machine.stop_job()
        status = "200 OK" if ok else "400 Bad Request"
        self._json_response(client, status, {"ok": ok, "message": message, "status": self.machine.status()})

    def _handle_calibrate(self, client, request):
        data = self._parse_json_body(request)
        steps_per_mm = float(data.get("steps_per_mm", 0))
        if steps_per_mm <= 0:
            self._json_response(client, "400 Bad Request", {"ok": False, "message": "steps_per_mm must be greater than zero"})
            return

        updated = config.update_steps_per_mm(steps_per_mm)
        self.machine.update_steps_per_mm(updated["steps_per_mm"])
        self._json_response(client, "200 OK", {"ok": True, "message": "Calibration saved", "steps_per_mm": updated["steps_per_mm"]})

    def _handle_wifi(self, client, request):
        data = self._parse_json_body(request)
        ssid = data.get("ssid", "").strip()
        password = data.get("password", "")
        if not ssid:
            self._json_response(client, "400 Bad Request", {"ok": False, "message": "SSID is required"})
            return

        config.update_wifi_settings(ssid, password)
        self._json_response(client, "200 OK", {"ok": True, "message": "WiFi saved. Reboot the Pico W to connect to the new network."})

    def _handle_jog_feed(self, client, request):
        data = self._parse_json_body(request)
        steps = int(data.get("steps", 0))
        direction = data.get("direction", "forward")
        if steps <= 0:
            self._json_response(client, "400 Bad Request", {"ok": False, "message": "steps must be greater than zero"})
            return
        ok, message = self.machine.jog_feed(steps, forward=(direction != "reverse"))
        status = "200 OK" if ok else "400 Bad Request"
        self._json_response(client, status, {"ok": ok, "message": message, "status": self.machine.status()})

    def _handle_jog_cut(self, client, request):
        data = self._parse_json_body(request)
        steps = int(data.get("steps", 0))
        direction = data.get("direction", "close")
        if steps <= 0:
            self._json_response(client, "400 Bad Request", {"ok": False, "message": "steps must be greater than zero"})
            return
        ok, message = self.machine.jog_cut(steps, forward=(direction == "close"))
        status = "200 OK" if ok else "400 Bad Request"
        self._json_response(client, status, {"ok": ok, "message": message, "status": self.machine.status()})

    def _handle_cut_once(self, client):
        ok, message = self.machine.cut_once()
        status = "200 OK" if ok else "400 Bad Request"
        self._json_response(client, status, {"ok": ok, "message": message, "status": self.machine.status()})

    def _handle_home_cut(self, client):
        ok = self.machine.home_cut_motor()
        status = "200 OK" if ok else "400 Bad Request"
        message = "Cut homing complete" if ok else self.machine.status().get("error", "Homing failed")
        self._json_response(client, status, {"ok": ok, "message": message, "status": self.machine.status()})

    def _handle_zero_feed(self, client):
        ok, message = self.machine.zero_feed_position()
        self._json_response(client, "200 OK", {"ok": ok, "message": message, "status": self.machine.status()})

    def _route_request(self, client, request):
        method = request["method"]
        path = request["path"]

        if method == "GET" and path == "/":
            self._send_response(client, "200 OK", "text/html; charset=utf-8", self._read_index_html())
            return
        if method == "GET" and path == "/api/status":
            self._handle_status(client)
            return
        if method == "GET" and path == "/api/code":
            self._handle_get_code(client)
            return
        if method == "POST" and path == "/api/start":
            self._handle_start(client, request)
            return
        if method == "POST" and path == "/api/pause":
            self._handle_pause(client)
            return
        if method == "POST" and path == "/api/resume":
            self._handle_resume(client)
            return
        if method == "POST" and path == "/api/stop":
            self._handle_stop(client)
            return
        if method == "POST" and path == "/api/calibrate":
            self._handle_calibrate(client, request)
            return
        if method == "POST" and path == "/api/wifi":
            self._handle_wifi(client, request)
            return
        if method == "POST" and path == "/api/jog-feed":
            self._handle_jog_feed(client, request)
            return
        if method == "POST" and path == "/api/jog-cut":
            self._handle_jog_cut(client, request)
            return
        if method == "POST" and path == "/api/cut-once":
            self._handle_cut_once(client)
            return
        if method == "POST" and path == "/api/home-cut":
            self._handle_home_cut(client)
            return
        if method == "POST" and path == "/api/zero-feed":
            self._handle_zero_feed(client)
            return
        if method == "POST" and path == "/api/code":
            self._handle_save_code(client, request)
            return
        if method == "POST" and path == "/api/run-code":
            self._handle_run_code(client)
            return
        if method == "POST" and path == "/api/stop-code":
            self._handle_stop_code(client)
            return

        self._json_response(client, "404 Not Found", {"ok": False, "message": "Endpoint not found"})

    def serve_forever(self):
        server = socket.socket()
        server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        server.bind(self.address)
        server.listen(2)
        print("HTTP server listening on port 80")

        while True:
            client, _ = server.accept()
            try:
                request = self._parse_request(client)
                if request:
                    self._route_request(client, request)
            except Exception as exc:
                self._json_response(client, "500 Internal Server Error", {"ok": False, "message": str(exc)})
            finally:
                try:
                    client.close()
                except Exception:
                    pass
                gc.collect()
