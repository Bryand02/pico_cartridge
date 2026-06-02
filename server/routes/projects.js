const express = require("express");
const { listProjects, saveProject } = require("../database");

const router = express.Router();

router.get("/", (_req, res) => {
  res.json(listProjects());
});

router.post("/", (req, res) => {
  const project = saveProject(req.body || {});
  res.json({
    ok: true,
    project
  });
});

module.exports = router;
