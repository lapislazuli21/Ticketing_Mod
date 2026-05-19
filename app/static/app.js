/* ==========================================
   TICKETINGMOD FRONTEND CONTROLLER
   Synthesized Audio & High-Fidelity Emulation
   ========================================== */

// Global Variables
let checklist = [];
let serverUrl = window.location.origin;

// Initialize on page load
document.addEventListener("DOMContentLoaded", () => {
    initClock();
    initEventListeners();
    fetchSystemStatus();
    renderChecklist();
});

// --- 1. SYSTEM CLOCK & TIME ---
function initClock() {
    const timeEl = document.getElementById("system-time");
    setInterval(() => {
        const now = new Date();
        timeEl.textContent = now.toTimeString().split(" ")[0];
    }, 1000);
}

// --- 2. THE WEB AUDIO SYNTHESIZER ---
/**
 * Emulates physical thermal printer sounds (motor whirr + printhead sizzle)
 * entirely synthesized in the browser via Web Audio API.
 */
function playPrinterSound() {
    try {
        const audioCtx = new (window.AudioContext || window.webkitAudioContext)();
        
        // A. Motor Friction Noise
        const bufferSize = audioCtx.sampleRate * 1.6; // 1.6 seconds duration
        const buffer = audioCtx.createBuffer(1, bufferSize, audioCtx.sampleRate);
        const data = buffer.getChannelData(0);
        
        // Fill buffer with random noise
        for (let i = 0; i < bufferSize; i++) {
            data[i] = Math.random() * 2 - 1;
        }
        
        const noiseNode = audioCtx.createBufferSource();
        noiseNode.buffer = buffer;
        
        // Muffle the noise via Bandpass filter to make it sound mechanical
        const filter = audioCtx.createBiquadFilter();
        filter.type = 'bandpass';
        filter.frequency.value = 450;
        filter.Q.value = 2.5;
        
        const noiseGain = audioCtx.createGain();
        noiseGain.gain.setValueAtTime(0.09, audioCtx.currentTime);
        noiseGain.gain.exponentialRampToValueAtTime(0.001, audioCtx.currentTime + 1.6);
        
        noiseNode.connect(filter);
        filter.connect(noiseGain);
        noiseGain.connect(audioCtx.destination);
        
        // B. Printhead Thermal squeak (modulated frequency)
        const osc = audioCtx.createOscillator();
        const oscGain = audioCtx.createGain();
        
        osc.type = 'triangle';
        osc.frequency.setValueAtTime(140, audioCtx.currentTime);
        
        // Simulate printing different density rows of text by fluctuating frequency
        for (let t = 0; t < 1.6; t += 0.08) {
            const freq = 120 + Math.random() * 90;
            osc.frequency.setValueAtTime(freq, audioCtx.currentTime + t);
        }
        
        oscGain.gain.setValueAtTime(0.04, audioCtx.currentTime);
        oscGain.gain.exponentialRampToValueAtTime(0.001, audioCtx.currentTime + 1.5);
        
        osc.connect(oscGain);
        oscGain.connect(audioCtx.destination);
        
        // C. Standard click at start and tear at end
        playClickSound(audioCtx);
        
        noiseNode.start();
        osc.start();
        
        noiseNode.stop(audioCtx.currentTime + 1.6);
        osc.stop(audioCtx.currentTime + 1.6);
    } catch (e) {
        console.log("Synthesized print audio bypassed:", e);
    }
}

function playClickSound(ctx) {
    if (!ctx) return;
    const osc = ctx.createOscillator();
    const gain = ctx.createGain();
    osc.type = 'sine';
    osc.frequency.setValueAtTime(800, ctx.currentTime);
    gain.gain.setValueAtTime(0.02, ctx.currentTime);
    gain.gain.exponentialRampToValueAtTime(0.001, ctx.currentTime + 0.05);
    osc.connect(gain);
    gain.connect(ctx.destination);
    osc.start();
    osc.stop(ctx.currentTime + 0.05);
}

