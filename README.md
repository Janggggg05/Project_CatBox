# CatBox — Parcel Management for Online Shops

ระบบเว็บจัดการพัสดุสำหรับร้านค้าออนไลน์ขนาดเล็กถึงกลาง อัปโหลดไฟล์เลขพัสดุ (PDF / Excel / TXT) แล้วให้ LLM แยกเลขพัสดุออกมา เช็กสถานะ สรุปเป็นแดชบอร์ด และให้ AI แนะนำการเลือกบริษัทขนส่ง

A Streamlit web app that lets a shop upload any document containing tracking numbers, extracts them with Gemini, looks up each parcel's status, and summarises delivery performance per carrier.

> **Note on "real-time" status:** this project does not call any carrier's API. Carrier tracking is simulated by `carrier_simulator.py`, which seeds a MySQL table with parcels and advances their status every 100 seconds (including a 15% failure rate near the destination). The app reads status from that table, so it works the same way it would against a real tracking feed.

## Features

- **Login** with an encrypted "remember me" cookie, so the session survives Streamlit reruns and page refreshes
- **Document parsing** — upload PDF, Excel or TXT; Gemini 2.5 Flash extracts tracking numbers into JSON, and rejects files that aren't parcel documents
- **Deduplication** before lookup, because the same tracking number often appears more than once in one document
- **Dashboard** — totals, in-transit / delivered / failed counts, per-carrier charts, problem parcels, keyword search
- **AI summary** — Gemini 2.5 Flash-Lite writes a short delivery overview and carrier recommendation
- **Excel export** of the current (filtered) table

## Architecture

```
Upload (PDF / XLSX / TXT)
        │  text extraction (pypdf / pandas)
        ▼
Gemini 2.5 Flash  ──►  JSON {valid_file, parcels[]}
        │
        ▼
Deduplicate  ──►  MySQL lookup (parcels table)  ◄── carrier_simulator.py
        │
        ▼
Streamlit dashboard  ──►  Gemini 2.5 Flash-Lite summary
```

| Path | Role |
|---|---|
| `app.py` | entry point, cookie login, sidebar menu |
| `auth.py` | login / logout |
| `views/tracking.py` | upload → extract → dedupe → lookup → save |
| `views/home.py` | dashboard, search, charts, export, AI summary |
| `services/db_data.py` | MySQL access |
| `services/AI_Summary.py` | builds the summary prompt and calls Gemini |
| `carrier_simulator.py` | simulated carrier tracking feed |
| `samples/` | example input files to try the upload page |

## Engineering decisions

| Problem | Decision |
|---|---|
| A local LLM was weak at Thai and couldn't reliably return structured output | Switched to a cloud LLM (Gemini) with `temperature=0` and a strict JSON-only prompt |
| The model sometimes returned the same tracking number several times | Deduplicate (normalised, case-insensitive) before querying the database |
| Clearing the Session looked like it deleted data, but the Database still had it | Session State holds temporary view data; MySQL is the source of truth. "Clear data" now asks for confirmation because it really deletes rows |
| Streamlit reruns the whole script on every refresh, so login was lost | Encrypted cookie stores the login state |
| Two models for two jobs | Flash for document extraction (accuracy matters), Flash-Lite for summaries (speed and cost matter) |

## Run locally

```bash
pip install -r requirements.txt
mysql -u root -p < schema.sql
cp .env.example .env          # then fill in your keys
python carrier_simulator.py   # terminal 1: seeds and updates parcels
streamlit run app.py          # terminal 2
```

Log in as `admin` with the password you set in `passzaza`. Try uploading a file from `samples/`.

## Tech stack

Python · Streamlit · MySQL · LangChain · Google Gemini API · pandas · pypdf

---
Programming by Nuttawan Inyaem (B6627225), Suranaree University of Technology
