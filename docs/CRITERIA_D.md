# Criterion D – Development

This section shows the main techniques used to build the Candidate Matcher. For each technique I include a short annotated code excerpt, explain what it does, justify why I chose it, link it to the Criterion A success criteria, and note how it was tested. Full source code is in **Appendix A** — the submission Word file `docs/Appendix_A_Source_Code.docx`, generated from `APPENDIX_SOURCE_CODE.txt`. Line numbers below match that appendix **1-to-1**. Appendix A is **100% pure, comment-free code** (no comments or annotations inside the source). The development file `app.py` keeps comments for my own work. Code screenshots show the same pure appendix lines with **external** yellow callouts beside the code so the excerpts stay annotated for Criterion D.

---

## 1. Password hashing and login

![Login / password hashing code excerpt](criteria_d/screenshots/code_01_login_hash.png)

*See Appendix A: app.py, lines 39–40 and 134–138.*

The first technique hashes the HR password before it is stored in SQLite, and checks it again at login. `generate_password_hash()` turns `"hr12345"` into a long scrambled string, so the real password is never saved as plain text. At login, `check_password_hash()` compares the typed password with the stored hash. If the email is missing or the password is wrong, an error is shown and the user stays on the login page. If the match is successful, `session["user_id"]` remembers who is logged in.

I considered storing the password as plain text or sending it on every page request. Plain text was rejected because anyone who opened the SQLite file would see `hr12345`, which is unacceptable even for a single-HR classroom product. Re-sending the password on every request was rejected because it keeps the secret in transit and in browser history longer than needed. Werkzeug hashing plus a Flask session gives a concrete benefit at this scale: one hashed row in a local file, and after login only the integer `user_id` is kept in the session cookie.

**Link to success criteria:** This technique’s primary criterion is **SC-01** — *the program allows HR to log in using an email and password*. The hash-and-check path is what accepts a correct login and rejects a wrong password.

**Testing this technique:** **T-01** with `hr@gmail.com` / `hr12345` redirected to the Dashboard (normal). **T-02** with password `wrong123` showed “Invalid email or password.” and stayed on login (abnormal). **T-03** with empty fields showed “Please enter both email and password.” (abnormal). These results confirm the hashing/login code works for valid and invalid credentials.

---

## 2. File reading and upload validation

![File upload validation code excerpt](criteria_d/screenshots/code_02_file_upload.png)

*See Appendix A: app.py, lines 190–205.*

This excerpt shows how LinkedIn text enters the system. `request.files.getlist("files")` receives one or many files in one submission. The code checks that a file was selected, then that each name ends with `.txt`. Invalid types are rejected with a flash message and are not stored. Empty files are also rejected. For a valid file, `.read()` loads the text and the candidate name is taken from the first line.

I considered PDF parsing and a LinkedIn API. PDF was rejected because it needs extra libraries and still often fails on copied profiles; an API was rejected because the client would need tokens and network access beyond this IA scope. Simple `.txt` reading with an extension check fits this product’s data: short pasted profiles, about 10–50 candidates, and no server beyond Flask. The concrete benefit is that `getlist()` plus the `.txt` check lets HR upload many valid files in one click while blocking wrong types before they enter the Candidate table.

**Link to success criteria:** Primary criteria are **SC-02** — *HR can upload LinkedIn `.txt` files and the name is taken from the first line* — and **SC-08** — *the program handles 10 or more `.txt` uploads in one selection*.

**Testing this technique:** **T-04** with `01_Karolina_Nowak.txt` accepted the file and showed the name (normal). **T-05** with `resume.pdf` showed “only .txt files are allowed.” and did not store the file (abnormal). **T-06** with no file selected showed “No file selected.” (abnormal). **T-07** with 12 `.txt` files produced 12 candidates (extreme for this product). These results confirm the upload/validation code works.

---

## 3. Linear search for match scoring

![Linear search scoring code excerpt](criteria_d/screenshots/code_03_linear_search.png)

*See Appendix A: app.py, lines 90–97.*

`get_score()` is the matching algorithm from Flowchart_5. First `clean_words()` turns the resume into lower-case words and removes punctuation, so `"Python,"` and `"python"` match. Then a nested loop compares every resume word with every keyword. Each equal pair adds 1 to the score. The final score is stored in the Match table and shown next to the candidate name.

I considered binary search and an NLP library. Binary search was rejected because resume words are not sorted keys, so it would be incorrect without a different data design. NLP was rejected because it would hide the algorithm behind a package and is unnecessary for five keywords. Linear search’s O(n × m) cost is acceptable here: a few hundred resume words and at most five keywords for roughly 10–50 candidates. The concrete benefit is a transparent score that the client can explain, matching the Criterion A plan.

**Link to success criteria:** Primary criterion is **SC-05** — *after Process, a match score is shown next to each scored candidate*. Without `get_score()`, Process would have nothing meaningful to save or display.

**Testing this technique:** **T-11** with 12 candidates and 5 keywords showed a name and score for each candidate, including a zero-score case (normal/boundary). That observed result confirms the nested linear search produces the displayed scores.

