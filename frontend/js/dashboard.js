const API_BASE = window.location.origin.includes("5500")
  ? "http://127.0.0.1:8000"
  : "";

const map = L.map("outbreak-map", { scrollWheelZoom: true }).setView([-1.2864, 36.8172], 11);

L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
  attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>',
  maxZoom: 18,
}).addTo(map);

const markerLayer = L.layerGroup().addTo(map);
let fieldsCache = [];

function severityClass(severity) {
  return `severity-${severity || "low"}`;
}

function createOutbreakIcon(severity) {
  return L.divIcon({
    className: "",
    html: `<span class="outbreak-marker ${severityClass(severity)}" aria-hidden="true"></span>`,
    iconSize: [18, 18],
    iconAnchor: [9, 9],
  });
}

async function fetchJson(path, options = {}) {
  const response = await fetch(`${API_BASE}${path}`, options);
  if (!response.ok) {
    const detail = await response.text();
    throw new Error(detail || `Request failed: ${response.status}`);
  }
  return response.json();
}

function renderTrends(trends) {
  const list = document.getElementById("trend-list");
  list.innerHTML = "";

  if (!trends.disease_breakdown.length) {
    list.innerHTML = "<li>No outbreaks in current map bounds.</li>";
    return;
  }

  trends.disease_breakdown.forEach((item) => {
    const li = document.createElement("li");
    li.innerHTML = `
      <strong>${item.disease}</strong>
      <span>${item.count} cases · ${Math.round(item.avg_confidence * 100)}% avg confidence</span>
    `;
    list.appendChild(li);
  });

  document.getElementById("stat-outbreaks").textContent = String(trends.total_outbreaks);
  document.getElementById("stat-threat").textContent = trends.disease_breakdown[0].disease;
}

function renderOutbreaks(outbreaks) {
  markerLayer.clearLayers();

  outbreaks.forEach((outbreak) => {
    const [lng, lat] = outbreak.location.coordinates;
    const marker = L.marker([lat, lng], {
      icon: createOutbreakIcon(outbreak.severity),
      title: `${outbreak.disease} outbreak`,
    });

    marker.bindPopup(`
      <strong>${outbreak.disease}</strong><br>
      Field: ${outbreak.field_name || "Unknown"}<br>
      Severity: ${outbreak.severity}<br>
      Confidence: ${Math.round(outbreak.confidence * 100)}%
    `);

    markerLayer.addLayer(marker);
  });
}

async function refreshMapData() {
  const bounds = map.getBounds();
  const params = new URLSearchParams({
    west: bounds.getWest(),
    south: bounds.getSouth(),
    east: bounds.getEast(),
    north: bounds.getNorth(),
  });

  const [outbreaks, trends] = await Promise.all([
    fetchJson(`/api/outbreaks?${params.toString()}`),
    fetchJson(`/api/trends/regional?${params.toString()}`),
  ]);

  renderOutbreaks(outbreaks);
  renderTrends(trends);
}

async function loadFields() {
  fieldsCache = await fetchJson("/api/fields");
  document.getElementById("stat-fields").textContent = String(fieldsCache.length);

  const select = document.getElementById("disease-field");
  fieldsCache.forEach((field) => {
    const option = document.createElement("option");
    option.value = field.id;
    option.textContent = `${field.name} (${field.crop_type})`;
    select.appendChild(option);
  });
}

async function bootstrap() {
  try {
    await loadFields();
    await refreshMapData();
  } catch (error) {
    document.getElementById("stat-outbreaks").textContent = "Offline";
    document.getElementById("trend-list").innerHTML =
      `<li>Unable to reach API. Start backend at http://127.0.0.1:8000</li>`;
    console.error(error);
  }
}

map.on("moveend", () => {
  refreshMapData().catch(console.error);
});

document.getElementById("disease-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const output = document.getElementById("disease-result");
  output.textContent = "Analyzing leaf image with MobileNet...";

  const formData = new FormData(event.target);
  const fieldId = formData.get("field_id");
  if (!fieldId) {
    formData.delete("field_id");
  }

  try {
    const result = await fetchJson("/api/analyze/disease", {
      method: "POST",
      body: formData,
    });

    const { prediction } = result;
    output.textContent =
      `Diagnosis: ${prediction.disease}\n` +
      `Confidence: ${Math.round(prediction.confidence * 100)}%\n` +
      `Infected: ${prediction.is_infected ? "Yes" : "No"}\n` +
      (result.outbreak_id ? "Outbreak logged to map." : "No outbreak logged.");

    await refreshMapData();
  } catch (error) {
    output.textContent = `Analysis failed: ${error.message}`;
  }
});

document.getElementById("moisture-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const output = document.getElementById("moisture-result");
  output.textContent = "Running sequential regression model...";

  const form = event.target;
  const payload = {
    temperature_c: Number(form.temperature_c.value),
    humidity_pct: Number(form.humidity_pct.value),
    wind_speed_ms: Number(form.wind_speed_ms.value),
    solar_radiation_wm2: Number(form.solar_radiation_wm2.value),
    soil_depth_cm: Number(form.soil_depth_cm.value),
    days_since_rain: Number(form.days_since_rain.value),
  };

  try {
    const result = await fetchJson("/api/analyze/moisture", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });

    const { prediction } = result;
    output.textContent =
      `Evaporation: ${prediction.evaporation_mm_day} mm/day\n` +
      `Risk: ${prediction.risk_level}\n` +
      `${prediction.advisory}`;

    document.getElementById("stat-moisture").textContent = prediction.risk_level;
  } catch (error) {
    output.textContent = `Prediction failed: ${error.message}`;
  }
});

bootstrap();