function playTearSound() {
    try {
        const audioCtx = new (window.AudioContext || window.webkitAudioContext)();
        const bufferSize = audioCtx.sampleRate * 0.3; // 300ms rip sound
        const buffer = audioCtx.createBuffer(1, bufferSize, audioCtx.sampleRate);
        const data = buffer.getChannelData(0);
        
        for (let i = 0; i < bufferSize; i++) {
            data[i] = Math.random() * 2 - 1;
        }
        
        const noise = audioCtx.createBufferSource();
        noise.buffer = buffer;
        
        const filter = audioCtx.createBiquadFilter();
        filter.type = 'highpass';
        filter.frequency.value = 1500;
        
        const gain = audioCtx.createGain();
        gain.gain.setValueAtTime(0.05, audioCtx.currentTime);
        gain.gain.exponentialRampToValueAtTime(0.001, audioCtx.currentTime + 0.3);
        
        noise.connect(filter);
        filter.connect(gain);
        gain.connect(audioCtx.destination);
        
        noise.start();
        noise.stop(audioCtx.currentTime + 0.3);
    } catch(e) {}
}

// --- 3. DYNAMIC CHECKLIST BUILDER ---
function renderChecklist() {
    const container = document.getElementById("checklist-items-container");
    container.innerHTML = "";
    
    checklist.forEach((item, index) => {
        const row = document.createElement("div");
        row.className = `checklist-item-row ${item.checked ? 'checked' : ''}`;
        
        const checkbox = document.createElement("input");
        checkbox.type = "checkbox";
        checkbox.checked = item.checked;
        checkbox.addEventListener("change", () => {
            checklist[index].checked = checkbox.checked;
            row.classList.toggle("checked", checkbox.checked);
        });
        
        const textSpan = document.createElement("span");
        textSpan.textContent = item.text;
        
        const deleteBtn = document.createElement("button");
        deleteBtn.type = "button";
        deleteBtn.className = "delete-item-btn";
        deleteBtn.innerHTML = "&times;";
        deleteBtn.addEventListener("click", () => {
            checklist.splice(index, 1);
            renderChecklist();
        });
        
        row.appendChild(checkbox);
        row.appendChild(textSpan);
        row.appendChild(deleteBtn);
        container.appendChild(row);
    });
}

// --- 4. FORM AND INTERACTIVITY ---
function initEventListeners() {
    // Driver Selection Toggle
    const driverSelect = document.getElementById("driver-select");
    driverSelect.addEventListener("change", () => {
        const val = driverSelect.value;
        document.getElementById("params-mock").classList.add("hidden");
        document.getElementById("params-serial").classList.add("hidden");
        document.getElementById("params-win32").classList.add("hidden");
        document.getElementById("params-ble").classList.add("hidden");
        
        if (val === "mock") {
            document.getElementById("params-mock").classList.remove("hidden");
        } else if (val === "serial") {
            document.getElementById("params-serial").classList.remove("hidden");
        } else if (val === "win32") {
            document.getElementById("params-win32").classList.remove("hidden");
        } else if (val === "ble") {
            document.getElementById("params-ble").classList.remove("hidden");
        }
    });

    // Save configuration click
    document.getElementById("save-config-btn").addEventListener("click", updateHardwareConfig);

    // Add Checklist Item on click / enter
    const newItemInput = document.getElementById("new-item-text");
    const addItemBtn = document.getElementById("add-item-btn");
    
    const triggerAddItem = () => {
        const val = newItemInput.value.trim();
        if (val) {
            checklist.push({ text: val, checked: false });
            newItemInput.value = "";
            renderChecklist();
            newItemInput.focus();
        }
    };
    
    addItemBtn.addEventListener("click", triggerAddItem);
    newItemInput.addEventListener("keydown", (e) => {
        if (e.key === "Enter") {
            e.preventDefault();
            triggerAddItem();
        }
    });

    // Form Submission (Printing)
    document.getElementById("ticket-form").addEventListener("submit", triggerPrintJob);

    // Tear/Rip Paper
    document.getElementById("rip-paper-btn").addEventListener("click", tearPaper);

    // Clear Mock Queue
    document.getElementById("clear-queue-btn").addEventListener("click", clearQueue);
}