---

## 4. Bubble sort for the leaderboard

![Bubble sort ranking code excerpt](criteria_d/screenshots/code_04_bubble_sort.png)

*See Appendix A: app.py, lines 99–108.*

After scoring, `bubble_sort()` ranks candidates. Nested loops compare neighbours and swap them if the left score (`left[3]`) is lower than the right score, so the list ends highest to lowest. The dashboard shows this list and highlights the first three rows in green with the `top-three` CSS class.

I considered Python’s built-in `sorted()` and merge sort. `sorted()` was rejected for the write-up because the ranking algorithm would not be visible in my own code. Merge sort was rejected because it needs extra arrays, which is unnecessary for about 10–50 rows. Bubble sort’s O(n²) cost is acceptable at this scale and sorts in place with almost no extra memory. The concrete benefit is a clear highest-to-lowest leaderboard that the top-three highlight can trust.

**Link to success criteria:** Primary criteria are **SC-06** — *candidates are sorted from highest to lowest match score using bubble sort* — and **SC-07** — *the final leaderboard highlights the top three candidates*.

**Testing this technique:** **T-13** showed descending scores (17, 14, 12, …, 0). **T-14** showed a numbered leaderboard of 12 candidates. **T-15** highlighted ranks 1–3 in green. These observed results confirm the sort and the top-three display.

![Sorted leaderboard with top three highlighted](criteria_d/screenshots/test_T14_leaderboard.png)

*Figure: Observed leaderboard after Process (T-13, T-14, T-15). Top three rows are green; scores go from 17 down to 0 — evidence for SC-06 and SC-07.*

---

## 5. SQLite parameterised queries

![SQLite parameterised query code excerpt](criteria_d/screenshots/code_05_sqlite.png)

*See Appendix A: app.py, lines 309–314.*

When Process is clicked, old Match rows for the job are deleted, then each score is inserted with a parameterised SQL statement. The `?` placeholders are filled with `cand_id`, `job_id` and `match_score`. `db.commit()` saves the changes so scores remain after the browser is closed.

I considered building SQL with string concatenation (`"..." + score`) and using a separate database server. Concatenation was rejected because a crafted value could break or inject SQL, and it makes types harder to control. A client–server database was rejected because this product is one HR user on one machine/demo host; a single SQLite file needs no extra service. Parameterised `?` queries give a concrete benefit at this scale: safe inserts of integer scores for tens of candidates, with persistence after refresh or re-login, matching the Criterion C design.

**Link to success criteria:** Primary support is for **SC-05** and **SC-07** through persistence: scores must remain available so the leaderboard can show name-and-score rows after Process. The scoring/sorting algorithms compute values; these inserts are what keep them for normal use.

**Testing this technique:** After **T-11** / **T-14**, scores remained on the Dashboard after Process (and remain available for a later login in normal use). If the parameterised inserts or `commit()` failed, the leaderboard would be empty — so the observed scored leaderboard confirms this code path works.

---

## 6. Error handling for invalid data

![Error handling code excerpt](criteria_d/screenshots/code_06_error_handling.png)

*See Appendix A: app.py, lines 126–128 and 303–306.*

Error handling is used across login, upload, keywords and Process. Empty fields, wrong passwords, non-`.txt` files, empty or duplicate keywords, and Process with missing data all show a flash message instead of crashing. File reading is also in `try/except` so a broken file does not stop the whole upload loop.

I considered letting Python raise a traceback, or failing silently with no message. Tracebacks were rejected because an HR client cannot act on a stack trace. Silent failure was rejected because the client would not know whether upload or Process did anything. Flash messages with early `return` / `continue` give a concrete benefit for this product: the user stays on a familiar page, sees one clear sentence, and the Criterion C negative tests become observable. That protects the same success criteria when input is abnormal.

**Link to success criteria:** Primary protection is for **SC-01**, **SC-02**, **SC-03 / SC-04**, and **SC-05** when input is invalid (empty/wrong login, bad files, empty/duplicate keywords, Process with missing data).

**Testing this technique:** **T-02** / **T-03** (login errors), **T-05** / **T-06** (upload errors), **T-08b** / **T-09b** (keyword errors), and **T-12** / **T-12c** (Process with no candidates or no keywords) all showed the expected flash message and no crash. These abnormal cases confirm the error-handling paths work.

![Invalid PDF rejected](criteria_d/screenshots/test_T05_invalid_pdf.png)

*Figure: Invalid data — uploading `resume.pdf` shows “only .txt files are allowed” (T-05) → protects SC-02.*

![Empty keyword rejected](criteria_d/screenshots/test_T08b_empty_keyword.png)

*Figure: Invalid data — empty keyword shows “Keyword cannot be empty” (T-08b) → protects SC-03.*

![Invalid login](criteria_d/screenshots/test_T02_invalid_login.png)

*Figure: Invalid data — wrong password shows “Invalid email or password” (T-02) → protects SC-01.*

