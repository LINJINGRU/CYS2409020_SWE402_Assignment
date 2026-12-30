# Student Study Assistant

## Project Overview

A full-stack AI application that predicts final mathematics grades
and generates revision recommendations using educational documents.

## Main Features

- Mathematics grade prediction
- Document retrieval
- AI-generated revision advice with source citations
- AI agent workflow
- Study plan storage in MongoDB

## Architecture

- Frontend — HTML, CSS, JavaScript and Nginx
- Backend — Python and FastAPI
- Prediction — Scikit-learn Linear Regression
- Retrieval — Sentence Transformers
- LLM — Google Gemini API
- Database — MongoDB
- Deployment — Docker Compose

## Docker Hub Images

- Frontend
  https://hub.docker.com/r/linjingru/student-study-frontend

- Backend
  https://hub.docker.com/r/linjingru/student-study-backend

## Requirements

- Docker Desktop
- Docker Compose
- Gemini API Key

## How to Run

Open PowerShell in the project root directory.

Enter your Gemini API Key

```powershell
$key = Read-Host "Enter Gemini API Key" -AsSecureString
$env:GEMINI_API_KEY = (New-Object System.Net.NetworkCredential("", $key)).Password
```

Download the images

```powershell
docker compose pull
```

Start the application

```powershell
docker compose up -d
```

Check container status

```powershell
docker compose ps
```

## Access the Application

- Frontend — http://localhost:8080
- Backend API documentation — http://localhost:8000/docs

## Testing

1. Enter student information.
2. Click Predict Grade.
3. Click Get Study Advice.
4. Click Generate and Save Study Plan.
5. Check the predicted grade, citations and saved ID.

## Stop the Application

```powershell
docker compose stop
```

## View Logs

```powershell
docker compose logs --tail 60 backend
```