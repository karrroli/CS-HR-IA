# Criterion D Development

This section shows the main techniques I used to build the Candidate Matcher. For each technique I show a short piece of code, explain what it does, say why I chose it, link it to a success criterion, and say how I tested it. The full source code is in Appendix A (`docs/Appendix_A_Source_Code.docx`). The line numbers below match that appendix. Appendix A has no comments. On the screenshots I added yellow labels next to the important lines so it is easy to see what each part does.

---

## 1. Password hashing and login

![Login / password hashing code excerpt](criteria_d/screenshots/code_01_login_hash.png)

*See Appendix A, lines 39–40 and 134–138.*

The code above hashes the HR password before it is stored in SQLite, and checks it again at login. `generate_password_hash("hr12345")` turns `"hr12345"` into a long scrambled string, so the real password is never saved as plain text. Then `db.execute("INSERT INTO User (email, password_hash) VALUES (?, ?)", ...)` stores the email and the hash. At login, `check_password_hash(user["password_hash"], password)` compares the typed password with the stored hash. If the email is missing or the password is wrong, `flash("Invalid email or password.")` is shown and the user stays on the login page. If the match is successful, `session["user_id"] = user["user_id"]` remembers who is logged in.

I thought about saving the password as normal text, or sending the password again on every page. I did not save it as normal text, because anyone who opened the database file would see `hr12345`. I also did not send the password on every page, because the password would travel more often and could stay in the browser. Instead I use `generate_password_hash()` and `check_password_hash()`, and after login I only keep `session["user_id"]`. This is enough for one HR user, because the database stores a scrambled password and the program remembers who is logged in.

This technique is needed for SC-01, because HR can log in with an email and password. If `check_password_hash()` failed, a correct password would not open the dashboard.

I tested this technique with T-01, T-02 and T-03. A correct login with `hr@gmail.com` / `hr12345` opened the Dashboard. A wrong password `wrong123` showed “Invalid email or password.” Empty boxes showed “Please enter both email and password.”

---

## 2. File reading and upload validation

![File upload validation code excerpt](criteria_d/screenshots/code_02_file_upload.png)

*See Appendix A, lines 190–205.*

The code above shows how LinkedIn text enters the system. `request.files.getlist("files")` receives one or many files in one submission. The code checks that a file was selected (`files[0].filename == ""`), then that each name ends with `.txt` using `file.filename.lower().endswith(".txt")`. Invalid types are rejected with a flash message and are not stored. Empty files are also rejected after `.read()`. For a valid file, `file.read().decode("utf-8", "ignore")` loads the text and the candidate name is taken from the first line with `resume_text.strip().split("\n")[0]`. `find_contact(resume_text)` then stores the first word that contains `@` as the contact.

I thought about using PDF files or a LinkedIn API. I did not use PDF, because it needs extra libraries and copied profiles often do not read well. I did not use a LinkedIn API, because my client would need extra login details and internet access that this project does not need. Simple `.txt` files are enough, because the client can copy the profile text and I only expect about 10–50 candidates. `getlist("files")` plus the `.txt` check lets HR upload many files at once and refuse a file that is not `.txt`, so a wrong file is not saved.

This technique is needed for SC-02, because HR can upload LinkedIn `.txt` files, the name is taken from the first line and the email is stored as the contact, and for SC-08, because the program handles 10 or more `.txt` uploads in one selection. `getlist("files")` is what makes the multi-file upload possible. The phone number is not stored as the contact, because `find_contact()` only looks for a word with `@`.

I tested this technique with T-04, T-05, T-06 and T-07. T-04 with `01_Karolina_Nowak.txt` accepted the file and showed the name Karolina Nowak. The Contact column showed `karolina.nowak@gmail.com`. The phone number `+48 600 111 222` in the same file was not shown. T-05 with `resume.pdf` showed “only .txt files are allowed.” and did not store the file. T-06 with no file selected showed “No file selected.” T-07 with 12 `.txt` files produced 12 candidates.

---

## 3. Linear search for match scoring

![Linear search scoring code excerpt](criteria_d/screenshots/code_03_linear_search.png)

*See Appendix A, lines 90–97.*

