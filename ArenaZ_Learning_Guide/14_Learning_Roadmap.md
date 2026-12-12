# 14 — Learning Roadmap

**Goal:** go from "I know a little Python" to "I can explain, demonstrate and modify ArenaZ".
**Total effort:** about **46 hours** of focused study, spread over 3 to 6 weeks.
**No chat needed:** every lesson is a section of this book. Work through it in order.

---

## 1. How the plan works

- Six levels, matching the book's structure.
- Each **session** is 60–120 minutes and ends with a small written output.
- Each session has: read → do → say → check.
- **Revision** happens on days 4, 8 and every Sunday, not at the end.
- Nothing here requires changing the project source. All practice is reading, shell queries, or work on a copy.

Legend: 📖 read · ✍️ do · 🗣️ say aloud · ✅ check

---

## 2. Level 1 — Programming foundations (10 hours)

| Session | Time | Read | Do | Output |
|---|---|---|---|---|
| 1.1 | 1h | Ch 00, sections 1–5 | Draw the folder map from memory | one page, hand-drawn |
| 1.2 | 1h | Ch 00, sections 6–9 | Write the 23 features in your own words | a list of 23 |
| 1.3 | 1.5h | Ch 02, variables → conditions | Ch 15 §4–8 exercises | 10 answered questions |
| 1.4 | 1.5h | Ch 02, loops → functions | Rewrite `next_power_of_two` from memory | working code |
| 1.5 | 1.5h | Ch 02, classes → exceptions | Explain `@property` and `self` aloud | 5-line summary |
| 1.6 | 1.5h | Ch 15 in full | Ch 13 exercises 1, 3, 5, 23 | four solutions |
| 1.7 | 1h | Ch 17 §1–5 | Read the seven table shapes | a table list |
| 1.8 | 1h | Ch 17 §6–12 | Explain `select_related` vs `prefetch_related` | 3 sentences |

**Checkpoint 1.** Without the book: name the Python types used in ArenaZ, explain `None` vs `0`, and write a loop that halves a number until it reaches 1.

---

## 3. Level 2 — Web foundations (8 hours)

| Session | Time | Read | Do | Output |
|---|---|---|---|---|
| 2.1 | 1h | Ch 03 §1–3 | Explain client, server, request, response | diagram |
| 2.2 | 1h | Ch 03 §4–7 | Trace `GET /teams/` end to end | one-page trace |
| 2.3 | 1.5h | Ch 07 §1–6 | Write a small HTML page by hand | one `.html` file |
| 2.4 | 1.5h | Ch 07 §7–12 | Rebuild the standings table markup | working markup |
| 2.5 | 1.5h | Ch 08 §1–7 | Explain the box model and flexbox | 5 sentences |
| 2.6 | 1h | Ch 08 §8–12 | Read `responsive.css` breakpoints | a breakpoint list |
| 2.7 | 0.5h | Ch 20, Cards 2 and 10 | Recite the request path | spoken |

**Checkpoint 2.** Explain to a friend why the browser asks for CSS files after the HTML arrives, and what `302` means.

---

## 4. Level 3 — Django foundations (10 hours)

| Session | Time | Read | Do | Output |
|---|---|---|---|---|
| 3.1 | 1h | Ch 03 §8–14 | Explain project vs app, MTV | 1 paragraph |
| 3.2 | 1h | Ch 03 §15–20 | Draw the URL resolution for three routes | diagram |
| 3.3 | 1.5h | Ch 04 §1–8 | List every field of every model | a table |
| 3.4 | 1.5h | Ch 04 §9–16 | Explain migrations and run `showmigrations` | command output saved |
| 3.5 | 1.5h | Ch 04, QuerySet section | Ch 13 exercises 3, 4, 6, 9 | four shell sessions |
| 3.6 | 1.5h | Ch 16 in full | Rewrite a template block from memory | template snippet |
| 3.7 | 1h | Ch 10 §forms and auth | Explain `cleaned_data` and CSRF | 5 sentences |
| 3.8 | 1h | Ch 03, auth section | Trace the login request | one-page trace |

**Checkpoint 3.** Given a URL, say which file, which function, which models and which template are involved, without looking.

---

## 5. Level 4 — ArenaZ internals (12 hours)

| Session | Time | Read | Do | Output |
|---|---|---|---|---|
| 4.1 | 1h | Ch 05, features 1–6 | Trace the homepage queries | a query list |
| 4.2 | 1h | Ch 05, features 7–12 | Explain the role system | a diagram |
| 4.3 | 1.5h | Ch 05, features 13–17 | Trace team create and player add | two traces |
| 4.4 | 1.5h | Ch 05, features 18–23 | Trace registration and approval | one trace |
| 4.5 | 2h | Ch 06 §1–6 | Work the bracket maths for 3, 5, 6, 8 teams on paper | a worked sheet |
| 4.6 | 2h | Ch 06 §7–12 | Work the standings for a 4-team bracket by hand | a hand-built table |
| 4.7 | 1.5h | Ch 09 | Trace 3 flows with real pk values | three traces |
| 4.8 | 1.5h | Ch 10 | Build your own method table | a reference page |

**Checkpoint 4.** On paper, generate the bracket for 6 teams and compute the final standings after you invent six scores. Then check your work in the shell.

---

## 6. Level 5 — Complete understanding (10 hours)