// --- 5. SERVER COMMUNICATIONS (API CALLS) ---

async function fetchSystemStatus() {
    try {
        const res = await fetch(`${serverUrl}/api/status`);
        if (!res.ok) throw new Error("API status request failed.");
        
        const data = await res.json();
        
        // Update API status footers
        const nodeStatus = document.getElementById("server-api-status");
        nodeStatus.textContent = "ONLINE";
        nodeStatus.className = "status-online";
        
        // Connection Light
        const light = document.getElementById("status-light");
        const statusText = document.getElementById("status-text");
        const statusDetails = document.getElementById("status-details");
        const ledStatus = document.getElementById("printer-led-status");
        
        if (data.printer_connected) {
            light.className = "indicator-light online";
            statusText.textContent = `STATUS: ONLINE (${data.active_driver.toUpperCase()})`;
            ledStatus.className = "led status active";
        } else {
            light.className = "indicator-light offline";
            statusText.textContent = `STATUS: OFFLINE (${data.active_driver.toUpperCase()})`;
            ledStatus.className = "led status error";
        }
        
        // Details Box
        statusDetails.textContent = JSON.stringify(data.driver_info, null, 2);
        
        // Pull latest config to update UI inputs
        const configRes = await fetch(`${serverUrl}/api/config`);
        const config = await configRes.json();
        
        document.getElementById("driver-select").value = config.driver;
        document.getElementById("driver-select").dispatchEvent(new Event("change"));
        
        // Populate all inputs from config so they have values when dropdown is changed
        if (config.filepath) document.getElementById("mock-file").value = config.filepath;
        if (config.port) document.getElementById("serial-port").value = config.port;
        if (config.baudrate) document.getElementById("serial-baud").value = config.baudrate;
        if (config.printer_name) {
            document.getElementById("spooler-name").value = config.printer_name;
            document.getElementById("ble-name").value = config.printer_name;
        }
        if (config.mac_address !== undefined) {
            document.getElementById("ble-mac").value = config.mac_address;
        }
        
        // Proactively pull any current mock receipts to show in virtual printer
        fetchMockSpool();
        
    } catch (err) {
        console.error("System connection check failed:", err);
        const nodeStatus = document.getElementById("server-api-status");
        nodeStatus.textContent = "OFFLINE";
        nodeStatus.className = "status-offline";
        
        document.getElementById("status-light").className = "indicator-light offline";
        document.getElementById("status-text").textContent = "STATUS: SERVER DISCONNECTED";
        document.getElementById("status-details").textContent = "FastAPI server has not been started, or is blocked.\nRun 'python -m uvicorn app.main:app --reload' in the workspace.";
        document.getElementById("printer-led-status").className = "led status error";
    }
}

async function updateHardwareConfig() {
    const saveBtn = document.getElementById("save-config-btn");
    saveBtn.disabled = true;
    saveBtn.textContent = "Connecting...";
    
    const driver = document.getElementById("driver-select").value;
    const payload = { driver };
    
    if (driver === "mock") {
        payload.filepath = document.getElementById("mock-file").value;
    } else if (driver === "serial") {
        payload.port = document.getElementById("serial-port").value;
        payload.baudrate = parseInt(document.getElementById("serial-baud").value);
    } else if (driver === "win32") {
        payload.printer_name = document.getElementById("spooler-name").value;
    } else if (driver === "ble") {
        payload.printer_name = document.getElementById("ble-name").value;
        payload.mac_address = document.getElementById("ble-mac").value;
    }
    
    try {
        const res = await fetch(`${serverUrl}/api/config`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(payload)
        });
        
        const data = await res.json();
        
        if (res.ok) {
            alert(`Successfully switched hardware driver to: ${driver.toUpperCase()}`);
        } else {
            alert(`Error: ${data.detail || "Failed to establish printer channel."}`);
        }
    } catch (err) {
        alert(`Network Error: ${err.message}`);
    } finally {
        saveBtn.disabled = false;
        saveBtn.textContent = "Apply Hardware Settings";
        fetchSystemStatus();
    }
}

