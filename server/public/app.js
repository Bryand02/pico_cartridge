const translations = {
  es: {
    heroEyebrow: "Plataforma modular",
    heroCopy: "Dashboard base para diferentes experiencias. PICO-CUT solo aparece cuando lo eliges como modulo activo.",
    languageLabel: "Idioma",
    programSelectLabel: "Modulo activo",
    activeProgramLabel: "Programa",
    devicesTitle: "Dispositivos",
    refreshBtn: "Actualizar",
    statusTitle: "Estado",
    statusDevice: "Dispositivo",
    statusState: "Estado",
    statusProgram: "Programa",
    statusIp: "IP",
    statusLastSeen: "Ultima senal",
    genericTitle: "Modulo generico",
    genericCopy: "Selecciona un modulo para cargar su interfaz especializada. Pico Cartridge no debe forzar una sola experiencia.",
    genericCardTitle: "Base versatil",
    genericCardCopy: "Este espacio queda libre para el modulo que elijas. Si seleccionas PICO-CUT, aparecera aqui la web embebida de la Pico W.",
    picoCutTitle: "PICO-CUT embebido",
    picoCutCopy: "La interfaz de control corre dentro de la Pico W y aqui la mostramos para mover motores, cortar y verificar limites.",
    embedUrlPlaceholder: "http://192.168.x.x/",
    loadEmbedBtn: "Cargar",
    openEmbedBtn: "Abrir aparte",
    embedEmptyTitle: "Esperando una Pico W con PICO-CUT",
    embedEmptyCopy: "Cuando haya una IP disponible, cargaremos aqui la web local servida por la propia Pico.",
    consoleTitle: "Consola / Logs",
    clearConsoleBtn: "Limpiar",
    noDevices: "No hay dispositivos reportando todavia.",
    noSelectedDevice: "Sin seleccionar",
    selectUrlAlert: "Escribe o selecciona una URL valida para la Pico."
  },
  en: {
    heroEyebrow: "Modular platform",
    heroCopy: "Base dashboard for different experiences. PICO-CUT only appears when you choose it as the active module.",
    languageLabel: "Language",
    programSelectLabel: "Active module",
    activeProgramLabel: "Program",
    devicesTitle: "Devices",
    refreshBtn: "Refresh",
    statusTitle: "Status",
    statusDevice: "Device",
    statusState: "State",
    statusProgram: "Program",
    statusIp: "IP",
    statusLastSeen: "Last seen",
    genericTitle: "Generic module",
    genericCopy: "Select a module to load its specialized interface. Pico Cartridge should not force a single experience.",
    genericCardTitle: "Versatile base",
    genericCardCopy: "This space stays free for the module you choose. If you select PICO-CUT, the Pico W embedded web app will appear here.",
    picoCutTitle: "Embedded PICO-CUT",
    picoCutCopy: "The control interface runs on the Pico W itself and we show it here to move motors, cut and verify limits.",
    embedUrlPlaceholder: "http://192.168.x.x/",
    loadEmbedBtn: "Load",
    openEmbedBtn: "Open separately",
    embedEmptyTitle: "Waiting for a Pico W with PICO-CUT",
    embedEmptyCopy: "When an IP is available, we will load the local web app served by the Pico here.",
    consoleTitle: "Console / Logs",
    clearConsoleBtn: "Clear",
    noDevices: "No devices are reporting yet.",
    noSelectedDevice: "None selected",
    selectUrlAlert: "Enter or select a valid Pico URL."
  }
};

const state = {
  devices: [],
  selectedDeviceId: "",
  logs: [],
  language: localStorage.getItem("pico_cartridge_lang") || "es",
  selectedProgram: localStorage.getItem("pico_cartridge_program") || "generic"
};