| Session | Time | Read | Do | Output |
|---|---|---|---|---|
| 5.1 | 1h | Ch 01 §16 | Use the index to find five features | five rows |
| 5.2 | 1h | Ch 01 §16 | Answer "which file does this?" for ten features | ten answers |
| 5.3 | 1.5h | Ch 11 §1–6 | List every access check in the project | a checklist |
| 5.4 | 1.5h | Ch 11 §7–12 | Write the gap list in your own words | a one-page audit |
| 5.5 | 1.5h | Ch 18 | Break a page on purpose, then read the traceback | a written diagnosis |
| 5.6 | 1.5h | Ch 18, tests section | Run the full test suite, read the output | saved output |
| 5.7 | 1h | Ch 08, responsive part | Resize the site at 1120/960/760/520 | notes per width |
| 5.8 | 1h | Ch 20, Cards 7–8, 12 | Recite the formulas and the security table | spoken |

**Checkpoint 5.** Name three real weaknesses and, for each, the file and the smallest fix.

---

## 7. Level 6 — Viva and practical mastery (6 hours)

| Session | Time | Read | Do | Output |
|---|---|---|---|---|
| 6.1 | 1h | Ch 12 groups A–B | Answer 30 questions aloud | a dot list of misses |
| 6.2 | 1h | Ch 12 groups C–D | Answer 30 questions aloud | a dot list |
| 6.3 | 1h | Ch 12 groups E–G | Answer 45 questions aloud | a dot list |
| 6.4 | 1h | Ch 13 | Finish exercises 13–22 on a copy | eight solutions |
| 6.5 | 1h | Ch 19 | Run the 10-minute demo twice | timed run |
| 6.6 | 1h | Ch 20 | Full cheat-sheet self-test | score out of 40 |

**Checkpoint 6.** Give the demo twice, once to a person and once to a recorder. Watch the recording and fix one habit.

---

## 8. Suggested calendars

### 8.1 Three weeks (2 hours a day, 6 days a week)

| Week | Days | Levels |
|---|---|---|
| 1 | 1–2 | Level 1, sessions 1.1–1.4 |
| 1 | 3–4 | Level 1, sessions 1.5–1.8 |
| 1 | 5–6 | Level 2, sessions 2.1–2.4 |
| 2 | 7–9 | Level 2 finish, Level 3 sessions 3.1–3.4 |
| 2 | 10–12 | Level 3 finish, Level 4 sessions 4.1–4.3 |
| 3 | 13–15 | Level 4 finish, Level 5 |
| 3 | 16–18 | Level 6, revision, demo |

### 8.2 Six weeks (1 hour a day)

Use the same order, one session per day, and put Sunday aside for the checkpoints and the dot list from Chapter 12.

### 8.3 Five days before a viva (crash plan)

| Day | Plan |
|---|---|
| −5 | Ch 00 + Ch 20 Cards 1–5 |
| −4 | Ch 04 + Ch 06 formulas |
| −3 | Ch 05 + Ch 09 traces |
| −2 | Ch 11 + Ch 12 (all groups, aloud) |
| −1 | Ch 19 demo, twice; Ch 20 self-test |

---

## 9. Revision schedule

| When | What | Time |
|---|---|---|
| End of each session | say the session's output aloud without notes | 5 min |
| Day 4 | re-answer the previous three sessions' questions | 20 min |
| Day 8 | redo one exercise from Level 1 and one from Level 3 | 30 min |
| Every Sunday | Ch 20 self-test, mark the misses | 30 min |
| Day before viva | Ch 12 dot list only, no new material | 45 min |

Spaced repetition beats rereading. Each return should be an **answer**, not a read.

---

## 10. Final preparation checklist

**Knowledge**

- [ ] I can draw the request path from memory.
- [ ] I can list all seven models and their key fields.
- [ ] I can explain the bracket maths for any team count.
- [ ] I can explain the standings formula and the sort keys.
- [ ] I can name five access checks and five security gaps.
- [ ] I can explain three request traces with real ids.

**Skill**

- [ ] I can run `check`, `test`, `shell` and `runserver` correctly.
- [ ] I can read a traceback and find the failing line.
- [ ] I can add a simple view, URL and template.
- [ ] I can use the file-to-feature index in under a minute.

**Delivery**

- [ ] My 10-minute demo is timed and practised twice.
- [ ] I have three honest limitations ready.
- [ ] I have one improvement proposal with a reason.
- [ ] I have a backup copy of `db.sqlite3` in another folder.

---

## 11. Common study mistakes

| Mistake | Better |
|---|---|
| Reading only | answer questions and write code |
| Skipping the maths | work Chapter 06 with a pencil |
| Memorising file names without jobs | use the file-to-feature index |
| Studying only the happy path | study validation and error paths |
| Leaving the demo to the last hour | practise it on day 3 of level 6 |
| Hiding project limits | state them; they show understanding |
| Changing the saved database to "test" | use `manage.py test` or a copy |

---

## 12. Where to go after this book

1. Add one feature from Chapter 13, exercise 32, on a copy, with a test.
2. Read Django's own tutorial for a second, different project.
3. Learn `select_for_update`, `PROTECT` and environment settings — the three fixes this project most needs.
4. Then learn testing properly: `TestCase`, `setUp`, `reverse()`, and fixtures.

The project is small enough to hold in your head. That is its best teaching feature.
