const form = document.getElementById("predict-form");
const imageInput = document.getElementById("image-input");
const imagePreview = document.getElementById("image-preview");
const statusBanner = document.getElementById("status-banner");
const loadSampleButton = document.getElementById("load-sample");
const candidateInput = document.getElementById("candidate-input");

const scoreValue = document.getElementById("score-value");
const soilTypeValue = document.getElementById("soil-type-value");
const soilTypeNote = document.getElementById("soil-type-note");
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
  statusBanner.classList.remove("error", "loading");
  if (mode === "error") {
    statusBanner.classList.add("error");
  }
  if (mode === "loading") {
    statusBanner.classList.add("loading");
  }
}

function renderBars(container, probabilities, type) {
  const entries = Object.entries(probabilities || {});
  if (!entries.length) {
    container.innerHTML = '<p class="detail-text">No probability output yet.</p>';
    return;
  }

  container.innerHTML = entries
    .map(([label, value]) => {
      const percent = Math.max(0, Math.min(100, Number(value) * 100));
      const rowClass = type === "risk" ? "bar-row risk-bar" : "bar-row";
      return `
        <div class="${rowClass}">
          <div class="bar-topline">
            <span>${label}</span>
            <span>${percent.toFixed(1)}%</span>
          </div>
          <div class="bar-track">
            <div class="bar-fill" style="width: ${percent}%;"></div>
          </div>
        </div>
      `;
    })
    .join("");
}

function renderAgire(agire) {
  if (!agire) {
    agireGrid.innerHTML = '<p class="detail-text">AGIRE component scores will appear after analysis.</p>';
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

function updateOutput(payload) {
  soilTypeValue.textContent = payload.soil_type ?? "--";
  soilTypeNote.textContent = "Top class selected by the CNN from the uploaded soil texture sample.";
  scoreValue.textContent =
    payload.suitability_score !== undefined ? `${Number(payload.suitability_score).toFixed(2)}` : "--";
  riskValue.textContent = payload.risk_level ?? "--";
  confidenceValue.textContent =
    payload.confidence_score !== undefined ? `${Number(payload.confidence_score).toFixed(2)}%` : "--";
  confidenceNote.textContent = "Confidence is computed from soil and risk probability concentration.";
  placementValue.textContent = payload.suggested_safe_building_location ?? "No placement recommendation returned.";
  placementReason.textContent = payload.placement_reason ?? "No placement explanation returned.";
  uncertaintyValue.textContent = payload.uncertainty_note ?? "No uncertainty message returned.";

  renderBars(soilBars, payload.soil_probabilities, "soil");
  renderBars(riskBars, payload.risk_probabilities, "risk");
  renderAgire(payload.agire_breakdown);
}

imageInput.addEventListener("change", () => {
  const [file] = imageInput.files || [];
  if (!file) {
    imagePreview.classList.add("hidden");
    imagePreview.removeAttribute("src");
    return;
  }

  const objectUrl = URL.createObjectURL(file);
  imagePreview.src = objectUrl;
  imagePreview.classList.remove("hidden");
});

loadSampleButton.addEventListener("click", () => {
  candidateInput.value = sampleCandidates;
  setStatus("Sample candidate locations loaded. Submit to compare siting options.");
});

form.addEventListener("submit", async (event) => {
  event.preventDefault();

  const [file] = imageInput.files || [];
  if (!file) {
    setStatus("Please choose a soil image before running the analysis.", "error");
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
    } catch (error) {
      setStatus("Candidate locations must be valid JSON before submission.", "error");
      return;
    }
    formData.append("candidate_locations", candidateJson);
  }

  setStatus("Running the geo-intelligent pipeline. This may take a few seconds...", "loading");

  try {
    const response = await fetch("/predict", {
      method: "POST",
      body: formData,
    });

    if (!response.ok) {
      const detail = await response.text();
      throw new Error(detail || "Prediction request failed.");
    }

    const payload = await response.json();
    updateOutput(payload);
    setStatus("Analysis complete. Review the site recommendation and probability panels.");
  } catch (error) {
    setStatus(`Prediction failed: ${error.message}`, "error");
  }
});

renderBars(soilBars, null, "soil");
renderBars(riskBars, null, "risk");
renderAgire(null);
