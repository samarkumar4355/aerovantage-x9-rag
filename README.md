# AeroVantage X9 Manual Assistant

A beginner Python project for Project 3, Industrial Drone & Hardware Technical Manual Assistant. It answers questions locally by extracting a sentence from the 50-page manual. No API key, cloud service or language model is required.

## Run locally

Place the [assigned PDF](https://drive.google.com/file/d/1APrVHc0LHmBWpsISqyEj5KWQtJgPNwp7/view?usp=drive_link) beside `rag.py` as `aerovantage_x9_drone_manual_50p.pdf`. The PDF and local index are excluded from Git. Use Python 3.12.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python rag.py
python rag.py "What is the maximum sustained wind speed?"
python -m unittest
```

On Windows, activate with `.venv\Scripts\activate`. To call the assistant from Python, use `from rag import answer` and pass a question to `answer(question)`. The returned dictionary has an answer string and a list of one-based PDF pages. An unsupported question returns `{"answer": "[not found]", "sources": []}`.

## How retrieval and answer generation work

1. **Read the PDF.** pypdf extracts each page separately. The script skips running headers, separators and footers, then joins wrapped lines and separates bullet points.
2. **Chunk the text.** Each chunk contains up to three sentences or list entries. Adjacent chunks share one entry. Keeping chunks within a page preserves citations. The supplied manual produced 199 chunks.
3. **Embed and store.** The script normalizes number words and removes common words. HashingVectorizer maps each chunk to a normalized 4,096-dimensional lexical vector. ChromaDB stores vectors, text, IDs and page metadata under `chroma/`. A PDF hash identifies the collection. Later runs embed only the question when the collection exists.
4. **Retrieve and answer.** Chroma returns the eight nearest chunks. The extractive generator selects the complete sentence covering the most distinct question terms, requiring at least two matches and 45% coverage. It copies the sentence and cites its page. Text in the manual is treated as data.
5. **Limits.** Word overlap can miss paraphrases or select a related sentence that does not fully answer a question. The cutoff is a heuristic. Verify important details on the cited page. The expected values below are for evaluation only.

## Assessment results

Expected answers were checked against the supplied manual. Missing information does not imply a negative answer.

### Q1. What does the diagnostic LED pattern of three rapid red flashes followed by two solid amber flashes indicate on the X9 flight controller?

**Expected** — Primary IMU magnetometer calibration fault and compass interference lockout (ERR_IMU_MAG_07), p. 12

**Generated** — 3 Rapid Red Flashes followed by 2 Solid Amber Flashes: Indicates a Primary IMU Magnetometer Calibration Fault and Compass Interference Lockout (Error Code ERR_IMU_MAG_07).

**Source** — Page 12

### Q2. Can the AeroVantage X9 be used for underwater sonar mapping at a depth of 50 metres?

**Expected** — [not found]

**Generated** — [not found]

**Source** — No supporting page

### Q3. At what minimum per-cell voltage, in volts, does the X9 trigger a forced emergency Return-to-Home (RTH) landing?

**Expected** — 3.45 V per cell, p. 29

**Generated** — Stage 2 Forced Emergency Return-to-Home (RTH): Triggered automatically when any cell drops to a minimum threshold of 3.45 Volts per cell.

**Source** — Page 29

### Q4. What is the maximum sustained wind speed at which the X9 is certified to operate safely?

**Expected** — 38 knots, p. 44

**Generated** — The AeroVantage X9 is certified for safe industrial flight operations in maximum sustained wind speeds of 38 knots (equivalent to 70 km/h or 19.5 m/s).

**Source** — Page 44

### Q5. Who is the current Chief Executive Officer of DJI Innovations?

**Expected** — [not found]

**Generated** — [not found]

**Source** — No supporting page

## Execution screenshot

![Rendered console output from python rag.py](output.png)
