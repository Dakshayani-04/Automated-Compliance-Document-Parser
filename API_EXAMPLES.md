# API Usage Examples

This document provides examples of using the Compliance Document Parser API.

## Prerequisites

1. Start the API server:

```bash
python main.py
```

2. The API will be available at `http://localhost:8000`

## Example 1: Complete Workflow

### Step 1: Upload a PDF Document

```bash
curl -X POST "http://localhost:8000/upload" \
  -F "file=@company_security_policy.pdf"
```

**Response:**

```json
{
  "job_id": "123e4567-e89b-12d3-a456-426614174000",
  "filename": "company_security_policy.pdf",
  "status": "uploaded",
  "message": "File uploaded successfully. Use /analyze endpoint to start analysis."
}
```

### Step 2: Start Analysis

```bash
curl -X POST "http://localhost:8000/analyze/123e4567-e89b-12d3-a456-426614174000" \
  -H "Content-Type: application/json" \
  -d '{
    "standard": "ISO-27001",
    "document_name": "Company Security Policy 2024"
  }'
```

**Response:**

```json
{
  "job_id": "123e4567-e89b-12d3-a456-426614174000",
  "status": "analyzing",
  "message": "Analysis started. Check /results/{job_id} for results."
}
```

### Step 3: Check Status

```bash
curl "http://localhost:8000/status/123e4567-e89b-12d3-a456-426614174000"
```

**Response:**

```json
{
  "job_id": "123e4567-e89b-12d3-a456-426614174000",
  "status": "completed",
  "filename": "company_security_policy.pdf",
  "uploaded_at": "2024-01-15T10:30:00.000Z",
  "analysis_started_at": "2024-01-15T10:31:00.000Z",
  "completed_at": "2024-01-15T10:35:00.000Z"
}
```

### Step 4: Get Results

```bash
# Get summary only
curl "http://localhost:8000/results/123e4567-e89b-12d3-a456-426614174000/summary"

# Get compliance gaps
curl "http://localhost:8000/results/123e4567-e89b-12d3-a456-426614174000/gaps"

# Get full results
curl "http://localhost:8000/results/123e4567-e89b-12d3-a456-426614174000"
```

**Summary Response:**

```json
{
  "job_id": "123e4567-e89b-12d3-a456-426614174000",
  "document_name": "Company Security Policy 2024",
  "standard": "ISO-27001",
  "summary": {
    "document": "Company Security Policy 2024",
    "standard": "ISO-27001",
    "overall_compliance_score": 82.5,
    "total_requirements": 40,
    "breakdown": {
      "fully_compliant": 25,
      "partially_compliant": 10,
      "non_compliant": 5,
      "unknown": 0
    },
    "compliance_gaps": [
      {
        "requirement_id": "A.10.1.2",
        "requirement_title": "Key Management",
        "status": "non_compliant",
        "confidence": "high",
        "explanation": "No key management procedures documented..."
      }
    ]
  },
  "executive_summary": "The Company Security Policy demonstrates strong..."
}
```

## Example 2: Using Python Requests

```python
import requests
import time
import json

# Configuration
API_BASE = "http://localhost:8000"
PDF_PATH = "security_policy.pdf"
STANDARD = "ISO-27001"

# Step 1: Upload document
with open(PDF_PATH, 'rb') as f:
    files = {'file': f}
    response = requests.post(f"{API_BASE}/upload", files=files)
    upload_result = response.json()
    job_id = upload_result['job_id']
    print(f"Uploaded. Job ID: {job_id}")

# Step 2: Start analysis
analysis_request = {
    "standard": STANDARD,
    "document_name": "My Security Policy"
}
response = requests.post(
    f"{API_BASE}/analyze/{job_id}",
    json=analysis_request
)
print(f"Analysis started: {response.json()}")

# Step 3: Poll for completion
while True:
    response = requests.get(f"{API_BASE}/status/{job_id}")
    status = response.json()

    if status['status'] == 'completed':
        print("Analysis complete!")
        break
    elif status['status'] == 'failed':
        print(f"Analysis failed: {status.get('error')}")
        break

    print(f"Status: {status['status']}... waiting...")
    time.sleep(5)

# Step 4: Get results
response = requests.get(f"{API_BASE}/results/{job_id}/summary")
results = response.json()

print(f"\nCompliance Score: {results['summary']['overall_compliance_score']:.1f}%")
print(f"Gaps Found: {len(results['summary']['compliance_gaps'])}")

# Save full results
response = requests.get(f"{API_BASE}/results/{job_id}")
with open(f"results_{job_id}.json", 'w') as f:
    json.dump(response.json(), f, indent=2)
print(f"Full results saved to results_{job_id}.json")
```

