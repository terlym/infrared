const tvSlots = ["电源", "音量+", "音量-", "频道+", "频道-", "菜单", "确认"];
const rodSlots = ["上升", "下降", "停止"];

let currentCaptured = null;
let devices = [];
let commands = [];
let learnPollTimer = null;

const deviceList = document.getElementById("deviceList");
const deviceCountBadge = document.getElementById("deviceCountBadge");
const learnStatusBadge = document.getElementById("learnStatusBadge");
const learnResult = document.getElementById("learnResult");
const saveCommandForm = document.getElementById("saveCommandForm");
const learnDeviceId = document.getElementById("learnDeviceId");
const controlDeviceId = document.getElementById("controlDeviceId");
const commandList = document.getElementById("commandList");
const logList = document.getElementById("logList");

function setLearnStatus(text) {
  learnStatusBadge.textContent = text;
}

async function api(path, options = {}) {
  const response = await fetch(path, {
    headers: { "Content-Type": "application/json", ...(options.headers || {}) },
    ...options,
  });
  const payload = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(payload.detail || "请求失败");
  return payload;
}

function renderDevices() {
  deviceCountBadge.textContent = `${devices.length} 台`;
  deviceList.innerHTML = devices.length
    ? devices.map((item) => `
        <div class="status-chip">
          <strong>${item.name}</strong>
          <div class="mono">${item.device_id}</div>
          <div>状态：${item.status} / RSSI：${item.last_rssi ?? "--"}</div>
          <div>最后心跳：${item.last_seen ?? "--"}</div>
        </div>`).join("")
    : `<div class="status-chip empty">暂无设备。先让 ESP 上线并连接到 MQTT。</div>`;

  const options = devices.map((item) => `<option value="${item.device_id}">${item.name} (${item.device_id})</option>`).join("");
  learnDeviceId.innerHTML = options;
  controlDeviceId.innerHTML = options;
}

function renderButtons(targetId, titles, deviceType) {
  const root = document.getElementById(targetId);
  root.innerHTML = titles.map((title) => {
    const command = commands.find((item) => item.device_type === deviceType && (item.name === title || item.slot_key === title));
    return `<button class="command-btn" data-command-id="${command ? command.id : ""}" data-title="${title}">${title}</button>`;
  }).join("");
}

function renderCommands() {
  commandList.innerHTML = commands.length
    ? commands.map((item) => `
        <div class="command-chip">
          <strong>${item.name}</strong>
          <div>${item.device_type} · ${item.protocol.toUpperCase()} · repeat=${item.repeat_count}</div>
          <div>${item.protocol === "nec" ? `地址 0x${Number(item.nec_address).toString(16).toUpperCase()} / 命令 0x${Number(item.nec_command).toString(16).toUpperCase()}` : ""}</div>
          <div>${item.summary}</div>
          <button class="secondary-btn" data-command-id="${item.id}">执行</button>
        </div>`).join("")
    : `<div class="command-chip empty">还没有保存的指令。</div>`;

  renderButtons("tvButtons", tvSlots, "tv");
  renderButtons("rodButtons", rodSlots, "clothes_rod");
}

