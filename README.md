# Healthcare Scheduler AI Agent
<img width="6071" height="1950" alt="workflow_bluestone" src="https://github.com/user-attachments/assets/34ec7dc1-53c8-4c32-b260-111ea1e2947b" />


## Project Overview

An intelligent provider scheduling platform designed to optimize daily and acute visit management using LLMs (Google Gemini), Python, and React.

### Problem Statement

Bluestone currently lacks a standard system for daily and acute visit scheduling. The manual process is time-consuming and creates inconsistencies across communities, leading to:

- Inefficient provider utilization
- Inconsistent patient care coverage
- High administrative burden
- Suboptimal travel time and workload distribution

### Solution Goals

- **Efficiency & Cost Savings**: Increase visits per provider per day (~14 visits target)
- **Care Quality**: Ensure regular community coverage (biweekly minimum)
- **Responsiveness**: Flexible acute visit scheduling
- **Automation**: Reduce manual scheduling burden

### Project Deliverables

**LLM-Enabled Provider-Manager Platform**

- **Natural Language Interface**: Free-text PTO/preferences, schedule queries, feedback
- **Manager Dashboard**: Monitor visits, workloads, and facility trends
- **Scenario Analysis**: 'What-if' functionality with LLM-based interface

---

## Tech Stack

| Layer | Technology |
|-------|------------|
| Frontend | React, TypeScript, Vite, Tailwind CSS |
| Backend | Python, Flask |
| AI/LLM | Google Gemini API |
| Cloud | Google Cloud Run (Dockerized) |

---

## Project Structure

```
/backend    - Python Flask server and scheduling logic
/frontend   - React user interface
/scripts    - Deployment and utility scripts
```

---

## Setup & Installation

### 1. Backend Setup

```bash
cd backend
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Frontend Setup

```bash
cd frontend
npm install
```

### 3. Environment Variables

Create a `.env` file in the root directory:

```bash
# Backend
GEMINI_API_KEY=your_gemini_api_key
SENDER_EMAIL=your_gmail@gmail.com
SENDER_PASSWORD=your_16_char_app_password
JWT_SECRET_KEY=your_jwt_secret

# Database (optional - defaults to SQLite)
DATABASE_URL=sqlite:///app.db
```

---

## Running the Application

### Development Mode

**Terminal 1 - Backend:**
```bash
cd backend
python app.py
```
Backend runs at: http://127.0.0.1:5001

**Terminal 2 - Frontend:**
```bash
cd frontend
npm run dev
```
Frontend runs at: http://localhost:3000

### Production Deployment (Google Cloud Run)

```bash
# Build and deploy
gcloud builds submit --tag gcr.io/YOUR_PROJECT/healthcare-scheduler
gcloud run deploy healthcare-scheduler \
  --image gcr.io/YOUR_PROJECT/healthcare-scheduler \
  --region us-central1 \
  --allow-unauthenticated
```

---

## Data Configuration

The system uses anonymized sample data by default. To use your own data:

1. Create a `backend/data/real/` directory
2. Add your CSV files:
   - `PCP_Facility.csv` - Provider-facility relationships
   - `Census.csv` - Monthly patient census
   - `PCP_Visits.csv` - Historical visit records
3. Update `backend/models/config.py`:
   ```python
   data_source = "real"
   ```

---

## Features

- **AI Chat Interface**: Natural language scheduling requests
- **Schedule Optimization**: OR-Tools powered constraint solving
- **Calendar Export**: ICS file generation
- **Email Integration**: Send schedules directly to stakeholders
- **User Authentication**: JWT-based login system

---

## License

This project is proprietary software developed for Bluestone Physician Services.