The code above is the matching algorithm `get_score(resume_text, keyword_list)`. First `clean_words(resume_text)` turns the resume into lower-case words and removes punctuation, so `"Python,"` and `"python"` match. Then a nested loop compares every resume word with every keyword, using `for word in words` and `for keyword in keyword_list`. If `word == keyword.lower().strip()`, the code does `score = score + 1`. The final score is stored in the Match table and shown next to the candidate name.

I thought about binary search or an NLP library. Binary search needs a sorted list, but the words in a resume are not sorted, so it would not work here. An NLP library would hide the algorithm, and I only have five keywords, so I do not need it. Linear search in `get_score()` uses nested loops and checks every resume word against every keyword. In my notes, nested loops are O(n²), so if the input grows, the number of checks grows faster. I only have about five keywords and a few hundred words, so this is still fast enough for about 10–50 candidates. I can also explain this score to my client, because it is just a count of matching words.

This technique is needed for SC-05, because after Process a match score is shown next to each scored candidate. Without `get_score()`, Process would have nothing useful to save or display.

I tested this technique with T-11. With 12 candidates and 5 keywords, the program showed a name and score for each candidate, including a score of 0. That result shows that the nested loops in `get_score()` produce the displayed scores.

---

## 4. Bubble sort for the leaderboard

![Bubble sort ranking code excerpt](criteria_d/screenshots/code_04_bubble_sort.png)

*See Appendix A, lines 99–108.*

The code above ranks candidates with `bubble_sort(candidate_list)`. Nested loops compare neighbours, using `left = candidate_list[j]` and `right = candidate_list[j + 1]`. If `left[3] < right[3]`, the code swaps them, so the list ends highest to lowest. The dashboard shows this list and highlights the first three rows in green with the `top-three` CSS class.

I thought about using Python’s `sorted()` or merge sort. I did not use `sorted()`, because the leaderboard must order candidates by match score, and bubble sort does that by comparing two scores with `left[3] < right[3]` and putting the higher score first. I did not use merge sort, because it needs extra lists, and I only sort about 10–50 candidates. Bubble sort compares neighbours and swaps them if `left[3] < right[3]`. This is O(n²), so if the list grows, the number of comparisons grows faster. For this small list of about 10–50 candidates it is fast enough, and it does not need much extra memory. After sorting, the leaderboard shows the highest score first, so the top three highlight is correct.

This technique is needed for SC-06, because candidates are sorted from highest to lowest match score using bubble sort, and for SC-07, because the final leaderboard highlights the top three candidates.

I tested this technique with T-13, T-14 and T-15. T-13 showed descending scores from 17 to 0. T-14 showed a numbered leaderboard of 12 candidates. T-15 highlighted ranks 1–3 in green.

![Sorted leaderboard with top three highlighted](criteria_d/screenshots/test_T14_leaderboard.png)

*The figure above shows the leaderboard after Process for T-13, T-14 and T-15. The top three rows are green, and scores go from 17 down to 0. This is evidence for SC-06 and SC-07.*

---

## 5. SQLite parameterised queries

![SQLite parameterised query code excerpt](criteria_d/screenshots/code_05_sqlite.png)

*See Appendix A, lines 309–314.*

The code above runs when Process is clicked. Old Match rows for the job are deleted with `db.execute("DELETE FROM Match WHERE job_id = ?", (job["job_id"],))`. Then each score is inserted with `db.execute("INSERT INTO Match (cand_id, job_id, match_score) VALUES (?, ?, ?)", (candidate["cand_id"], job["job_id"], score))`. The `?` placeholders are filled with `cand_id`, `job_id` and `match_score`. `db.commit()` saves the changes so scores remain after the browser is closed.

I thought about building the SQL command by joining text together, for example `"..." + score`, or using a separate database server. I did not join the text, because a strange value could break the command or change the SQL. I did not use a separate server, because this program is for one HR user on one computer. SQLite is one file and does not need another program running. Using `?` placeholders is safer, because the score is put into the command as a value and is not glued into the text. After Process, `db.commit()` keeps the scores saved even if the browser is closed.

This technique helps SC-05 and SC-07, because the scores must still be there after Process. `get_score()` and `bubble_sort()` make and order the scores, and this database save keeps them so the leaderboard can show each name and score.