const els = {
  languageSelect: document.getElementById("languageSelect"),
  programSelect: document.getElementById("programSelect"),
  deviceList: document.getElementById("deviceList"),
  activeProgram: document.getElementById("activeProgram"),
  consoleLog: document.getElementById("consoleLog"),
  statusDeviceId: document.getElementById("statusDeviceId"),
  statusState: document.getElementById("statusState"),
  statusProgram: document.getElementById("statusProgram"),
  statusIp: document.getElementById("statusIp"),
  statusLastSeen: document.getElementById("statusLastSeen"),
  clearConsoleBtn: document.getElementById("clearConsoleBtn"),
  refreshDevicesBtn: document.getElementById("refreshDevicesBtn"),
  embedUrlInput: document.getElementById("embedUrlInput"),
  loadEmbedBtn: document.getElementById("loadEmbedBtn"),
  openEmbedBtn: document.getElementById("openEmbedBtn"),
  picoCutFrame: document.getElementById("picoCutFrame"),
  embedEmptyState: document.getElementById("embedEmptyState"),
  genericPanel: document.getElementById("genericPanel"),
  picoCutPanel: document.getElementById("picoCutPanel"),
  moduleTitle: document.getElementById("moduleTitle"),
  moduleCopy: document.getElementById("moduleCopy")
};

function t(key) {
  return (translations[state.language] && translations[state.language][key]) || key;
}

function normalizedPicoUrl(ipOrUrl) {
  const value = (ipOrUrl || "").trim();
  if (!value) {
    return "";
  }
  if (value.startsWith("http://") || value.startsWith("https://")) {
    return value.endsWith("/") ? value : `${value}/`;
  }
  return `http://${value}/`;
}

function getSelectedDevice() {
  return state.devices.find((item) => item.deviceId === state.selectedDeviceId) || null;
}

function dotColorForStatus(status) {
  switch ((status || "").toLowerCase()) {
    case "running": return "#67ffab";
    case "idle": return "#6adfff";
    case "error": return "#ff6675";
    case "stopped": return "#ffd25e";
    default: return "#8ea499";
  }
}

function updateModuleView() {
  const isPicoCut = state.selectedProgram === "pico-cut";
  els.activeProgram.textContent = state.selectedProgram;
  els.genericPanel.classList.toggle("hidden", isPicoCut);
  els.picoCutPanel.classList.toggle("hidden", !isPicoCut);

  if (isPicoCut) {
    els.moduleTitle.textContent = t("picoCutTitle");
    els.moduleCopy.textContent = t("picoCutCopy");
    autoLoadEmbeddedUrl();
  } else {
    els.moduleTitle.textContent = t("genericTitle");
    els.moduleCopy.textContent = t("genericCopy");
  }
}

function applyTranslations() {
  document.documentElement.lang = state.language;
  els.languageSelect.value = state.language;
  els.programSelect.value = state.selectedProgram;
  document.querySelectorAll("[data-i18n]").forEach((node) => {
    node.textContent = t(node.dataset.i18n);
  });
  document.querySelectorAll("[data-i18n-placeholder]").forEach((node) => {
    node.placeholder = t(node.dataset.i18nPlaceholder);
  });
  renderDevices();
  renderStatusCard();
  updateModuleView();
}

function renderDevices() {
  els.deviceList.innerHTML = "";
  const template = document.getElementById("deviceItemTemplate");

  if (state.devices.length === 0) {
    els.deviceList.innerHTML = `<div class="device-meta">${t("noDevices")}</div>`;
    return;
  }

  for (const device of state.devices) {
    const fragment = template.content.cloneNode(true);
    const button = fragment.querySelector(".device-item");
    const dot = fragment.querySelector(".device-dot");
    const id = fragment.querySelector(".device-id");
    const meta = fragment.querySelector(".device-meta");

    id.textContent = device.deviceId;
    meta.textContent = `${device.status || "unknown"} · ${device.cartridgeProgram || "generic"}`;
    dot.style.color = dotColorForStatus(device.status);

    if (device.deviceId === state.selectedDeviceId) {
      button.classList.add("active");
    }

    button.addEventListener("click", () => {
      state.selectedDeviceId = device.deviceId;
      renderDevices();
      renderStatusCard();
      if (state.selectedProgram === "pico-cut") {
        autoLoadEmbeddedUrl();
      }
    });

    els.deviceList.appendChild(fragment);
  }
}

function renderStatusCard() {
  const device = getSelectedDevice();

  if (!device) {
    els.statusDeviceId.textContent = t("noSelectedDevice");
    els.statusState.textContent = "offline";
    els.statusProgram.textContent = "-";
    els.statusIp.textContent = "-";
    els.statusLastSeen.textContent = "-";
    return;
  }

  els.statusDeviceId.textContent = device.deviceId;
  els.statusState.textContent = device.status || "online";
  els.statusProgram.textContent = device.cartridgeProgram || "generic";
  els.statusIp.textContent = device.ip || "-";
  els.statusLastSeen.textContent = device.lastSeen || "-";
}

