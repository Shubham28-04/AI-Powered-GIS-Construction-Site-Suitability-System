# FastAPI Backend

## Start The API

Run from the project root:

```bash
ml_module/.venv/Scripts/python.exe -m uvicorn backend.app.main:app --reload --host 127.0.0.1 --port 8000
```

Swagger docs:

```text
http://127.0.0.1:8000/docs
```

Frontend app:

```text
http://127.0.0.1:8000/
```

## Endpoints

- `GET /health`
- `POST /predict`

## Request Format

`POST /predict` expects `multipart/form-data`:

- `image`: uploaded soil image file
- `slope`: float
- `elevation`: float
- `rainfall`: float
- `candidate_locations`: optional JSON array string

Example `candidate_locations` value:

```json
[
  {"label": "Grid-A3", "slope": 6, "elevation": 130, "rainfall": 95, "x": 12, "y": 8},
  {"label": "Grid-B1", "slope": 14, "elevation": 100, "rainfall": 180, "x": 6, "y": 3}
]
```

## PowerShell Test

```powershell
curl.exe -X POST http://127.0.0.1:8000/predict `
  -F "image=@C:/Users/HP/OneDrive/Desktop/gis-ai-project/ml_module/real_dataset/Orignal-Dataset/Black_Soil/1.jpg" `
  -F "slope=7" `
  -F "elevation=150" `
  -F "rainfall=120"
```

## Frontend Integration

The backend now serves the separate `frontend/` folder directly at `/`.

No API key is required for local development. The frontend sends a `FormData` request to `/predict`.

```js
const formData = new FormData();
formData.append("image", file);
formData.append("slope", String(slope));
formData.append("elevation", String(elevation));
formData.append("rainfall", String(rainfall));

const response = await fetch("http://127.0.0.1:8000/predict", {
  method: "POST",
  body: formData,
});

const result = await response.json();
console.log(result);
```

Returned fields include:

- `soil_type`
- `suitability_score`
- `risk_level`
- `suggested_safe_building_location`
- `confidence_score`
- `soil_probabilities`
- `risk_probabilities`
- `agire_breakdown`