async function triggerPrintJob() {
    const printBtn = document.getElementById("print-ticket-btn");
    const spinner = document.getElementById("print-spinner");
    
    // Toggle active printing state
    printBtn.disabled = true;
    spinner.classList.remove("hidden");
    
    // Printer physical flashing feedback
    const ledStatus = document.getElementById("printer-led-status");
    const originalLedClass = ledStatus.className;
    ledStatus.className = "led status active"; // blink animation
    
    // Construct Shorthand Task payload
    const title = document.getElementById("ticket-title").value;
    const assignee = document.getElementById("ticket-assignee").value;
    const priority = document.querySelector('input[name="priority"]:checked').value;
    const description = document.getElementById("ticket-desc").value;
    const qr_code = document.getElementById("ticket-qr").value || null;
    
    const payload = {
        title,
        priority,
        assignee,
        description,
        checklist,
        qr_code
    };
    
    try {
        // Play physical printing sounds dynamically synthesized in browser
        playPrinterSound();
        
        const res = await fetch(`${serverUrl}/api/print/task`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(payload)
        });
        
        const data = await res.json();
        
        if (res.ok) {
            // Success! Clear manual inputs
            document.getElementById("ticket-title").value = "";
            document.getElementById("ticket-assignee").value = "";
            document.getElementById("ticket-desc").value = "";
            document.getElementById("ticket-qr").value = "";
            document.getElementById("prio-normal").checked = true;
            checklist = [];
            renderChecklist();
            
            // Allow printing animation physical time
            setTimeout(() => {
                fetchMockSpool();
            }, 500);
        } else {
            alert(`Printing Error: ${data.detail || "Hardware did not respond."}`);
            ledStatus.className = "led status error";
        }
    } catch (err) {
        alert(`Failed to send job: ${err.message}`);
        ledStatus.className = "led status error";
    } finally {
        setTimeout(() => {
            printBtn.disabled = false;
            spinner.classList.add("hidden");
            // restore status checks
            fetchSystemStatus();
        }, 1600);
    }
}

async function fetchMockSpool() {
    try {
        const res = await fetch(`${serverUrl}/api/mock/queue`);
        const data = await res.json();
        
        if (data.queue && data.queue.length > 0) {
            const lastReceipt = data.queue[data.queue.length - 1];
            displayEmulatedPaper(lastReceipt);
        }
    } catch (e) {
        console.error("Failed to read virtual paper spool:", e);
    }
}

function displayEmulatedPaper(asciiReceipt) {
    const container = document.getElementById("paper-container");
    
    // Clear old visual messages
    container.innerHTML = "";
    
    // Create actual high fidelity receipt
    const paper = document.createElement("pre");
    paper.className = "thermal-paper";
    paper.id = "active-receipt";
    paper.textContent = asciiReceipt;
    
    container.appendChild(paper);
}

// --- 6. HARDWARE INTERACTIONS ---

function tearPaper() {
    const receipt = document.getElementById("active-receipt");
    if (!receipt) return;
    
    // Play rip audio
    playTearSound();
    
    // Apply tear physics rotation
    receipt.classList.add("ripped");
    
    // Remove from virtual feed mouth after drop physics finishes
    setTimeout(() => {
        receipt.remove();
        
        // Show default message
        const container = document.getElementById("paper-container");
        container.innerHTML = `
            <div class="empty-printer-msg" id="empty-msg">
                <div class="empty-icon">📭</div>
                <p>Printer Ready</p>
                <span class="sub">Tickets will feed here once printed</span>
            </div>
        `;
    }, 450);
}

async function clearQueue() {
    try {
        const res = await fetch(`${serverUrl}/api/mock/clear`, { method: "POST" });
        if (res.ok) {
            const container = document.getElementById("paper-container");
            container.innerHTML = `
                <div class="empty-printer-msg" id="empty-msg">
                    <div class="empty-icon">📭</div>
                    <p>Spool Spindle Cleared</p>
                    <span class="sub">Mock history reset</span>
                </div>
            `;
            alert("Spool queue history flushed successfully.");
        }
    } catch(e) {
        alert("Failed to reset spool spindle.");
    }
}