## Example 3: Checking Available Standards

```bash
curl "http://localhost:8000/standards"
```

**Response:**

```json
{
  "standards": ["ISO-27001", "SOC2", "GDPR"],
  "count": 3
}
```

## Example 4: Different Standards

### Analyze against SOC2

```bash
curl -X POST "http://localhost:8000/analyze/{job_id}" \
  -H "Content-Type: application/json" \
  -d '{
    "standard": "SOC2"
  }'
```

### Analyze against GDPR

```bash
curl -X POST "http://localhost:8000/analyze/{job_id}" \
  -H "Content-Type: application/json" \
  -d '{
    "standard": "GDPR"
  }'
```

## Example 5: JavaScript/Node.js

```javascript
const axios = require("axios");
const FormData = require("form-data");
const fs = require("fs");

const API_BASE = "http://localhost:8000";

async function analyzeDocument(pdfPath, standard) {
  try {
    // Upload document
    const formData = new FormData();
    formData.append("file", fs.createReadStream(pdfPath));

    const uploadResponse = await axios.post(`${API_BASE}/upload`, formData, {
      headers: formData.getHeaders(),
    });

    const jobId = uploadResponse.data.job_id;
    console.log(`Uploaded. Job ID: ${jobId}`);

    // Start analysis
    await axios.post(`${API_BASE}/analyze/${jobId}`, {
      standard: standard,
      document_name: "My Policy",
    });

    console.log("Analysis started...");

    // Poll for completion
    while (true) {
      const statusResponse = await axios.get(`${API_BASE}/status/${jobId}`);
      const status = statusResponse.data.status;

      if (status === "completed") {
        console.log("Analysis complete!");
        break;
      } else if (status === "failed") {
        console.error("Analysis failed:", statusResponse.data.error);
        return;
      }

      console.log(`Status: ${status}...`);
      await new Promise((resolve) => setTimeout(resolve, 5000));
    }

    // Get results
    const resultsResponse = await axios.get(
      `${API_BASE}/results/${jobId}/summary`,
    );
    const results = resultsResponse.data;

    console.log(
      `\nCompliance Score: ${results.summary.overall_compliance_score}%`,
    );
    console.log(`Gaps Found: ${results.summary.compliance_gaps.length}`);

    return results;
  } catch (error) {
    console.error("Error:", error.message);
  }
}

// Usage
analyzeDocument("./policy.pdf", "ISO-27001");
```

## API Endpoints Reference

| Method | Endpoint                    | Description              |
| ------ | --------------------------- | ------------------------ |
| GET    | `/`                         | API information          |
| GET    | `/health`                   | Health check             |
| GET    | `/standards`                | List available standards |
| POST   | `/upload`                   | Upload PDF document      |
| POST   | `/analyze/{job_id}`         | Start analysis           |
| GET    | `/status/{job_id}`          | Check job status         |
| GET    | `/results/{job_id}`         | Get full results         |
| GET    | `/results/{job_id}/summary` | Get summary only         |
| GET    | `/results/{job_id}/gaps`    | Get compliance gaps      |
| DELETE | `/jobs/{job_id}`            | Delete job               |

## Interactive API Documentation

Visit `http://localhost:8000/docs` for interactive Swagger documentation where you can test all endpoints directly in your browser.
