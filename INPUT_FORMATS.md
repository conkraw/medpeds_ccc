# Upload formats

The supplied Med/Peds Resident Semi-Annual Review is built into the app as an output form. Enter its answers under Yearly progress > Semi-annual review questions. Its essential evidence comes from the existing supported uploads and yearly entries below. The form does not require another PDF upload.

CCC letters use the bundled Word templates in templates/ccc_letters. The selected checkpoint's Med-Peds CCC review fills CCC_Text. Select Concerns or No concerns for the letter. All four templates must remain in the deployed application folder.

Use supported original New Innovations exports directly. One file is enough. Select the appropriate upload area, process the file, review the matched residents and save the results.

Residents are matched by name or a saved alias. You do not need to create a New Innovations resident ID or a REDCap record ID. Existing optional source IDs are recognized where available.

## File types and limits

The app supports CSV, TSV, TAB, XLSX, binary XLS, and New Innovations HTML tables saved with an XLS extension. TAB exports can be UTF-16. Text-based milestone PDFs are also supported.

Each file can be up to 15 MB. A batch can contain up to 100 files and 60 MB total. Tabular limits are 100,000 data rows, 400 columns and 30 sheets/tables. Expanded XLSX content is limited to 100 MB. Milestone PDFs may have up to 150 pages.

Excel formulas are not executed. The reader uses saved cell values. Check warnings when a workbook contains formulas.

## Supported report categories

| Report | Recognized source fields or layout |
| --- | --- |
| Evaluations | Last Name, First Name, Subject Status, Evaluator, Start Date, Subject Rotation, Session Name, Question, Response, Comment and Overall Comments, with native evaluation IDs when available. |
| Older processed evaluations | Subject Name, Session Date, Session, Evaluator Name, Overall Comments and available question fields. |
| Self-assessments | Subject Name, source dates, Date Completed, evaluator/session fields and numbered Question, Response and Comment triplets. |
| Milestone spreadsheets | resident_name, milestone, value, specialty and a date or report period, with training_year when supplied. The notebook's all_resident_milestones.csv is supported. |
| New Innovations milestone PDFs | Labeled Program Subcompetency for Residents grids with the resident, specialty, training year and report dates. |
| Pediatrics crosswalk PDFs | General Pediatrics EPAs and Milestones Crosswalk, with the name, FALL/SPRING, PGY and recommendations table on page one. |
| EPA Tracker scores and comments PDFs | Competency scores and rotation comments, with the resident and 22 recommendation values on page one, followed by Comments by rotation with evaluator, completion date and original comment text. Upload through the milestone area. |
| Procedures | ResidentLastName, ResidentFirstName, DatePerformed, ResidentStatus and Procedure, with optional source identifiers. |
| Conferences | Person, Category, Status and % Attended, with the actual reporting period. |
| Duty hours | Name, Start, End, Hours and Work Type, or the supported hierarchical report with PGY/resident headings. |
| Duty-hour concerns | Name, Status, Log Date, Rule, Description, Comments, Rotation and Work Type. |

Headers are normalized for capitalization, surrounding spaces and common punctuation differences. The first 40 rows are checked for a tabular header.

## Resident filtering and duplicate handling

Evaluation and milestone imports save only entries assigned to the Administration roster. Exact names and saved aliases match automatically. Compatible middle-name variations can be suggested for review, but suggestions do not assign a resident until the user selects one.

Every unmatched source name has an override. Names that appear to match the roster are shown for confirmation. Other names start as Skip these entries under Match or override skipped names. Choose an existing roster resident there to include a different spelling, or leave entries from other programs skipped. The same selection applies to all milestone scores and evaluation comments under that source name.

Remember confirmed name variations for future uploads saves the source spelling as a resident alias with the import. A later upload recognizes that spelling automatically. If every record is already saved, Save name matches can persist the alias alone. Neither an alias-only save nor a duplicate-only import changes existing evidence or its upload dates. Failed saves leave both the saved aliases and evidence unchanged until a successful retry.

First names alone, surnames alone and ambiguous suggestions are not used for automatic assignment. Conflicting saved aliases are flagged before saving. Other names used in exports in Administration remains available for editing aliases directly.

