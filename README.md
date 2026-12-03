# Boston Census Data Entry Agent

An educational prototype for reducing manual data entry in Boston's annual resident census process.

## Problem

Election staff may need to transcribe information from paper or digitally collected census forms into a state database. This is repetitive, slow, and vulnerable to transcription errors. The prototype explores whether an AI-assisted workflow can automate routine extraction while preserving human review for uncertain records.

## What the prototype does

The app accepts a digital transcription of a census form, extracts structured fields, validates the result, and sends uncertain records to a human review queue. It uses fictional data only.

- Clean records can be approved for export.
- Records with non-blocking uncertainty are labeled **ready for human review**; records with missing, invalid, or unreadable required information are labeled **blocked — needs human review**.
- The results page highlights the exact field requiring attention, including the resident number and field name.
- Invalid dates and other blocking errors are not silently accepted.
- An audit trail records which tools the agent used and why.
- Approved records can be exported in a database-ready structure.

The app also supports selecting multiple files at once. It processes each file independently, preserves the source filename, summarizes which records need review, and creates one consolidated `boston_census_master.csv` export. The export is a prototype database-ready file; it does not directly connect to or upload into a government database.

The home page includes one-click fictional sample buttons and a sample-batch button, so classmates can test the workflow without preparing files or installing Python. The sample batch displays the exact review focus for each file.

The browser accepts `.txt`, `.csv`, and `.json` files without an API call. With live OpenAI mode enabled, it can also send `.pdf`, `.png`, `.jpg`, and `.jpeg` uploads to the model for document/image extraction. Blurry, handwritten, or incomplete forms are routed to human review rather than guessed.

## Run locally

```bash
python app.py
```

Open http://localhost:8000 in a browser. The core prototype uses only Python's standard library.

## Optional hosted demo

The repository includes `render.yaml` for deployment on Render. Connect the GitHub repository to Render as a Web Service; Render will run `pip install -r requirements.txt` and `python app.py`. The app reads the hosting platform's `PORT` variable and binds to the required public interface. Use fictional sample records for a classroom demo and do not add API keys or real resident information to the repository.

## Agent design

The project follows Simon Willison's definition: “An LLM agent runs tools in a loop to achieve a goal.”

**Goal:** Convert a census form into an accurate, structured record while minimizing manual data entry.

**Tools:** File-type inspection, field extraction, validation, duplicate checking, human-review routing, batch processing, and master-record export.

**Loop:** Extract → validate → classify as approved, ready for human review, or blocked → export only records that pass validation or have been approved by a reviewer.

**Human control:** The system is designed to abstain when information is missing, ambiguous, or invalid. It does not write to a production government database.

The standard demo uses a transparent local extraction tool so it runs without an API key. `llm_agent.py` contains an optional live LLM-driven version in which the model chooses the next tool and Python executes it.

## What makes the demo an agent?

The agent works toward a goal by repeatedly using tools:

1. Extract fields from the submitted form.
2. Validate the extracted record.
3. Decide whether it needs another extraction pass or human review.
4. Export only records that pass validation or have been approved by a reviewer.

This prototype intentionally does not connect to Boston's or Massachusetts's production systems and does not process real resident information.

## Optional live LLM mode

The standard demo is fully local and needs no API key. The optional LLM-driven tool loop can be enabled with an API key:

```bash
export OPENAI_API_KEY="your-key-here"
```

The model chooses the next action, while Python executes the extraction, validation, export, and human-review tools. Never use real resident data or place an API key in GitHub.

## Evaluation

Run the included evaluation script:

```bash
python evaluation.py
```

It compares the agent's output with fictional ground-truth records and reports field-level accuracy, validation performance, and review flags.

The included three-form test set produced these results:

| Form | Input condition | Result |
|---|---|---|
| FORM-001 | Complete, valid record | Approved |
| FORM-002 | Unknown date of birth | Sent to human review |
| FORM-003 | Invalid date (`02/30/1985`) | Blocked and sent to review |

The basic extraction completeness score was 100% for the fields present in the test set. This is a small demonstration, not evidence that the system is ready for production use.

The evaluation also checks the status distinction and field localization: FORM-001 must be approved, FORM-002 must be marked ready for human review with `resident_2.date_of_birth` identified, and FORM-003 must be blocked with `resident_1.date_of_birth` identified.

The live OpenAI agent was also tested on all three forms. It approved FORM-001 and routed FORM-002 and FORM-003 to human review, demonstrating that the model can use the extraction, validation, and export tools while respecting the safety rule against approving questionable records.

The live agent also successfully processed the included fictional FORM-001 as both a PNG image and a PDF document, extracting the same structured record and approving it after validation.

## Limitations and next steps

- PDF and image processing requires live OpenAI mode and an API key; the local no-key demo cannot interpret binary documents.
- Handwriting and poor-quality scans may still require human review.
- The sample size is intentionally small and uses fictional data.
- A production system would require OCR, security review, privacy protections, accessibility testing, integration with approved databases, and much larger validation datasets.
- The agent should remain human-in-the-loop for ambiguous records.
- A production deployment would need an approved state-database interface or import specification before automating final submission.
- A hosted classroom demo should use fictional data, restrict or disable live API mode unless a secure secret store is configured, and add authentication before any sensitive deployment.

