# AI-Powered Eyewear Order Management System

A full-stack, AI-assisted order management system for eyewear fulfillment. Built with Python, FastAPI, SQLite, and Vanilla JS/CSS.

## Features
- **Lens Inventory Management**: Real-time stock checks against prescribed powers (`sph`, `cyl`). Auto-deduction when orders are placed.
- **Dynamic Order Dashboard**: Real-time status tracking, filtering, and visual SLA (Service Level Agreement) bars.
- **TAT Prediction & Breach Alerts**: A background APScheduler algorithm evaluates every active order against historical benchmarks and stage weights to assign a 0-100% SLA Breach Probability. High-risk orders trigger automated email alerts and UI banners.
- **Rich Analytics**: Visual breakdowns of bottlenecks using Chart.js.

## Tech Stack
- **Backend**: Python 3.10+, FastAPI, Uvicorn, SQLite3 (No external DB dependencies needed)
- **Frontend**: HTML5, Vanilla CSS (Glassmorphism, Dark Mode), Vanilla JavaScript
- **Background Jobs**: APScheduler (for 30-min AI scoring runs)
- **Notifications**: smtplib (SMTP Email)

## How to Run Locally

### 1. Install Dependencies
Ensure you have Python 3.10+ installed.
```bash
cd backend
pip install -r requirements.txt
```

### 2. Configure Environment (Optional for Email)
Copy `.env.example` to `.env` in the root folder.
If you want to receive real email alerts for SLA breaches, configure `EMAIL_USER` and `EMAIL_PASS` (App Password for Gmail) along with `EMAIL_TO`.

### 3. Start the Server
```bash
cd backend
uvicorn main:app --reload
```

### 4. Access the Application
Open your browser and navigate to:
**http://localhost:8000**

**Demo Credentials:**
- Username: `admin`
- Password: `admin123`

## Architecture Note
This system uses a **Stage-Weighted Scoring Algorithm** rather than an LLM for TAT (Turn-Around Time) predictions. 
- **Why?** Eyewear SLAs are deterministic based on Lens Type (e.g. Progressive = 7 days vs Single Vision = 3 days). A weighted model factoring in time consumed, current stage, and historical failure rate (like QC failures) is much more accurate, runs instantly offline, costs $0, and is completely explainable.

## Deployment
A `render.yaml` file is included for instant, free-tier deployment on Render.com as a Web Service.
Live URL: https://ai-powered-eyewear-order-management-ti5s.onrender.com