I tested this technique after T-11 and T-14. Scores remained on the Dashboard after Process. If the `INSERT` with `?` or `db.commit()` failed, the leaderboard would be empty. The scored leaderboard shows that this save works.

---

## 6. Error handling for invalid data

![Error handling code excerpt](criteria_d/screenshots/code_06_error_handling.png)

*See Appendix A, lines 126–128 and 303–306.*

The code above is used across login, upload, keywords and Process. If `email == "" or password == ""`, the code uses `flash("Please enter both email and password.")` and stays on the login page. If Process is clicked with no candidates, `len(candidates) == 0` shows `flash("No candidates to process. Upload some .txt files first.")`. If there are no keywords, `len(keyword_list) == 0` shows `flash("No keywords to match. Add at least one keyword first.")`. Empty fields, wrong passwords, non-`.txt` files, empty or duplicate keywords, and Process with missing data all show a flash message instead of crashing. File reading is also in `try/except` so a broken file does not stop the whole upload loop.

I thought about letting Python show a long error crash, or showing no message at all. A crash message is not useful for an HR user. No message is also bad, because the user would not know if Upload or Process did anything. Instead I use `flash(...)` and then stop that action with `return` or `continue`. The user stays on the same page and can see what went wrong. This also lets me test wrong input in Criterion C.

This technique protects SC-01, SC-02, SC-03 / SC-04 and SC-05 when input is wrong. That includes empty or wrong login, bad files, empty or duplicate keywords, and Process with missing data.

I tested this technique with T-02 and T-03 for login errors, T-05 and T-06 for upload errors, T-08b and T-09b for keyword errors, and T-12 and T-12c for Process with no candidates or no keywords. All of these tests showed the expected flash message and no crash.

![Invalid PDF rejected](criteria_d/screenshots/test_T05_invalid_pdf.png)

*The figure above shows wrong input. Uploading `resume.pdf` shows “only .txt files are allowed” in T-05. This protects SC-02.*

![Empty keyword rejected](criteria_d/screenshots/test_T08b_empty_keyword.png)

*The figure above shows wrong input. An empty keyword shows “Keyword cannot be empty” in T-08b. This protects SC-03.*

![Invalid login](criteria_d/screenshots/test_T02_invalid_login.png)

*The figure above shows wrong input. A wrong password shows “Invalid email or password” in T-02. This protects SC-01.*

---

## Teacher check of technique, appendix and success criteria

| # | Technique | Appendix A lines | Screenshot | Success criteria link |
|---|---|---|---|---|
| 1 | Password hashing and login | 39–40, 134–138 | `code_01_login_hash.png` | SC-01, email and password login |
| 2 | File reading and upload validation | 190–205 | `code_02_file_upload.png` | SC-02 and SC-08, `.txt` upload, name and email contact, and 10+ files |
| 3 | Linear search scoring | 90–97 | `code_03_linear_search.png` | SC-05, match score after Process |
| 4 | Bubble sort leaderboard | 99–108 | `code_04_bubble_sort.png` | SC-06 and SC-07, sort and top-three highlight |
| 5 | SQLite parameterised queries | 309–314 | `code_05_sqlite.png` | SC-05 and SC-07, saved scores for the leaderboard |
| 6 | Error handling for invalid data | 126–128, 303–306 | `code_06_error_handling.png` | SC-01, SC-02, SC-03/04 and SC-05, criteria still hold on bad input |

I checked that every code screenshot matches Appendix A line numbers and shows code with no comments. Yellow labels sit next to the code.

---

## Job requirements on the Dashboard

In this program, job requirements are skill keywords. The Dashboard has one New keyword box and a list of up to five keywords. There are no separate fields for years of experience or relevant education. Adding a keyword is how HR fills in a requirement for SC-03. Changing a keyword, deleting it and adding it again is how SC-04 is checked. After Save, Delete or Add keyword, the Dashboard reloads and shows the updated list.

I tested this with T-08, T-09 and T-10. T-08 added Python and Python appeared in the list. T-09 added Flask and Communication, changed Flask to Flask framework, and deleted Communication. After each action the Dashboard showed the updated list. T-10 added Git, and Git was still in the list after the Dashboard was opened again. The product video also shows a keyword being saved, deleted and added back. In that video Teamwork was saved with the same text.