function renderLogs(items) {
  logList.innerHTML = items.length
    ? items.map((item) => `
        <div class="log-item">
          <strong>${item.action}</strong> · ${item.status}
          <div>${item.device_id}${item.command_id ? ` / #${item.command_id}` : ""}</div>
          <div>${item.details || "--"}</div>
          <div>${item.created_at}</div>
        </div>`).join("")
    : `<div class="log-item empty">暂无日志。</div>`;
}

function showLearned(session) {
  currentCaptured = session;
  learnResult.classList.remove("empty");
  const protocolLine = session.protocol === "nec"
    ? `<div>NEC 地址：<span class="mono">0x${Number(session.nec_address).toString(16).toUpperCase()}</span> / 命令：<span class="mono">0x${Number(session.nec_command).toString(16).toUpperCase()}</span></div>`
    : `<div>样本数：${session.sample_count}</div>`;
  learnResult.innerHTML = `
    <strong>学习成功</strong>
    <div>会话：<span class="mono">${session.session_id}</span></div>
    <div>协议：${session.protocol.toUpperCase()}</div>
    ${protocolLine}
    <div>${session.summary}</div>`;
  saveCommandForm.classList.remove("hidden");
}

async function loadDevices() {
  devices = await api("/api/devices");
  renderDevices();
}

async function loadCommands() {
  commands = await api("/api/commands");
  renderCommands();
}

async function loadLogs() {
  renderLogs(await api("/api/logs?limit=30"));
}

async function pollLearnSession(sessionId) {
  if (learnPollTimer) clearInterval(learnPollTimer);
  learnPollTimer = setInterval(async () => {
    try {
      const session = await api(`/api/learn/${sessionId}`);
      if (["captured", "named"].includes(session.status)) {
        clearInterval(learnPollTimer);
        setLearnStatus("已采集");
        showLearned(session);
        await loadLogs();
      } else if (["timeout", "invalid_signal", "device_offline"].includes(session.status)) {
        clearInterval(learnPollTimer);
        setLearnStatus(`失败: ${session.failure_reason || session.status}`);
        learnResult.textContent = `学习失败：${session.failure_reason || session.status}`;
      } else {
        setLearnStatus(session.status);
      }
    } catch (error) {
      clearInterval(learnPollTimer);
      setLearnStatus("查询失败");
      learnResult.textContent = error.message;
    }
  }, 1500);
}

document.getElementById("learnForm").addEventListener("submit", async (event) => {
  event.preventDefault();
  learnResult.textContent = "请拿原遥控器对准红外接收头并按下按键";
  saveCommandForm.classList.add("hidden");
  try {
    const result = await api("/api/learn/start", {
      method: "POST",
      body: JSON.stringify({ device_id: learnDeviceId.value, timeout_ms: Number(document.getElementById("timeoutMs").value) }),
    });
    setLearnStatus("等待设备");
    pollLearnSession(result.session_id);
  } catch (error) {
    setLearnStatus("启动失败");
    learnResult.textContent = error.message;
  }
});

saveCommandForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  if (!currentCaptured) return;
  try {
    await api("/api/commands", {
      method: "POST",
      body: JSON.stringify({
        session_id: currentCaptured.session_id,
        device_type: document.getElementById("deviceType").value,
        name: document.getElementById("commandName").value.trim(),
        slot_key: document.getElementById("slotKey").value.trim(),
        repeat_count: Number(document.getElementById("repeatCount").value),
      }),
    });
    saveCommandForm.classList.add("hidden");
    await loadCommands();
    await loadLogs();
  } catch (error) {
    learnResult.innerHTML += `<div>保存失败：${error.message}</div>`;
  }
});

document.addEventListener("click", async (event) => {
  const button = event.target.closest("[data-command-id]");
  if (!button) return;
  const commandId = Number(button.dataset.commandId);
  if (!commandId) {
    alert(`按钮“${button.dataset.title || "该命令"}”尚未学习`);
    return;
  }
  try {
    await api(`/api/commands/${commandId}/execute`, {
      method: "POST",
      body: JSON.stringify({ device_id: controlDeviceId.value, source: "web" }),
    });
    await loadLogs();
  } catch (error) {
    alert(error.message);
  }
});

document.getElementById("refreshDevicesBtn").addEventListener("click", loadDevices);
document.getElementById("refreshCommandsBtn").addEventListener("click", loadCommands);
document.getElementById("refreshLogsBtn").addEventListener("click", loadLogs);

window.addEventListener("load", async () => {
  try {
    await loadDevices();
    await loadCommands();
    await loadLogs();
  } catch (error) {
    deviceList.innerHTML = `<div class="status-chip empty">${error.message}</div>`;
  }
});