Exact saved entries are skipped. Reuploading a file can add a resident whose rows were previously omitted, without adding the already saved records again. Changed evidence is identified for review.

Question-per-row evaluation files are grouped into logical evaluations using a native evaluation ID when available, plus resident and source context. Without an ID, the reader uses form, evaluator, rotation and dates and displays a warning. Distinct question responses and comments remain preserved. Identical repeated question rows within one evaluation are removed.

A file with parsing errors cannot be saved. Other readable files in the selected batch can still be processed.

## Dates and specialties

Completion dates are used when available, followed by the relevant source event or reporting date. Source rotation dates are retained. A report cutoff determines which dated evidence is available to the committee.

Fallback dates apply only when required dates are absent from the source. They do not limit historical imports. If neither the source nor the upload supplies a valid date, the file cannot be accepted.

Use the appropriate Medicine or Pediatrics upload area. For mixed tabular files, recognized specialty fields can identify each row. In the CCC evaluation summaries, PEDS/pediatric rotations are placed in Pediatrics and other named rotations in Medicine according to the app's existing classification rules.

Medicine and Pediatrics milestone code sets remain separate.

## New Innovations milestone grids

The PDF must contain selectable text and a supported labeled milestone grid. The reader pairs each code with the score beneath its label. It checks the selected specialty and expected number of codes.

The resident's printed training year and report dates are retained. A printed generation date can identify a snapshot available before the configured annual period ends, allowing current midyear scores to appear without waiting until the following June.

Unassessed values remain unassessed. Zero is a score. Ambiguous names, conflicting cells, missing codes or invalid values require correction before import.

## Pediatrics EPA-to-milestone crosswalk

For the General Pediatrics EPAs and Milestones Crosswalk format, the reader:

- Reads the resident name, season and PGY from page one.
- Reads only that page's recommendations table.
- Saves the largest endpoint of an explicit range, so 2–3.5 becomes 3.5.
- Preserves standalone values, including zero.
- Assigns FALL to Midyear and SPRING to Year end for the printed PGY.
- Checks all 22 labeled milestones before accepting the file.

The later explanation and EPA-input pages do not supply milestone scores.

These PDFs have no printed calendar date. Set Fallback period ends to the assessment date you want assigned. The date defaults to today. Use the actual historical date you intend for an older assessment.

Each crosswalk is stored as a snapshot on that selected end date, with an explicit fallback marker. The original selected upload range is retained only as provenance. A cohort-wide fallback start date therefore does not exclude a younger resident's milestone scores from the report.

A current FALL PGY2 crosswalk appears in the PGY2 MY milestone row. Finalized reviews retain the snapshots saved when they were finalized.

## EPA Tracker competency scores and rotation comments

The milestone upload area also accepts the EPA Tracker PDF titled Competency scores and rotation comments. It reads the resident name, PGY, season and all 22 milestone recommendations from page one. The highest endpoint of a range is saved, with single values and zero retained.

The reader follows Comments by rotation across every page. It keeps comments that continue onto the next page and collects the written comments within each evaluation. Question headings and wrapped question wording remain source metadata rather than Word comment text. Repeated page headers, footers, recommendation explanations, source filenames and printed evaluation references are excluded from the Word comments.

The file creates milestone records and, when comments are present and selected, evaluation records. The latter use each evaluation's completion date. An explicitly labeled session date can be used when completion is unavailable. The report's overall comment window is retained as provenance and does not replace those evaluation dates.

The recommendation scores do not have an assessment date printed in this format. They use the selected Fallback period ends as a point snapshot, marked as a fallback. The comment window does not establish when the milestone recommendation was assessed.

An explicit no-evaluations message produces a warning and a score-only import. It is not saved as an evaluator comment. Roster matching and encrypted storage follow the existing upload workflow for both record categories.

PDF evaluation references are namespaced separately from optional New Innovations IDs. Repeated PDF evaluations are checked for duplicates and revisions, even when the PDF reporting window changes. Exact automatic matching between a PDF and its underlying TAB evaluation is not guaranteed. Clear Include rotation comments from EPA Tracker PDFs if those comments were already imported from TAB files and only the scores are needed.