T-09 showed that Flask framework can be saved. `get_score()` compares single words, so a keyword with a space does not add to the match score. The later scoring tests used the single word Flask.

## Test evidence and Observed Results

Tests follow the Criterion C plan. I used Chrome, `hr@gmail.com` / `hr12345`, and files in `sample_cvs/`.

| Test ID | SC | Description | Test Data | Observed Results |
|---|---|---|---|---|
| T-01 | SC-01 | Valid login | hr@gmail.com / hr12345 | Redirected to Dashboard. |
| T-02 | SC-01 | Invalid password | wrong123 | The message “Invalid email or password.” appeared and the user stayed on login. |
| T-03 | SC-01 | Empty login fields | empty | The message “Please enter both email and password.” appeared. |
| T-04 | SC-02 | Valid .txt upload | 01_Karolina_Nowak.txt | File accepted. Karolina Nowak appears and the Contact column shows karolina.nowak@gmail.com. The phone number +48 600 111 222 is not shown. |
| T-05 | SC-02 | Invalid file type | resume.pdf | The message “only .txt files are allowed.” appeared and the file was not stored. |
| T-06 | SC-02 | No file selected | none | The message “No file selected.” appeared. |
| T-07 | SC-08 | 10+ uploads | 12 .txt files | 12 candidates present after upload. |
| T-08 | SC-03 | Add keyword | Python | Keyword Python appears in the list. There is no field for years of experience or education. |
| T-08b | SC-03 | Empty keyword | empty string | The message “Keyword cannot be empty.” appeared. |
| T-09 | SC-04 | Add, change and delete requirements | Add Flask and Communication; change Flask to Flask framework; delete Communication | Both keywords appeared. Flask framework was shown after Save. Communication was removed. The Dashboard reloaded after each action. |
| T-09b | SC-04 | Duplicate keyword | python (duplicate) | The message that the keyword is already in the list appeared. |
| T-10 | SC-04 | Requirement stays after reload | Git | Git was still in the keyword list after the Dashboard was opened again. |
| T-11 | SC-05 | Match scores | 12 candidates + 5 keywords | Name and score shown for each candidate. |
| T-12 | SC-05 | Process, no candidates | none | The message “No candidates to process.” appeared and the program did not crash. |
| T-12c | SC-05 | Process, no keywords | candidates only | The message “No keywords to match.” appeared. |
| T-13 | SC-06 | Sorting | 12 scores | Scores were in descending order from 17 to 0. |
| T-14 | SC-07 | Leaderboard | full workflow | Numbered list of 12 candidates with scores. |
| T-15 | SC-07 | Top 3 highlight | at least 4 candidates | Ranks 1–3 highlighted in green. |

### How effective was the testing strategy?

The testing was useful because I checked normal, wrong and larger input. Normal tests T-01, T-04, T-08, T-09, T-10, T-11 and T-13 to T-15 showed that login, upload, keywords, scores, sorting and the top three work. T-09 and T-10 showed that a requirement can be changed, deleted and kept after the Dashboard is opened again. Wrong-input tests T-02, T-03, T-05, T-06, T-08b, T-09b, T-12 and T-12c showed a clear `flash()` message and no crash. The larger test T-07 with 12 files showed that `getlist("files")` can upload many files at once.

There are four limits. I checked `bubble_sort()` from the final order on the screen in T-13, not from every swap. I also did not make a separate test for logout and login, although the scores stay on the Dashboard after Process because of `db.commit()`. T-04 showed the email contact, and the phone number in the same file was not extracted. Job requirements were entered as keywords, and there were no fields for years of experience or education.

---

## AI (LLM) acknowledgment

An AI coding assistant (LLM) helped with Flask setup, difficult upload checks, and notes for this Criterion D section. The main algorithm choices, linear search in `get_score()` and bubble sort in `bubble_sort()`, the SQLite design, and the final wording were reviewed and decided by me.

---

## Appendix reference

All excerpts refer to Appendix A (`docs/Appendix_A_Source_Code.docx`) and are cited as “See Appendix A, lines …”. Those line numbers match the printed lines in the Word file. Screenshots in `docs/criteria_d/screenshots/` show the same appendix lines, with yellow labels next to the code.
