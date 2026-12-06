# evaluation_route_assestment — Weather-Aware Truck Routing

StormRoute evaluates up to 3 driving routes between an origin and destination using **ETA-aligned hourly weather forecasts** (Open-Meteo) and **load-weight risk rules**, recommends the safest sensible route, and visualizes everything on a Mapbox GL map with a **0–48h GPU weather heatmap**.

## Architecture

- **Backend (`backend/`)**: Django 5 + Django REST Framework
  - `apps/routing/domain/`: Pure, unit-tested domain logic (`risk.py`, `sampling.py`, `recommend.py`, `heatmap.py`).
  - `apps/routing/clients/`: `MapboxClient` (Directions & Geocoding) and `OpenMeteoClient` (batched, parallel, 30-min cached 16-day hourly forecasts).
  - `apps/routing/services/analyze.py`: Orchestrates routing, checkpoint sampling, weather lookup, risk scoring, and ranking.
  - `apps/routing/api/`: `/api/health`, `/api/geocode`, `/api/analyze`, `/api/analysis/<id>/heatmap`.
- **Frontend (`frontend/`)**: React 18 + TypeScript + Vite + Tailwind CSS + Mapbox GL JS (`react-map-gl`) + TanStack Query + Zustand + React Hook Form + Zod + Radix Slider.

## Setup

### 1. Backend
```bash
cd backend
python -m venv .venv
.venv\Scripts\activate   # or source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env     # set MAPBOX_TOKEN=sk....
python manage.py runserver
```

Run backend tests:
```bash
cd backend
pytest -v
```

### 2. Frontend
```bash
cd frontend
npm install
cp .env.example .env     # set VITE_MAPBOX_PUBLIC_TOKEN=pk....
npm run dev
```

Build frontend:
```bash
cd frontend
npm run build
```

## Key Assumptions
1. Forecast values are taken from the nearest hourly step to each checkpoint's ETA (no interpolation between hours).
2. Wind risk uses sustained 10m wind speed (gusts are shown for informational context).
3. Each checkpoint represents the stretch of road around it (midpoint rule) for distance-weighted risk metrics.
4. Heatmap hour 0 corresponds to departure time.
5. Load weight is in pounds (`1–80,000 lb`), US units throughout.