The CCC summary uses the existing specialty evaluation tables for these comments. The source rotation determines Medicine or Pediatrics using the current classification rules. Supported resident-on-resident session names keep the evaluator anonymous. Comments are also available for manual selection in the Evaluation flagger, without treating milestone recommendation scores as ratings of that individual evaluation.

## Other milestone PDFs

A text-based PDF with an identifiable resident and explicit code/scalar rows can also be read. Unsupported layouts, scanned images and ambiguous number sequences need a structured milestone spreadsheet.

Use templates/milestones.csv when a source cannot be read reliably. Enter one code per row with the resident, specialty, score and dates. Use x or not assessed for an unassessed value. Do not enter zero to represent missing information.

## Templates and examples

templates/ contains blank CSV headers for the report categories and roster. examples/ contains fictional practice data using Alex Example.

Use ISO dates such as 2026-09-30. Duty shifts should include complete dates and times. Additional self-assessment question triplets can be added by increasing their question number.

The roster template requires name and start_date. Optional columns include graduation_date, coach_name, status and aliases. Separate multiple aliases with a semicolon. Existing optional external_id columns remain supported.

The standardized long format can represent a source summary with record_mode set to snapshot and its actual period_start and period_end. Conference percentages and cumulative counts retain that coverage. They are not summed with overlapping snapshots or prorated into smaller report windows.

## Clinic visit count PDFs

Upload the Med Peds Clinic List PDF under Upload files > Clinic visit counts
or Yearly progress > Upload clinic counts for all residents. The table must
have resident names followed by Checked Out Visits - Adult, Checked Out
Visits - Pediatric and the total Checked Out Visits columns. Native text and
image-based PDFs are supported, up to 15 MB and five pages. Image reading
requires the Tesseract system packages included in packages.txt.

The parser removes credential-only name segments such as MD and DO and
retains the surname, given name and middle names for matching. The preview
allows manual resident selection and remembered aliases. It does not guess
an identity from a similar name.

Confirm the reporting cutoff. An unambiguous date in the filename is a
suggestion only. Dashboard slicer values are not used as the date range.
The selected date and saved training dates determine the residency year.

Adult and pediatric counts are separate completed-visit totals. Zero is a
valid count. Missing or uncertain readings can be corrected before saving.
The printed total checks the arithmetic but is not used to invent either
count. No-shows, cancellations and checked-out visit days are excluded.

Saved counts populate the existing yearly clinic fields and report tables.
They are dated snapshots, not increments. Repeat uploads are idempotent.
Older reports can add history without replacing newer recorded totals or
changing finalized review snapshots. Original PDFs are not retained in the
encrypted archive.

## Yearly entries and report output

In Yearly progress, choose the residency year and Midyear or End of year to enter Overall impression, Areas for growth, Patterns over time and Med-Peds CCC review. Save review notes stores these in that resident's existing CCC checkpoint. A blank field stays blank in the Word summary. Numeric milestone recommendations are not narrative review text.

Enter exam results, clinic totals and observed encounters directly in Yearly progress, or use the clinic PDF upload for the visit totals. Set Progress recorded through to the date represented by manual values. The PDF upload has its own Clinic counts through date. Blank remains unrecorded and zero remains an entered value.

The CCC summary uses the notebook-based tables. Medicine and Pediatrics evaluation summaries start on separate pages. Evaluation comments omit question prompts and Comment prefixes. Resident-on-resident evaluator names are suppressed for the supported peer evaluation session names.

The Evaluation flagger lets you select comments for a separate page after the specialty summaries. That page includes the evaluator, specialty designation and selected text without the triggering scores.

Current reports default from the resident's start date through today. Saved reviews use their own period, and Final reviews use their preserved data. Word files are ordinary editable DOCX files. Report preview converts the generated Word file to PDF.

Print meeting packet combines selected CCC summaries into one PDF ordered by PGY and surname. Current dashboard reports use the chosen cutoff and each resident's start date, or an optional shared start. Saved CCC reviews use the explicitly selected review's dates and PGY. Every selected resident must have a complete report before the combined PDF is offered. Optional duplex padding adds blank pages between residents, and the app's page ranges refer to each resident's report pages.

