# Exception Flagger: Portfolio Write-up

**Video walkthrough (about 1 minute):** https://drive.google.com/file/d/1U-XLkYGxCsayPaizqCQdrSAPUsRUxZrb/view?usp=sharing
**Code:** https://github.com/kotebhakti30/exception-flagger

## 1. Project in plain English
Finance teams spend hours hunting for mistakes in spreadsheets. You give this website an expenses file and it highlights the rows a person should check: duplicates, blank cells, wrong date formats, negative amounts, unknown categories and unusually large amounts. It explains every flag and never changes the data itself. The file stays in your browser and is not uploaded.

## 2. Short write-up
**Problem.** Checking a spreadsheet for errors by hand is slow, and mistakes get missed.

**Approach.**
- Plain rule-based checks (no AI needed for detection) plus a robust outlier statistic for unusually large amounts.
- It also reports file-level problems: a misnamed column ("Amt " is read as "amount") and blank rows.
- Optional AI step (Groq, free tier): explains flagged rows and suggests fixes. The key is typed into the page each time and is never stored.
- Every flag is explained, and a person approves or rejects each suggestion. Decisions go into a downloadable JSON report.

**What failed or surprised me.** Real spreadsheets have structural mess as well as bad rows. A misnamed column and blank rows had to be handled so the tool didn't crash or hide errors. The tool also had to ignore the blank rows without counting them as errors.

**How I measured success.** I planted 20 known errors in a 104-row synthetic expenses file and counted how many were caught and how many clean rows were wrongly flagged.

## 3. Evidence of checking

| Check | Result |
|---|---|
| Planted errors caught | 20 of 20 |
| False alarms (clean rows flagged) | 0 |
| Misnamed column, blank rows, empty file, header-only file, unterminated quote | No crash |
| AI step with a mocked reply | Parsed correctly |
| Wrong key and empty key | Clear error message shown |

Flags in the sample file: 4 outliers, 4 missing values, 4 bad formats, 4 duplicates, 2 negative amounts, 2 invalid categories.

**Limits of this test.** I wrote both the planted errors and the detector, so 20 of 20 is a weak test on its own. The next step is a second, differently messy file that I didn't design the checks around.

**Where it was wrong and what I changed.** Nothing failed on this file, so there is no fix to report yet. I will add the results of the second file here.

## 4. Responsible use
- **Personal data:** none. The data is synthetic, and the page tells the user to use synthetic or non-personal data. The AI step sends only flagged rows, only when the user clicks the button.
- **Sources cited:** not applicable, because the tool checks the user's own file. Each flag shows the rule that triggered it.
- **Human approval:** nothing is auto-corrected. A person reviews every flag and every AI suggestion before any change.

## 5. Clear communication
The video shows: upload (or use the sample file), the summary note, filtering the table by problem type, the duplicates, the optional AI explanation, and the 20 of 20 result.

## 6. Next steps
- Test on a second, differently messy file.
- Record what the AI step got wrong when I try it with a real key.
