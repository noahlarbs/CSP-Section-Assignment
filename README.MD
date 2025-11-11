## CS 76 PA4 — Extra Credit: CS1 Section Assignment (CSV + Live)

This folder contains the extra‑credit portion only and files from the std assignment necessary to be packaged with it. The standard CSP package (map coloring + circuit board) is separate.

### Includes
- Fixed sections (CSV) solver: `app_fixed.py`
  - Upload sections.csv, students.csv, optional pairs.csv; optionally can minimize the number of sections used.
- Live availability solver: `app_live.py`
  - Concept for how a live hosted app could work to allow studnets ot input their avalibility. 
  - Leaders and students submit availability as day/time blocks; verify emails (demo flow); solve with backtracking or Min‑Conflicts.
  - SQLite persistence for student and secn leader info (`live.db`) and small JSON API.
  - NOTES:
     - A large part of the HTML for both the fixed and live app are Cursor Agent generated, and much of the API work and persistence handling was isntructed by Gen AI.
     -  this is still lacking in terms of error handling, rate limiting, and security, but it is a working proof of concept
     -  it does not actually verify email addresses, but it does verify codes sent to them
     -  it also needs to be hosted on a server, and it needs to be able to handle multiple requests, users, and sessions, etc.

### Quickstart
1) Install deps:
```bash
pip install -r requirements.txt
```
2) CSV app:
```bash
python app_fixed.py
# open http://127.0.0.1:5000
```
3) Live app:
```bash
python app_live.py
# open http://127.0.0.1:5001
```

### CSV mode (app_fixed.py)
- Inputs
  - `sections.csv`: section_id,time,leader,capacity
  - `students.csv`: student_id,name,gender,availability (semicolon‑separated times)
  - optional `pairs.csv`: student_id_a,student_id_b (cannot be in the same section)
- Click “Minimize number of sections used” to select a smallest subset of sections that can seat everyone.
- Output is a per‑section roster with time, leader, and capacity.

### Live mode (app_live.py)
- Availability input
  - Pick role (Leader / Student), enter Dartmouth email (required), request a 6‑digit code, verify, then add time‑blocks (e.g., “Mon 10:00–11:30”). Blocks expand to 30‑minute slots. *Currently, email verification is just a pop-up for the demo, IDK how to do SAML or email sending stuff*
  - Save availability; verified users are used by the solver.
- Solving
  - Optionally enable Min‑Conflicts; otherwise, use backtracking + MRV/Degree/LCV and AC‑3.
  - Results show per time: leader and roster.
- Persistence
  - All entries live in `live.db`. Delete this file to reset.
  - Email verification is stored for 24h to avoid re‑verifying on each save.

### JSON API (live)
- `GET  /api/availability` → `{ leaders: [...], students: [...] }`
- `POST /api/availability` → `{ ok, message }` with `{ role, name, email, blocks }`
- `POST /api/request-code` → `{ ok, message, code }` (demo returns code; replace with SMTP in prod)
- `POST /api/verify` → `{ ok, message }` with `{ email, code }`
- `POST /api/solve` → `{ ok, lines[], message? }` with `{ useMinConflicts }`

### Files of interest
- Solvers
  - `SectionAssignmentCSP.py` (fixed sections; capacity upper‑bound; cannot‑pair)
  - `SectionAssignmentLeadersCSP.py` (leaders & students as variables; one leader per time; student‑requires‑leader; size band n/k±1)
  - `SectionAssignmentOptimizer.py` (CSV minimizer)
  - `MinConflicts.py` (local‑search repair)
- Core CSP
  - `ConstraintSatisfactionProblem.py`, `csp_heuristics.py`
  - `Constraint.py` (includes extra constraints: AtMost/AtLeastCapacity, StudentRequiresLeader, SectionSizeBounds)
- Apps & data
  - `app_fixed.py`, `app_live.py`, `requirements.txt`
  - Sample CSVs: `sections.csv`, `students_100.csv`

### Notes
- Reset everything: stop the live app and delete `live.db`.
- For real email delivery, wire SMTP in `/api/request-code` and stop returning the code in JSON.
- Standard CSP package README is in its own folder.
