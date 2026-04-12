const form = document.getElementById("predict-form");
const imageInput = document.getElementById("image-input");
const imagePreview = document.getElementById("image-preview");
const uploadEmpty = document.getElementById("upload-empty");
const loadSampleButton = document.getElementById("load-sample");
const statusBanner = document.getElementById("status-banner");
const candidateInput = document.getElementById("candidate-input");
const advancedPanel = document.getElementById("advanced-panel");

const soilTypeValue = document.getElementById("soil-type-value");
const soilTypeNote = document.getElementById("soil-type-note");
const scoreValue = document.getElementById("score-value");
const riskValue = document.getElementById("risk-value");
const confidenceValue = document.getElementById("confidence-value");
const confidenceNote = document.getElementById("confidence-note");
const placementValue = document.getElementById("placement-value");
const placementReason = document.getElementById("placement-reason");
const uncertaintyValue = document.getElementById("uncertainty-value");
const soilBars = document.getElementById("soil-bars");
const riskBars = document.getElementById("risk-bars");
const agireGrid = document.getElementById("agire-grid");

const sampleCandidates = JSON.stringify(
  [
    { label: "Grid-A3", slope: 6, elevation: 130, rainfall: 95, x: 12, y: 8 },
    { label: "Grid-B1", slope: 14, elevation: 100, rainfall: 180, x: 6, y: 3 },
    { label: "Grid-C2", slope: 9, elevation: 145, rainfall: 88, x: 18, y: 4 },
  ],
  null,
  2,
);

function setStatus(message, mode = "idle") {
  statusBanner.textContent = message;
  statusBanner.classList.remove("loading", "error");
  if (mode === "loading") statusBanner.classList.add("loading");
  if (mode === "error") statusBanner.classList.add("error");
}

function renderBars(container, probabilities = {}, type = "soil") {
  const entries = Object.entries(probabilities ?? {});
  if (!entries.length) {
    container.innerHTML = '<p class="detail-text">No probability output yet.</p>';
    return;
  }

  container.innerHTML = entries
    .map(([label, value]) => {
      const percent = Math.max(0, Math.min(100, Number(value) * 100));
      return `
        <div class="bar-row ${type === "risk" ? "risk" : ""}">
          <div class="bar-row-header">
            <span>${label}</span>
            <span>${percent.toFixed(1)}%</span>
          </div>
          <div class="bar-track">
            <div class="bar-fill" style="width:${percent}%;"></div>
          </div>
        </div>
      `;
    })
    .join("");
}

function renderAgire(agire = null) {
  if (!agire) {
    agireGrid.innerHTML = '<p class="detail-text">AGIRE score components will appear after analysis.</p>';
    return;
  }

  const labels = {
    soil_component: "Soil",
    slope_component: "Slope",
    elevation_component: "Elevation",
    rainfall_component: "Rainfall",
    risk_penalty: "Risk Penalty",
  };

  agireGrid.innerHTML = Object.entries(labels)
    .map(
      ([key, label]) => `
        <article class="agire-card">
          <h3>${label}</h3>
          <p>${agire[key] ?? "--"}</p>
        </article>
      `,
    )
    .join("");
}

function updateResults(payload) {
  soilTypeValue.textContent = payload.soil_type ?? "--";
  soilTypeNote.textContent = "Predicted from the uploaded soil texture image.";
  scoreValue.textContent =
    payload.suitability_score !== undefined ? Number(payload.suitability_score).toFixed(2) : "--";
  riskValue.textContent = payload.risk_level ?? "--";
  confidenceValue.textContent =
    payload.confidence_score !== undefined ? `${Number(payload.confidence_score).toFixed(2)}%` : "--";
  confidenceNote.textContent = "Derived from soil and risk probability concentration.";
  placementValue.textContent = payload.suggested_safe_building_location ?? "No siting recommendation returned.";
  placementReason.textContent = payload.placement_reason ?? "No placement reason returned.";
  uncertaintyValue.textContent = payload.uncertainty_note ?? "No uncertainty note returned.";

  renderBars(soilBars, payload.soil_probabilities, "soil");
  renderBars(riskBars, payload.risk_probabilities, "risk");
  renderAgire(payload.agire_breakdown);
  advancedPanel.open = true;
}

imageInput.addEventListener("change", () => {
  const [file] = imageInput.files || [];
  if (!file) {
    imagePreview.classList.add("hidden");
    uploadEmpty.classList.remove("hidden");
    imagePreview.removeAttribute("src");
    return;
  }

  const objectUrl = URL.createObjectURL(file);
  imagePreview.src = objectUrl;
  imagePreview.classList.remove("hidden");
  uploadEmpty.classList.add("hidden");
});

loadSampleButton.addEventListener("click", () => {
  candidateInput.value = sampleCandidates;
  setStatus("Example candidate locations loaded. You can edit them before running analysis.");
});

form.addEventListener("submit", async (event) => {
  event.preventDefault();

  const [file] = imageInput.files || [];
  if (!file) {
    setStatus("Please upload a soil image before running the analysis.", "error");
    return;
  }

  const formData = new FormData();
  formData.append("image", file);
  formData.append("slope", document.getElementById("slope-input").value);
  formData.append("elevation", document.getElementById("elevation-input").value);
  formData.append("rainfall", document.getElementById("rainfall-input").value);

  const candidateJson = candidateInput.value.trim();
  if (candidateJson) {
    try {
      JSON.parse(candidateJson);
      formData.append("candidate_locations", candidateJson);
    } catch {
      setStatus("Candidate locations must be valid JSON.", "error");
      return;
    }
  }

  setStatus("Running GeoBuild AI analysis...", "loading");

  try {
    const response = await fetch("/predict", {
      method: "POST",
      body: formData,
    });

    if (!response.ok) {
      throw new Error(await response.text());
    }

    const payload = await response.json();
    updateResults(payload);
    setStatus("Analysis complete. Review the result cards or open advanced model details if needed.");
  } catch (error) {
    setStatus(`Prediction failed: ${error.message}`, "error");
  }
});

renderBars(soilBars);
renderBars(riskBars, {}, "risk");
renderAgire();
