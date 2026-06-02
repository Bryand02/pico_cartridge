const fs = require("fs");
const path = require("path");

const dataDir = path.join(__dirname, "data");
const projectsFile = path.join(dataDir, "projects.json");
const devicesFile = path.join(dataDir, "devices.json");

function ensureDir() {
  if (!fs.existsSync(dataDir)) {
    fs.mkdirSync(dataDir, { recursive: true });
  }
}

function ensureFile(filePath, fallbackValue) {
  ensureDir();
  if (!fs.existsSync(filePath)) {
    fs.writeFileSync(filePath, JSON.stringify(fallbackValue, null, 2), "utf8");
  }
}

function readJson(filePath, fallbackValue) {
  ensureFile(filePath, fallbackValue);
  try {
    return JSON.parse(fs.readFileSync(filePath, "utf8"));
  } catch (error) {
    return fallbackValue;
  }
}

function writeJson(filePath, value) {
  ensureFile(filePath, []);
  fs.writeFileSync(filePath, JSON.stringify(value, null, 2), "utf8");
}

function listProjects() {
  return readJson(projectsFile, []);
}

function saveProject(project) {
  const projects = listProjects();
  const timestamp = new Date().toISOString();
  const existingIndex = projects.findIndex((item) => item.id === project.id);

  const record = {
    id: project.id || `project-${Date.now()}`,
    name: project.name || "Untitled Project",
    code: project.code || "",
    cartridgeProgram: project.cartridgeProgram || "generic",
    updatedAt: timestamp,
    createdAt: existingIndex >= 0 ? projects[existingIndex].createdAt : timestamp
  };

  if (existingIndex >= 0) {
    projects[existingIndex] = record;
  } else {
    projects.unshift(record);
  }

  writeJson(projectsFile, projects);
  return record;
}

function listDevices() {
  return readJson(devicesFile, []);
}

function upsertDevice(device) {
  const devices = listDevices();
  const existingIndex = devices.findIndex((item) => item.deviceId === device.deviceId);
  const record = {
    deviceId: device.deviceId,
    status: device.status || "offline",
    cartridgeProgram: device.cartridgeProgram || "generic",
    ip: device.ip || "",
    firmwareVersion: device.firmwareVersion || "",
    lastSeen: device.lastSeen || new Date().toISOString(),
    telemetry: device.telemetry || {},
    tokenHint: device.tokenHint || ""
  };

  if (existingIndex >= 0) {
    devices[existingIndex] = { ...devices[existingIndex], ...record };
  } else {
    devices.unshift(record);
  }

  writeJson(devicesFile, devices);
  return record;
}

module.exports = {
  listProjects,
  saveProject,
  listDevices,
  upsertDevice
};
