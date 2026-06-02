const express = require("express");
const broker = require("../mqtt");

const router = express.Router();

router.get("/", (_req, res) => {
  res.json(broker.getDevices());
});

router.post("/:id/send-code", (req, res) => {
  const deviceId = req.params.id;
  const filename = req.body.filename || "user_code.py";
  const code = req.body.code || "";
  const autoRun = Boolean(req.body.autoRun);
  const cartridgeProgram = req.body.cartridgeProgram || "generic";

  broker.publishCode(deviceId, filename, code, {
    autoRun,
    cartridgeProgram
  });

  res.json({
    ok: true,
    message: `Código enviado a ${deviceId}`
  });
});

router.post("/:id/run", (req, res) => {
  broker.publishCommand(req.params.id, "run");
  res.json({ ok: true, message: "Comando run enviado" });
});

router.post("/:id/stop", (req, res) => {
  broker.publishCommand(req.params.id, "stop");
  res.json({ ok: true, message: "Comando stop enviado" });
});

router.post("/:id/reboot", (req, res) => {
  broker.publishCommand(req.params.id, "reboot");
  res.json({ ok: true, message: "Comando reboot enviado" });
});

router.post("/:id/clear-user-code", (req, res) => {
  broker.publishCommand(req.params.id, "clear_user_code");
  res.json({ ok: true, message: "Solicitud de borrado enviada" });
});

router.post("/:id/pins/write", (req, res) => {
  broker.publishCommand(req.params.id, "write_pin", {
    pin: req.body.pin,
    value: Number(req.body.value) ? 1 : 0
  });
  res.json({ ok: true, message: "Comando de pin enviado" });
});

router.post("/:id/pins/write-all", (req, res) => {
  broker.publishCommand(req.params.id, "write_all_pins", {
    value: Number(req.body.value) ? 1 : 0
  });
  res.json({ ok: true, message: "Comando global de pines enviado" });
});

module.exports = router;
