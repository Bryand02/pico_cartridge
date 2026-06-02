import _thread
import os


class UserCodeManager:
    STATE_IDLE = "idle"
    STATE_RUNNING = "running"
    STATE_STOPPED = "stopped"
    STATE_ERROR = "error"

    def __init__(self, config_data, machine_controller=None):
        self.config_data = config_data
        self.machine = machine_controller
        self.filename = config_data.get("user_code_file", "user_code.py")
        self.state = self.STATE_IDLE
        self.error = ""
        self.thread_active = False
        self.stop_requested = False
        self.last_output = []

    def log(self, message):
        text = str(message)
        self.last_output.append(text)
        self.last_output = self.last_output[-80:]
        print(text)

    def should_stop(self):
        return self.stop_requested

    def status(self):
        return {
            "state": self.state,
            "error": self.error,
            "thread_active": self.thread_active,
            "filename": self.filename,
            "output": self.last_output,
        }

    def load_code(self):
        if self.filename not in os.listdir():
            return ""
        with open(self.filename, "r") as handle:
            return handle.read()

    def save_code(self, code):
        with open(self.filename, "w") as handle:
            handle.write(code)
        self.log("User code saved to {}".format(self.filename))

    def stop(self):
        self.stop_requested = True
        if not self.thread_active:
            self.state = self.STATE_STOPPED
        return True, "Stop requested"

    def run(self):
        if self.thread_active:
            return False, "User code is already running"
        self.stop_requested = False
        self.thread_active = True
        _thread.start_new_thread(self._run_thread, ())
        return True, "User code started"

    def _run_thread(self):
        self.state = self.STATE_RUNNING
        self.error = ""
        try:
            code = self.load_code()
            if not code.strip():
                raise OSError("No user code saved")

            runtime_api = {
                "__name__": "__main__",
                "cartridge": self,
                "machine_api": self.machine,
                "print": self.log,
            }
            exec(code, runtime_api)

            if self.stop_requested:
                self.state = self.STATE_STOPPED
                self.log("User code stopped")
            else:
                self.state = self.STATE_IDLE
                self.log("User code finished")
        except Exception as exc:
            self.state = self.STATE_ERROR
            self.error = str(exc)
            self.log("User code error: {}".format(exc))
        finally:
            self.thread_active = False
            self.stop_requested = False