---

## Teacher check: technique ↔ appendix ↔ success criteria

| # | Technique | Appendix A lines | Screenshot | Success criteria link |
|---|---|---|---|---|
| 1 | Password hashing and login | 39–40, 134–138 | `code_01_login_hash.png` | **SC-01** — email/password login |
| 2 | File reading and upload validation | 190–205 | `code_02_file_upload.png` | **SC-02**, **SC-08** — `.txt` upload and 10+ files |
| 3 | Linear search scoring | 90–97 | `code_03_linear_search.png` | **SC-05** — match score after Process |
| 4 | Bubble sort leaderboard | 99–108 | `code_04_bubble_sort.png` | **SC-06**, **SC-07** — sort + top-three highlight |
| 5 | SQLite parameterised queries | 309–314 | `code_05_sqlite.png` | **SC-05**, **SC-07** — persistent scores for leaderboard |
| 6 | Error handling for invalid data | 126–128, 303–306 | `code_06_error_handling.png` | **SC-01**, **SC-02**, **SC-03/04**, **SC-05** — criteria still hold on bad input |

Checked: every code screenshot matches Appendix A / `Appendix_A_Source_Code.docx` line numbers and shows pure, comment-free code with external callouts only.

---

## Test evidence (Observed Results)

Tests follow the Criterion C plan (Chrome; `hr@gmail.com` / `hr12345`; files in `sample_cvs/`).

| Test ID | SC | Description | Test Data | Observed Results |
|---|---|---|---|---|
| T-01 | SC-01 | Valid login | hr@gmail.com / hr12345 | Redirected to Dashboard. |
| T-02 | SC-01 | Invalid password | wrong123 | Error: “Invalid email or password.” Stayed on login. |
| T-03 | SC-01 | Empty login fields | empty | Error: “Please enter both email and password.” |
| T-04 | SC-02 | Valid .txt upload | 01_Karolina_Nowak.txt | File accepted; Karolina Nowak appears. |
| T-05 | SC-02 | Invalid file type | resume.pdf | Error: “only .txt files are allowed.” Not stored. |
| T-06 | SC-02 | No file selected | none | Error: “No file selected.” |
| T-07 | SC-08 | 10+ uploads | 12 .txt files | 12 candidates present after upload. |
| T-08 | SC-03 | Add keyword | Python | Keyword Python appears in the list. |
| T-08b | SC-03 | Empty keyword | empty string | Error: “Keyword cannot be empty.” |
| T-09b | SC-04 | Duplicate keyword | python (duplicate) | Error: keyword already in the list. |
| T-11 | SC-05 | Match scores | 12 candidates + 5 keywords | Name and score shown for each candidate. |
| T-12 | SC-05 | Process, no candidates | none | Error: “No candidates to process.” No crash. |
| T-12c | SC-05 | Process, no keywords | candidates only | Error: “No keywords to match.” |
| T-13 | SC-06 | Sorting | 12 scores | Descending order (17, 14, 12, 9, 8, …, 0). |
| T-14 | SC-07 | Leaderboard | full workflow | Numbered list of 12 candidates with scores. |
| T-15 | SC-07 | Top 3 highlight | ≥4 candidates | Ranks 1–3 highlighted in green. |

### How effective was the testing strategy?

The strategy was effective for this product because it checked each success criterion with **normal**, **abnormal**, and **extreme** data in one table, then reused those same IDs under each technique. Normal cases (T-01, T-04, T-08, T-11, T-13–T-15) showed the main path works: login, upload, keywords, scores, sort, and top-three highlight. Abnormal cases (T-02, T-03, T-05, T-06, T-08b, T-09b, T-12, T-12c) showed the program fails safely with a flash message instead of crashing or storing bad data. The extreme case (T-07, 12 files) showed multi-upload still works at the top of the expected 10–50 range.

A concrete limitation remains: bubble sort is judged from the final on-screen order (T-13), not from a trace of every swap, so a faulty comparator that still produced a descending list by chance would be harder to spot. Another limitation is that persistence after logout/login is implied by the Match table design and Dashboard reload after Process, rather than listed as a separate formal test ID. Overall, the strategy is strong enough to confirm the six techniques for Criterion D, with those two gaps noted honestly.

---

## AI (LLM) acknowledgment

An AI coding assistant (LLM) helped with Flask setup, debugging some upload/validation edge cases, and drafting notes for this Criterion D write-up. The main algorithm choices (linear search and bubble sort), the SQLite design, and the final wording were reviewed and decided by me. The same acknowledgment is in a short note at the top of the development file `app.py`.

---

## Appendix reference

All excerpts refer to **Appendix A** — `docs/Appendix_A_Source_Code.docx` (from `APPENDIX_SOURCE_CODE.txt`) — cited as `See Appendix A: app.py, lines …`. Those line numbers match the printed `NNN | …` lines in the Word file 1-to-1. Screenshots in `docs/criteria_d/screenshots/` show the same pure appendix lines with external callouts only.
