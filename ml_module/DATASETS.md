# Recommended Dataset Sources

This ML module works best when you build one combined dataset from separate sources.

## Why You Need Multiple Sources

Most public datasets do not provide all of these in one place for each sample:

- soil image
- soil label
- slope
- elevation
- rainfall
- construction risk label

So the practical approach is to combine one image dataset with official geospatial data sources.

## 1. Soil Image Dataset Options

### Option A: Soil Image Classification

- Link: https://www.kaggle.com/datasets/faisalkhaan/soil-image-classification
- Good for: quick CNN experiments with labeled soil image folders
- Notes: simple image classification structure

### Option B: Comprehensive Soil Classification Datasets

- Link: https://www.kaggle.com/datasets/ai4a-lab/comprehensive-soil-classification-datasets
- Good for: larger soil-image training set
- Notes: contains more classes and more images than the smaller dataset

## 2. Elevation and DEM Source

### USGS EarthExplorer / AppEEARS

- Link: https://www.usgs.gov/faqs/where-can-i-get-global-elevation-data
- Recommended product: `SRTM 1 Arc-Second Global (30m)`
- Use this DEM to get:
  - elevation
  - slope derived inside QGIS or ArcGIS

## 3. Rainfall Source

### NASA POWER Data Access Viewer

- Link: https://power.larc.nasa.gov/docs/tutorials/data-access-viewer/user-guide/
- Good for: collecting rainfall values for given coordinates
- You can use:
  - single-point data
  - regional data
  - downloaded tabular data

## How To Combine Them

1. Download soil images and keep them grouped by soil class.
2. For each image or sampling location, record its coordinates.
3. From DEM data, extract elevation and derive slope.
4. From NASA POWER, collect rainfall for the same location.
5. Save everything into one CSV with columns:

```csv
image_path,soil_type,slope,elevation,rainfall,risk_label,site_id,x,y
```

6. Run `prepare_dataset.py` to create the final standardized training dataset.

## Recommended First Workflow

If you are learning the project manually:

1. start with one Kaggle soil image dataset
2. manually create a small CSV with `slope`, `elevation`, and `rainfall`
3. train the full pipeline
4. later replace the manual CSV with real GIS-extracted values

That gives you a working educational version first, then a production-style GIS version later.
