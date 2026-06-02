import _thread
import machine
import utime


class StepperMotor:
    def __init__(self, step_pin, dir_pin, enable_pin, pulse_us=500, invert_enable=False):
        self.step = machine.Pin(step_pin, machine.Pin.OUT)
        self.direction = machine.Pin(dir_pin, machine.Pin.OUT)
        self.enable = machine.Pin(enable_pin, machine.Pin.OUT)
        self.pulse_us = pulse_us
        self.invert_enable = invert_enable
        self.enabled = False
        self.disable()

    def _enable_value(self, active):
        if self.invert_enable:
            return 1 if active else 0
        return 0 if active else 1

    def set_pulse_us(self, pulse_us):
        self.pulse_us = max(100, int(pulse_us))

    def enable_motor(self):
        self.enable.value(self._enable_value(True))
        self.enabled = True

    def disable(self):
        self.enable.value(self._enable_value(False))
        self.enabled = False

    def move_steps(self, steps, forward=True, stop_flag=None):
        self.enable_motor()
        self.direction.value(1 if forward else 0)
        moved = 0

        for _ in range(int(steps)):
            if stop_flag and stop_flag():
                break
            self.step.value(1)
            utime.sleep_us(self.pulse_us)
            self.step.value(0)
            utime.sleep_us(self.pulse_us)
            moved += 1

        return moved


