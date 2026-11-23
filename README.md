# Webhook Demo

A simple Flask application that receives email webhook data and prints the email details to the console.

## Overview

This project is intended to demonstrate how to receive incoming email data from a webhook, such as SendGrid Inbound Parse, and process it in a Python backend.

It currently reads fields like:

- sender
- recipient
- subject
- text content

Then it returns a JSON success response and logs the values.

## Features

- Flask-based webhook endpoint
- Accepts HTTP POST requests
- Reads standard email form fields
- Logs incoming email details
- Returns a success or error response
- Ready to be deployed on Vercel

## Project Structure

```text
.
├── app.py
├── api/
│   └── index.py
├── requirements.txt
├── vercel.json
├── README.md
└── .venv/   # local virtual environment (optional)
```

## Local Setup

1. Create a virtual environment:

```bash
python -m venv .venv
```

2. Activate it:

Windows PowerShell:

```bash
.\.venv\Scripts\Activate.ps1
```

3. Install dependencies:

```bash
pip install -r requirements.txt
```

4. Run the app:

```bash
python app.py
```

The app runs on:

```text
http://0.0.0.0:5000 (default)
```

If PORT is set (for example in `.env`), that value is used instead.

## Webhook Endpoint

```text
POST /api/webhook/email
```

Legacy-compatible route (also supported):

```text
POST /webhook/email
```

Example form fields:

- from
- to
- subject
- text
- html

## Attachment Logging

When attachments are included in the webhook request, the app logs:

- attachment count
- attachment field name
- attachment filename
- attachment content type
- attachment size in MB

## JSON + OCR + PDF Processing

Each incoming email is now processed by the `processing/` package:

1. The email (from, to, subject, text, attachments) is saved as a JSON file.
2. Image and PDF attachments are converted to text (see "OCR engines" below).
3. A PDF is generated from the JSON, including the OCR text (`processing/pdf_builder.py`).
4. The PDF and JSON share a name built by `processing/naming.py`.

Output goes to `OUTPUT_DIR` (default `output/`).

**Naming convention (placeholder):** `{date}_{sender}_{subject}.pdf`, e.g. `2026-11-23_John-Doe_Invoice-1042.pdf`.
Change `NAME_TEMPLATE` in `processing/naming.py` or set `PDF_NAME_TEMPLATE` in `.env`.
Fields: `date`, `time`, `timestamp`, `sender`, `recipient`, `subject`. Duplicates get `-2`, `-3`, ...

Convert an existing JSON file by hand:

```bash
python process_json.py email.json [output_dir]
```

### OCR engines

For each attachment `processing/ocr.py` tries, in order:

1. **PDF text layer** - a PDF that already has real text is read directly (no OCR, no API call).
2. **AI vision API** - if `AI_PROVIDER` (`gemini`, `openai` or `anthropic`) and `AI_API_KEY` are set in `.env` (`processing/ai_ocr.py`).
3. **Tesseract** - local OCR; also the automatic fallback if the AI call fails.

The engine used is stored in the JSON (`ocr_engine`) and shown in the PDF. With `AI_PROVIDER` empty nothing leaves your machine.

**Privacy:** with AI enabled, attachments are sent to the provider. Do not enable it for sensitive documents unless the provider's data terms allow it. AI models can occasionally misread or invent characters, so verify important figures against the original.

**Requirements:** Tesseract is only needed if you are not using the AI engine (it is still recommended as a fallback). It must be installed (`apt install tesseract-ocr` / Windows installer). `pdftoppm` (poppler) is needed to OCR scanned PDFs.

**Vercel caveat:** Vercel functions have no Tesseract (the AI engine works, since it is just an HTTPS call) and only a writable `/tmp`, so PDF output will not persist there. Run this on a container host (Render, Railway, Fly.io, Docker) or add cloud storage plus an OCR API.

## Deployment

This project includes Vercel configuration in `vercel.json` and exposes the Flask app through `api/index.py`.

After deployment, the webhook URL will be similar to:

```text
https://<your-vercel-domain>/api/webhook/email
```

## Notes

- This is a basic demo and does not include persistent storage, authentication, or production-grade security checks.
- It is suitable for testing webhook behavior and logging incoming email payloads.
- For production use, you should add validation, database storage, and monitoring.
