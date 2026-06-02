const mqtt = require("mqtt");
const EventEmitter = require("events");
const { upsertDevice } = require("./database");

class CartridgeBroker extends EventEmitter {
  constructor() {
    super();
    this.devices = new Map();
    this.logs = [];
    this.client = null;
  }

  connect() {
    const brokerUrl = process.env.MQTT_URL || "mqtt://127.0.0.1:1883";
    this.client = mqtt.connect(brokerUrl, {
      clientId: `pico-cartridge-server-${Math.random().toString(16).slice(2, 10)}`
    });

    this.client.on("connect", () => {
      console.log("[mqtt] conectado a", brokerUrl);
      this.client.subscribe("pico/+/status");
      this.client.subscribe("pico/+/log");
      this.client.subscribe("pico/+/telemetry");
    });

    this.client.on("message", (topic, payloadBuffer) => {
      const payloadText = payloadBuffer.toString("utf8");
      let payload;

      try {
        payload = JSON.parse(payloadText);
      } catch (error) {
        payload = { raw: payloadText };
      }

      const parts = topic.split("/");
      const deviceId = parts[1];
      const channel = parts[2];
      const now = new Date().toISOString();

      if (channel === "status") {
        const device = upsertDevice({
          deviceId,
          status: payload.state || payload.status || "online",
          cartridgeProgram: payload.cartridgeProgram || "generic",
          ip: payload.ip || "",
          firmwareVersion: payload.firmwareVersion || "",
          lastSeen: now,
          telemetry: payload.telemetry || {}
        });
        this.devices.set(deviceId, device);
        this.emit("device-update", device);
      }

      if (channel === "telemetry") {
        const previous = this.devices.get(deviceId) || { deviceId };
        const device = upsertDevice({
          ...previous,
          deviceId,
          lastSeen: now,
          telemetry: payload
        });
        this.devices.set(deviceId, device);
        this.emit("device-update", device);
      }

      if (channel === "log") {
        const logEntry = {
          id: `log-${Date.now()}-${Math.random().toString(16).slice(2, 8)}`,
          deviceId,
          timestamp: now,
          message: payload.message || payload.raw || ""
        };
        this.logs.push(logEntry);
        this.logs = this.logs.slice(-200);
        this.emit("log", logEntry);
      }
    });

    this.client.on("error", (error) => {
      console.error("[mqtt] error:", error.message);
    });
  }

  getDevices() {
    return Array.from(this.devices.values());
  }

  getLogs(deviceId) {
    if (!deviceId) {
      return this.logs.slice(-100);
    }
    return this.logs.filter((item) => item.deviceId === deviceId).slice(-100);
  }

  publishCommand(deviceId, command, extra = {}) {
    const payload = JSON.stringify({
      command,
      ...extra
    });
    this.client.publish(`pico/${deviceId}/command`, payload);
  }

  publishCode(deviceId, filename, code, extra = {}) {
    const payload = JSON.stringify({
      command: "save_code",
      filename,
      code,
      ...extra
    });
    this.client.publish(`pico/${deviceId}/code`, payload);
  }
}

module.exports = new CartridgeBroker();