class MachineController:
    STATE_IDLE = "idle"
    STATE_RUNNING = "running"
    STATE_PAUSED = "paused"
    STATE_ERROR = "error"
    STATE_DONE = "done"
    CUT_OPEN = "OPEN"
    CUT_CLOSED = "CLOSED"
    CUT_UNKNOWN = "UNKNOWN"

    LED_COLORS = {
        STATE_IDLE: 0,
        STATE_RUNNING: 1,
        STATE_PAUSED: 1,
        STATE_ERROR: 1,
        STATE_DONE: 0,
    }

    def __init__(self, config_data):
        pins = config_data["pins"]
        timing = config_data["timing"]

        self.lock = _thread.allocate_lock()
        self.config_data = config_data

        self.feed_motor = StepperMotor(
            pins["feed_step"],
            pins["feed_dir"],
            pins["feed_enable"],
            timing["feed_pulse_us"],
        )
        self.cut_motor = StepperMotor(
            pins["cut_step"],
            pins["cut_dir"],
            pins["cut_enable"],
            timing["cut_pulse_us"],
        )

        self.cut_open_limit = machine.Pin(pins["cut_open_limit"], machine.Pin.IN, machine.Pin.PULL_UP)
        self.cut_closed_limit = machine.Pin(pins["cut_closed_limit"], machine.Pin.IN, machine.Pin.PULL_UP)
        self.material_sensor = machine.Pin(pins["material_sensor"], machine.Pin.IN, machine.Pin.PULL_UP)
        self.status_led = machine.Pin(pins["status_led"], machine.Pin.OUT)

        self.steps_per_mm = float(config_data["steps_per_mm"])
        self.cut_timeout_ms = int(timing["cut_timeout_ms"])
        self.material_sensor_enabled = True

        self.state = self.STATE_IDLE
        self.error = ""
        self.length_mm = 0
        self.quantity = 0
        self.completed = 0
        self.progress = 0
        self.material = "Custom"
        self.feed_position = 0
        self.cut_position = self.CUT_UNKNOWN
        self.job_speed = 1000
        self.worker_active = False
        self.stop_requested = False
        self.pause_requested = False

    def _with_lock(self, callback):
        self.lock.acquire()
        try:
            return callback()
        finally:
            self.lock.release()

    def _set_state(self, state, error=""):
        def update():
            self.state = state
            self.error = error
            self._apply_led()

        self._with_lock(update)

    def _apply_led(self):
        if self.state == self.STATE_RUNNING:
            self.status_led.value(1)
        elif self.state == self.STATE_PAUSED:
            self.status_led.value(utime.ticks_ms() // 300 % 2)
        elif self.state == self.STATE_ERROR:
            self.status_led.value(1)
        elif self.state == self.STATE_DONE:
            self.status_led.value(0)
        else:
            self.status_led.value(0)

    def update_steps_per_mm(self, value):
        self.steps_per_mm = float(value)

    def status(self):
        def snapshot():
            return {
                "machine": self.config_data["machine_name"],
                "state": self.state,
                "length_mm": self.length_mm,
                "quantity": self.quantity,
                "completed": self.completed,
                "progress": self.progress,
                "material": self.material,
                "steps_per_mm": self.steps_per_mm,
                "feed_position": self.feed_position,
                "cut_position": self.cut_position,
                "open_limit": self._limit_open_triggered(),
                "closed_limit": self._limit_closed_triggered(),
                "error": self.error,
            }

        return self._with_lock(snapshot)

    def _sensor_material_present(self):
        if not self.material_sensor_enabled:
            return True
        return self.material_sensor.value() == 0

    def _limit_open_triggered(self):
        return self.cut_open_limit.value() == 0

    def _limit_closed_triggered(self):
        return self.cut_closed_limit.value() == 0

    def _wait_if_paused(self):
        while self.pause_requested and not self.stop_requested:
            self._set_state(self.STATE_PAUSED, self.error)
            utime.sleep_ms(100)
        if not self.stop_requested and self.state != self.STATE_RUNNING:
            self._set_state(self.STATE_RUNNING, self.error)

    def _should_stop(self):
        self._wait_if_paused()
        return self.stop_requested

    def _set_error(self, message):
        self._set_state(self.STATE_ERROR, message)

    def _set_idle_message(self, message=""):
        self._set_state(self.STATE_IDLE, message)

    def _complete_job(self):
        self._set_state(self.STATE_DONE, "")
        self.feed_motor.disable()
        self.cut_motor.disable()

    def _reset_counters(self, job):
        def update():
            self.length_mm = float(job.get("length_mm", 0))
            self.quantity = int(job.get("quantity", 0))
            self.completed = 0
            self.progress = 0
            self.material = job.get("material", "Custom")
            self.job_speed = int(job.get("speed", 1000))
            steps_per_second = max(50, self.job_speed)
            self.feed_motor.set_pulse_us(max(100, int(500000 / steps_per_second)))
            self.error = ""
            self.state = self.STATE_RUNNING
            self._apply_led()

        self._with_lock(update)

    def _update_progress(self):
        def update():
            if self.quantity > 0:
                self.progress = int((self.completed * 100) / self.quantity)
            else:
                self.progress = 0

        self._with_lock(update)

    def home_cut_motor(self):
        self.cut_motor.enable_motor()

        if self._limit_open_triggered():
            self.cut_position = self.CUT_OPEN
            self.cut_motor.disable()
            return True

        started = utime.ticks_ms()
        while not self._limit_open_triggered():
            if utime.ticks_diff(utime.ticks_ms(), started) > self.cut_timeout_ms:
                self.cut_motor.disable()
                self.cut_position = self.CUT_UNKNOWN
                self._set_error("Open limit not found during homing")
                return False
            self.cut_motor.move_steps(1, forward=False, stop_flag=lambda: self.stop_requested)

        self.cut_position = self.CUT_OPEN
        self.cut_motor.disable()
        return True

    def jog_feed(self, steps, forward=True):
        if self.worker_active:
            return False, "Cannot jog while a job is running"

        total_steps = abs(int(steps))
        moved = self.feed_motor.move_steps(total_steps, forward=forward)
        self.feed_position += moved if forward else -moved
        self.feed_motor.disable()
        self._set_state(self.STATE_IDLE, "")
        return True, "Feed jog complete"

    def jog_cut(self, steps, forward=True):
        if self.worker_active:
            return False, "Cannot jog while a job is running"

        total_steps = abs(int(steps))
        moved = self.cut_motor.move_steps(total_steps, forward=forward)
        if moved > 0:
            if self._limit_closed_triggered():
                self.cut_position = self.CUT_CLOSED
            elif self._limit_open_triggered():
                self.cut_position = self.CUT_OPEN
            else:
                self.cut_position = self.CUT_UNKNOWN
        self.cut_motor.disable()
        self._set_state(self.STATE_IDLE, "")
        return True, "Cut jog complete"

    def cut_once(self):
        if self.worker_active:
            return False, "Cannot cut while a job is running"
        self.stop_requested = False
        self.pause_requested = False
        self._set_state(self.STATE_RUNNING, "")
        ok = self._perform_cut_cycle()
        if ok:
            self._set_idle_message("")
            return True, "Manual cut complete"
        return False, self.error or "Manual cut failed"

    def zero_feed_position(self):
        self.feed_position = 0
        return True, "Feed position reset"

    def _feed_material(self, length_mm):
        steps = int(round(float(length_mm) * self.steps_per_mm))
        if steps <= 0:
            return True

        moved = self.feed_motor.move_steps(steps, forward=True, stop_flag=self._should_stop)
        self.feed_position += moved

        if moved < steps:
            if self.stop_requested:
                self._set_idle_message("Job stopped")
            else:
                self._set_error("Job stopped while feeding")
            return False
        return True

    def _close_cutter(self):
        started = utime.ticks_ms()
        while not self._limit_closed_triggered():
            if utime.ticks_diff(utime.ticks_ms(), started) > self.cut_timeout_ms:
                self.cut_position = self.CUT_UNKNOWN
                self._set_error("Closed limit not found")
                return False
            moved = self.cut_motor.move_steps(1, forward=True, stop_flag=self._should_stop)
            if moved == 0 and self.stop_requested:
                self._set_idle_message("Job stopped")
                return False
        self.cut_position = self.CUT_CLOSED
        return True

    def _open_cutter(self):
        started = utime.ticks_ms()
        while not self._limit_open_triggered():
            if utime.ticks_diff(utime.ticks_ms(), started) > self.cut_timeout_ms:
                self.cut_position = self.CUT_UNKNOWN
                self._set_error("Open limit not found")
                return False
            moved = self.cut_motor.move_steps(1, forward=False, stop_flag=self._should_stop)
            if moved == 0 and self.stop_requested:
                self._set_idle_message("Job stopped")
                return False
        self.cut_position = self.CUT_OPEN
        return True

    def _perform_cut_cycle(self):
        self.cut_motor.enable_motor()

        if not self._close_cutter():
            self.cut_motor.disable()
            return False

        utime.sleep_ms(60)

        if not self._open_cutter():
            self.cut_motor.disable()
            return False

        self.cut_motor.disable()
        return True

    def _run_job(self, job):
        try:
            self._reset_counters(job)
            self.stop_requested = False
            self.pause_requested = False

            if not self.home_cut_motor():
                return

            for index in range(self.quantity):
                if self.stop_requested:
                    self._set_idle_message("Job stopped")
                    return

                if not self._sensor_material_present():
                    self._set_error("Material absent")
                    return

                if not self._feed_material(self.length_mm):
                    return

                if not self._perform_cut_cycle():
                    return

                def update_completed():
                    self.completed = index + 1

                self._with_lock(update_completed)
                self._update_progress()

            self._complete_job()
        except Exception as exc:
            self._set_error("Unhandled error: {}".format(exc))
        finally:
            self.worker_active = False
            self.pause_requested = False
            self.stop_requested = False
            self.feed_motor.disable()
            self.cut_motor.disable()

    def start_job(self, job):
        if self.worker_active:
            return False, "A job is already running"

        quantity = int(job.get("quantity", 0))
        length_mm = float(job.get("length_mm", 0))
        if quantity <= 0 or length_mm <= 0:
            return False, "Length and quantity must be greater than zero"

        self.worker_active = True
        _thread.start_new_thread(self._run_job, (job,))
        return True, "Job started"

    def pause_job(self):
        if not self.worker_active:
            return False, "No active job"
        self.pause_requested = True
        self._set_state(self.STATE_PAUSED, self.error)
        return True, "Job paused"

    def resume_job(self):
        if not self.worker_active:
            return False, "No active job"
        self.pause_requested = False
        self._set_state(self.STATE_RUNNING, self.error)
        return True, "Job resumed"

    def stop_job(self):
        if not self.worker_active:
            self._set_state(self.STATE_IDLE, "")
            return True, "No active job"
        self.stop_requested = True
        return True, "Stop requested"
