# GIS Construction Site Suitability System - ML Module

This folder contains only the machine learning module for the project. It is designed so you can study each stage separately and then run the full pipeline end to end.

Implemented components:

1. `Soil Classification Model (CNN)`
2. `Multi-Resolution Data Fusion Model`
3. `Adaptive Geo-Intelligent Risk Engine (AGIRE)`
4. `AI-Based Building Placement Suggestion`
5. `Uncertainty-Aware Recommendation System`

## What Goes In

- Soil image
- Slope value
- Elevation value
- Rainfall value

## What Comes Out

- Soil type
- Suitability score `(0-100)`
- Risk level `(Low / Medium / High)`
- Suggested safe building location
- Confidence score

## Folder Structure

```text
ml_module/
  agire.py
  cnn.py
  config.py
  data.py
  fusion.py
  forest.py
  pipeline.py
  placement.py
  predict.py
  prepare_dataset.py
  sample_data.py
  train.py
  uncertainty.py
  DATASETS.md
  examples/
    candidate_locations.json
    site_features_template.csv
```

## Model Breakdown

### 1. Soil Classification CNN

`cnn.py` trains a convolutional neural network on soil images and predicts the most likely soil class.

### 2. Multi-Resolution Data Fusion

`fusion.py` combines:

- encoded soil type
- slope
- elevation
- rainfall
- interaction features such as `slope * rainfall`

### 3. Risk Prediction Model

`forest.py` contains a lightweight Random Forest classifier that predicts `Low`, `Medium`, or `High` risk from the fused feature vector.

### 4. AGIRE Scoring

`agire.py` converts soil, terrain, rainfall, and model probabilities into a final suitability score from `0` to `100`.

### 5. Building Placement Suggestion

`placement.py` now supports two placement modes:

- site-guidance rules when only one surveyed point is available
- AI-guided candidate ranking when multiple building locations are provided

The AI-guided ranking combines:

- predicted soil type from the CNN
- fused terrain and rainfall features
- risk probabilities from the trained forest model
- AGIRE suitability score
- uncertainty-aware confidence

### 6. Uncertainty and Confidence

`uncertainty.py` estimates confidence from predicted probabilities and entropy.

## Important Note About Real Data

There is usually no single public dataset that contains all of these together for the same sample:

- soil image
- slope
- elevation
- rainfall
- final construction risk label

So the standard workflow is:

1. download a labeled soil image dataset
2. download DEM and rainfall data for the same locations
3. compute or collect `slope`, `elevation`, and `rainfall`
4. build one unified `metadata.csv`
5. train the pipeline

Dataset download links are listed in `DATASETS.md`.

## Expected Training Dataset Format

The training script expects this structure:

```text
dataset_root/
  metadata.csv
  images/
    class_a/
      img_001.jpg
    class_b/
      img_002.jpg
```

`metadata.csv` format:

```csv
image_path,soil_type,slope,elevation,rainfall,risk_label,site_id,x,y
images/alluvial/img_001.jpg,alluvial,7.5,120.0,85.0,Low,site_001,78.123,17.456
images/black/img_002.jpg,black,15.0,96.0,210.0,Medium,site_002,78.124,17.457
```

If `risk_label` is missing, the training script can derive it from AGIRE heuristics.

## Step-by-Step Guide

### Step 1. Install Python Packages

From the project root:

```bash
pip install -r ml_module/requirements.txt
```

### Step 2. Download Data

Read:

```text
ml_module/DATASETS.md
```

Download:

- one soil image dataset
- DEM data for elevation and slope
- rainfall data

### Step 3. Prepare Your Unified Dataset

Create a CSV like:

```text
ml_module/examples/site_features_template.csv
```

Then standardize the dataset:

```bash
python -m ml_module.prepare_dataset --image-root path/to/raw_soil_images --features-csv path/to/site_features.csv --output-dir ml_module/real_dataset --copy-images --derive-risk-labels
```

What this does:

- validates each image path
- creates a standard dataset folder
- creates `metadata.csv`
- optionally copies images into `images/<soil_type>/`
- fills missing `risk_label` values using AGIRE heuristics

### Step 4. Train the Full ML Module

```bash
python -m ml_module.train --dataset-root ml_module/real_dataset --metadata ml_module/real_dataset/metadata.csv --output-dir ml_module/artifacts --epochs 10 --batch-size 16
```

Saved artifacts:

- `soil_cnn.pkl`
- `soil_labels.pkl`
- `fusion_model.pkl`
- `risk_forest.pkl`
- `pipeline_config.pkl`
- `training_history.json`

### Step 5. Run Prediction

```bash
python -m ml_module.predict --model-dir ml_module/artifacts --soil-image path/to/query_soil_image.jpg --slope 8.0 --elevation 120.0 --rainfall 90.0
```

### Step 6. Predict With Candidate Building Locations

Use the example file:

```text
ml_module/examples/candidate_locations.json
```

Run:

```bash
python -m ml_module.predict --model-dir ml_module/artifacts --soil-image path/to/query_soil_image.jpg --slope 8.0 --elevation 120.0 --rainfall 90.0 --candidate-file ml_module/examples/candidate_locations.json
```

### Step 7. Optimize Artifacts For Low-Resource Inference

Prune the CNN weights and copy the remaining artifacts into a lighter deployment folder:

```bash
python -m ml_module.optimize --model-dir ml_module/artifacts --output-dir ml_module/artifacts_optimized --prune-amount 0.20
```

For very limited training capacity, prefer:

```bash
python -m ml_module.train --dataset-root ml_module/real_dataset --metadata ml_module/real_dataset/metadata.csv --output-dir ml_module/artifacts_low_resource --epochs 4 --batch-size 8 --image-size 48 --cpu
```

## For Learning: Train Without Real Data

If you want to understand the pipeline before collecting real GIS data, generate a synthetic dataset:

```bash
python -m ml_module.train --generate-synthetic --epochs 6
```

This is useful for:

- testing the code
- learning the workflow
- understanding saved artifacts

## Files You Should Study First

If you want to learn manually in the right order, read the files in this order:

1. `data.py`
2. `cnn.py`
3. `fusion.py`
4. `forest.py`
5. `agire.py`
6. `placement.py`
7. `uncertainty.py`
8. `train.py`
9. `pipeline.py`
10. `predict.py`

## Output Example

Prediction output is JSON like this:

```json
{
  "soil_type": "loamy",
  "suitability_score": 84.5,
  "risk_level": "Low",
  "suggested_safe_building_location": "Grid-A3 (x=12.00, y=8.00)",
  "confidence_score": 87.6
}
```

## Summary

This module is ready for:

- soil classification from images
- terrain and rainfall feature fusion
- risk prediction
- AGIRE suitability scoring
- AI-guided safe placement suggestion
- uncertainty-aware confidence output