function renderConsole() {
  const filtered = state.selectedDeviceId
    ? state.logs.filter((item) => item.deviceId === state.selectedDeviceId)
    : state.logs;

  els.consoleLog.innerHTML = filtered.slice(-120).map((entry) => {
    return `<div class="console-entry"><strong>[${entry.deviceId}]</strong> ${entry.timestamp} - ${entry.message}</div>`;
  }).join("");

  els.consoleLog.scrollTop = els.consoleLog.scrollHeight;
}

function setEmbeddedUrl(url) {
  const normalized = normalizedPicoUrl(url);
  if (!normalized) {
    els.picoCutFrame.removeAttribute("src");
    els.embedEmptyState.style.display = "grid";
    return false;
  }
  els.embedUrlInput.value = normalized;
  els.picoCutFrame.src = normalized;
  els.embedEmptyState.style.display = "none";
  return true;
}

function autoLoadEmbeddedUrl() {
  const device = getSelectedDevice();
  if (device && device.ip) {
    setEmbeddedUrl(device.ip);
  }
}

async function request(path) {
  const response = await fetch(path, {
    headers: { "Content-Type": "application/json" }
  });
  return response.json();
}

async function loadDevices() {
  state.devices = await request("/api/devices");
  if (!state.selectedDeviceId && state.devices[0]) {
    state.selectedDeviceId = state.devices[0].deviceId;
  }
  renderDevices();
  renderStatusCard();
  if (state.selectedProgram === "pico-cut") {
    autoLoadEmbeddedUrl();
  }
}

function connectSocket() {
  const protocol = location.protocol === "https:" ? "wss" : "ws";
  const socket = new WebSocket(`${protocol}://${location.host}/ws`);

  socket.addEventListener("message", (event) => {
    const data = JSON.parse(event.data);

    if (data.type === "bootstrap") {
      state.devices = data.devices || [];
      state.logs = data.logs || [];
      if (!state.selectedDeviceId && state.devices[0]) {
        state.selectedDeviceId = state.devices[0].deviceId;
      }
      renderDevices();
      renderStatusCard();
      renderConsole();
      if (state.selectedProgram === "pico-cut") {
        autoLoadEmbeddedUrl();
      }
    }

    if (data.type === "device-update") {
      const index = state.devices.findIndex((item) => item.deviceId === data.device.deviceId);
      if (index >= 0) {
        state.devices[index] = data.device;
      } else {
        state.devices.unshift(data.device);
      }
      if (!state.selectedDeviceId) {
        state.selectedDeviceId = data.device.deviceId;
      }
      renderDevices();
      renderStatusCard();
      if (state.selectedProgram === "pico-cut") {
        autoLoadEmbeddedUrl();
      }
    }

    if (data.type === "log") {
      state.logs.push(data.log);
      state.logs = state.logs.slice(-200);
      renderConsole();
    }
  });
}

els.refreshDevicesBtn.addEventListener("click", loadDevices);
els.clearConsoleBtn.addEventListener("click", () => {
  state.logs = [];
  renderConsole();
});
els.languageSelect.addEventListener("change", () => {
  state.language = els.languageSelect.value;
  localStorage.setItem("pico_cartridge_lang", state.language);
  applyTranslations();
});
els.programSelect.addEventListener("change", () => {
  state.selectedProgram = els.programSelect.value;
  localStorage.setItem("pico_cartridge_program", state.selectedProgram);
  updateModuleView();
});
els.loadEmbedBtn.addEventListener("click", () => {
  if (!setEmbeddedUrl(els.embedUrlInput.value)) {
    alert(t("selectUrlAlert"));
  }
});
els.openEmbedBtn.addEventListener("click", () => {
  const normalized = normalizedPicoUrl(els.embedUrlInput.value || (getSelectedDevice() && getSelectedDevice().ip) || "");
  if (!normalized) {
    alert(t("selectUrlAlert"));
    return;
  }
  window.open(normalized, "_blank", "noopener");
});

applyTranslations();
connectSocket();
loadDevices();
