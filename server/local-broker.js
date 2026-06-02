const net = require("net");
const aedes = require("aedes");

function startLocalBroker() {
  const broker = aedes();
  const port = Number(process.env.MQTT_PORT || 1883);
  const server = net.createServer(broker.handle);

  server.listen(port, () => {
    console.log(`[broker] MQTT local escuchando en mqtt://127.0.0.1:${port}`);
  });

  broker.on("client", (client) => {
    console.log(`[broker] cliente conectado: ${client ? client.id : "unknown"}`);
  });

  broker.on("clientDisconnect", (client) => {
    console.log(`[broker] cliente desconectado: ${client ? client.id : "unknown"}`);
  });

  broker.on("publish", (packet, client) => {
    if (!client || !packet || !packet.topic) {
      return;
    }
    console.log(`[broker] ${client.id} -> ${packet.topic}`);
  });

  return { broker, server, port };
}

module.exports = {
  startLocalBroker
};
