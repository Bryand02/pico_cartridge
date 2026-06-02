const path = require("path");
const express = require("express");
const { WebSocketServer } = require("ws");
const { startLocalBroker } = require("./local-broker");
const broker = require("./mqtt");
const projectRoutes = require("./routes/projects");
const deviceRoutes = require("./routes/devices");

const app = express();
const port = Number(process.env.PORT || 3000);

startLocalBroker();

app.use(express.json({ limit: "2mb" }));
app.use(express.static(path.join(__dirname, "public")));

app.get("/api/health", (_req, res) => {
  res.json({
    ok: true,
    service: "pico-cartridge-server"
  });
});

app.use("/api/projects", projectRoutes);
app.use("/api/devices", deviceRoutes);

const server = app.listen(port, () => {
  console.log(`Pico Cartridge server escuchando en http://localhost:${port}`);
});

const wss = new WebSocketServer({ server, path: "/ws" });

function broadcast(event) {
  const data = JSON.stringify(event);
  for (const client of wss.clients) {
    if (client.readyState === 1) {
      client.send(data);
    }
  }
}

wss.on("connection", (socket) => {
  socket.send(JSON.stringify({
    type: "bootstrap",
    devices: broker.getDevices(),
    logs: broker.getLogs()
  }));
});

broker.on("device-update", (device) => {
  broadcast({
    type: "device-update",
    device
  });
});

broker.on("log", (logEntry) => {
  broadcast({
    type: "log",
    log: logEntry
  });
});

broker.connect();
