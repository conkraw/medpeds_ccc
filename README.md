# Med-Peds CCC dashboard

Complete package version 1.8.2, December 10, 2026.

This complete deployment package includes the resident dashboard, encrypted GitHub storage, Word reports, PDF previews, evaluation comment selection, and the updated Pediatrics milestone importer. EPA Tracker reports titled Competency scores and rotation comments can now supply both scores and written evaluation comments through the milestone upload area.

## Updating your existing app

Start with START_HERE.txt. Upload this package's files into the existing app repository, preserving their folders. Deploy app.py.

Keep your current Streamlit Secrets, GitHub data repository, branch, data path, encryption key and password hashes unchanged. Existing encrypted records remain in that data repository. Do not run the first-time setup helper or create an empty dashboard when updating an app that already has saved records.

The package contains application code and fictional examples. It does not contain your resident data or account credentials.

After committing the files, reboot the Streamlit app and refresh your browser. Include packages.txt in this update. It adds Tesseract for reading image-based clinic PDFs. The first restart may take longer while the system packages are installed.

## Screens and workflow

| Screen | Purpose |
| --- | --- |
| Program dashboard | Review the resident roster, evidence counts and latest evaluation updates. |
| Upload files | Add whichever Medicine, Pediatrics or administrative reports are available, then process and save the matched entries. |
| Yearly progress | Upload clinic visit counts for the roster, copy evaluation comments for AI analysis, and enter review notes, exam results and observed encounters for PGY1 through PGY4. |
| Resident review | Review evidence and milestone history, then document a dated CCC checkpoint. |
| Evaluation flagger | Review low ratings and choose written comments for the CCC summary. |
| Word reports | Prepare a CCC summary, semi-annual resident review or CCC letter for one resident or a group. |
| Print meeting packet | Choose residents and a CCC summary or semi-annual review, then download one printable PDF grouped by PGY. |
| Report preview | View a generated Word report as a PDF and download either format. |
| Administration | Manage residents and aliases, exclude incorrect uploads, back up or restore encrypted data, and download templates. |

One upload is enough. Leave the other upload areas empty. Readable files can be processed even when another selected file cannot be read.

Only evaluation and milestone entries assigned to your Administration roster are saved. You do not need to create a New Innovations ID or REDCap record ID.

If a report uses a middle name or another spelling, choose the existing resident in the upload preview. Possible middle-name matches are suggested for confirmation. Other unrecognized names start as skipped and can be assigned under Match or override skipped names. Leave entries from other programs skipped.

Leave Remember confirmed name variations for future uploads checked to save the selected source spelling with the resident. Later uploads match that spelling automatically. This keeps the resident's display name and existing records in place. If the evidence is already saved, Save name matches can remember a new spelling without adding duplicate evidence or changing upload timestamps. A name already assigned to another resident must be corrected before it can be remembered.

You can also manage saved spellings under Other names used in exports in Administration.

The app detects duplicate entries. Later uploads add new evidence, including historical exports. Reuploading a previously partial file can add newly matched residents without adding the saved entries again. Confirm changed evidence when the preview asks.

Up to 100 files and 60 MB total can be processed in a batch, with a 15 MB limit for each file. The app saves matched parsed records through encrypted storage. It does not retain whole original exports from new uploads.

Read INPUT_FORMATS.md for supported inputs and date handling.

## Upload clinic visit counts

Open Upload files > Clinic visit counts, or Yearly progress > Upload clinic counts for all residents. Add the Med Peds Clinic List PDF and select Read clinic counts.

The preview reads the Checked Out Visits - Adult and Checked Out Visits - Pediatric columns. The printed total helps check those two values. No-shows, cancellations and visit-day counts are not imported. The numbers represent completed visits, not a count of unique patients.

Check Clinic counts through. A single date in the filename is proposed when available. The date slicer displayed inside the dashboard does not establish the report's cutoff. Choose the date represented by the totals.

Existing names and saved aliases match automatically. Choose the resident for an unmatched name, including middle-name differences, or skip the row. Confirmed name variations can be remembered. The reporting date selects the residency year, with existing saved year dates taking priority for off-cycle or repeated years.

Correct any numbers in the preview. Rows with uncertain image readings require a visual check and a Reviewed selection before saving. Show uploaded clinic report displays the source beside the workflow. Select Save clinic counts to save all included residents together.

The counts fill the existing adult and pediatric clinic fields in Yearly progress, CCC summaries and semi-annual reviews. They replace the counts for their reporting date, rather than adding to earlier totals. Reuploading the same counts and date does not duplicate them. An older report preserves newer recorded counts and adds the earlier history. Exam results, observed encounters and finalized review snapshots remain intact.

The reader supports text PDFs and image-based exports, up to 15 MB and five pages. The image reader runs locally on the app server. Only the reviewed totals, confirmed names and a small import record are saved, not the original PDF. Reviewers and administrators can use the upload in Yearly progress.

## Yearly progress and CCC reviews

Choose the resident and residency year, then choose Midyear or End of year. Enter Overall impression, Areas for growth, Patterns over time and Med-Peds CCC review. Select Save review notes to keep the changes. Each resident, residency year, academic year and checkpoint has its own notes.

### Semi-annual resident review

Open Semi-annual review questions for the selected checkpoint. The six sections and 20 questions follow the supplied New Innovations Med/Peds Resident Semi-Annual Review. Save semi-annual review stores the answers with that same CCC checkpoint. The four final narrative fields share the existing review notes, so edits in either form appear in both after saving.

In Word reports or Report preview, choose Semi-annual review. This replaces the former Progress report option. Every question appears in the report, followed by available supporting evidence and the saved response. Medicine and Pediatrics milestone results remain separately labeled. ITE results appear under board preparation, adult and pediatric clinic tallies under clinic volume, procedures under procedural experience, and work-hour records under workload concerns. The final question includes the four saved narratives and action plan.

Yes/No answers and the progression assessment start blank. Evidence does not automatically choose an answer. New checkpoints start with blank answers, and a blank field in the latest saved review does not pull text from an older review. Select a specific saved review to export that checkpoint, including its preserved evidence if finalized.

Question 4 now shows the saved Overall impression from the CCC summary directly below the strengths question, followed by the existing Question 4 notes. The selected checkpoint supplies the text in the form. Current reports use the same latest eligible review as the CCC summary, while explicitly selected and finalized reviews use their own saved text. If Overall impression is blank, this supporting section stays blank. The addition appears in the form, Word export, PDF preview and semi-annual meeting packets.

Question 11 now includes the Duty Hours Summary and Duty Hour Deep Dive from the CCC summary. The summary lists the review period, rotation, reported violation and committee notes or resolution. The deep dive shows the last log date, minimum days off, four-week hours value, both reporting windows and the associated rotations. Both tables appear in the on-screen form, Word export, PDF preview and semi-annual meeting packets. The report uses the same calculations, saved overrides and selected evidence as the CCC summary. Missing values remain blank, and finalized reviews retain their preserved evidence. The Yes/No response and discussion notes remain available for you to complete. Changes to the form's dates take effect after saving.

Question 5 now includes separate Medicine and Pediatrics milestone history tables in the supplied matrix format. Grouped PC, MK, SBP, PBLI, PRO and ICS columns show each available PGY Midyear (MY) and End of year (EOY) checkpoint in chronological order. The academic year appears below each row label, including repeated training years. Both specialties use the same rows for comparison. Historical midyear scores remain visible in later reviews.

The tables use recorded history from the resident's training start through the evidence cutoff, even when the other review evidence is limited to the current six-month period. Each competency uses its latest result within that checkpoint. Missing results appear as x, zero remains zero, and equally dated conflicting results are shown together without averaging. Long assessment statuses retain their full text below the grid. Finalized reviews use their preserved evidence. No history is added from later live imports.

To print several forms together, choose Semi-annual review in Print meeting packet. Choose residents, prepare the packet and download one PDF. PGY and surname ordering, fresh pages for each resident and optional double-sided sheet separation work for both report formats.

### CCC letters from the supplied templates

Enter the letter text in Med-Peds CCC review. Only that saved summary replaces the CCC_Text paragraph in the letter, using separate Times New Roman 12-point paragraphs as in the supplied notebook. Other review notes are not appended to the letter. The supplied letterhead, signature, footer and remaining template wording are preserved.

Choose CCC letter concerns in the semi-annual form or Resident review and save it with the checkpoint. When generating letters, the saved choice appears under Concerns status. For older reviews, choose the status on the export page. An export-only choice does not alter a finalized review.

| Recorded concern status and checkpoint | Template |
| --- | --- |
| Concerns, any PGY or checkpoint | my_concerns.docx |
| No concerns, Midyear PGY1 through PGY4 | my_pgy1_to_4_no_concerns.docx |
| No concerns, End of year PGY1 through PGY3 | eoy_pgy1_to_3_no_concerns.docx |
| No concerns, End of year PGY4 | eoy_pgy4.docx |

Select Letter date when generating the letter. As in the notebook, that date replaces both the date at the top and the date in the committee meeting sentence. The concern status and a nonblank Med-Peds CCC review are required to prepare a letter. The concerns template retains its supplied paragraph about professionalism, the midyear discussion and the Personal Improvement Plan.

Include the complete templates/ccc_letters folder when updating the app. Individual letters can be previewed as PDF. Several residents can receive different templates within one Word download batch.

### Copy comments for AI analysis

Select Prepare comments for AI in Yearly progress. The app pulls the selected resident's written evaluation comments directly from the selected checkpoint's evidence period. Medicine and Pediatrics remain separate, with dates and rotation labels. Questions, rating prompts, evaluator headers and source filenames are omitted. No Word or PDF preparation is needed.

Review the editable comments, then select Copy for ChatGPT. The copy includes analysis instructions for Overall impression, Areas for growth, Patterns over time and Med-Peds CCC review. You can edit those instructions or turn off Include analysis instructions to copy only the comments. Download text provides the same content as a text file. Paste into ChatGPT, review the result, then paste the desired text into the four review sections and select Save review notes.

Recognized resident names, saved name variations and evaluator names are removed from the prepared text. Check for remaining identifying details in the comments, especially unknown names and ambiguous short names. Edits in this preview affect the copied or downloaded text only. Preparing comments does not call an AI service or change the original evaluations.

The displayed comment dates come from the saved review or the default dates for a new checkpoint. If you change Review dates, save review notes before preparing comments. Finalized reviews use their preserved evidence. Changing the resident, training year, checkpoint or saved data clears an earlier preview. Empty periods show a message instead of a copy panel.

The prompt asks for a balanced summary, distinguishes recurring themes from isolated observations, and limits claims about progress over time to what the supplied comments support. It does not ask the AI to assign milestone scores or make a promotion decision.

### Save review notes

Current Word reports, PDF previews and print packets use the four sections from the resident's latest saved review through the report's evidence cutoff. For example, when PGY1 Midyear, PGY1 Year end and PGY2 Midyear are saved, the report uses PGY2 Midyear. The report does not require that checkpoint to match the one inferred from today's date.

All four sections come from that one review. A blank field in the latest review stays blank instead of pulling text from an older review. Editing an older checkpoint does not make it newer than a later training checkpoint. Milestone scores and source details are not added to these boxes. Scores and evaluation comments remain in their existing report tables.

The notes use the same saved review as Resident review, so there is no second copy to maintain. Existing review fields and finalized versions are retained. Finalized notes are read-only until an administrator uses the existing reopen action in Review history.

To prepare a specific historical review for the resident, open Word reports and choose its PGY, Midyear or Year end, and academic year under Use evidence from. That explicit selection uses its own notes and preserved finalized evidence when applicable. A new checkpoint's editing fields start blank until you save notes for it.

For current reports, the review's evidence cutoff determines whether its notes are eligible. A later scheduled committee meeting does not hide already saved notes for eligible evidence. The report's selected evidence dates and its evaluation comments are kept separate from this latest-note selection.

Review dates can be adjusted in the notes form. For a new review, the default evidence cutoff is today or the checkpoint end, whichever comes first within the selected training year. Saving notes does not change the yearly scores below them.

Yearly progress contains Pediatrics ITE score and expected pass rate, Medicine ITE score and percentile, adult and pediatric clinic patient totals, and four observed encounter statuses per residency year.

Set Progress recorded through to the date represented by those values. Blank and zero have different meanings. Year-to-date clinic totals are dated totals, not additions to prior totals. Prior versions remain available for historical report cutoffs. Training-year dates can be adjusted for an off-cycle or repeated year.

CCC reviews have PGY1 through PGY4 Midyear and Year end checkpoints. Midyear defaults to six months and Year end to the full training year. Review dates and coverage can be adjusted. Save draft persists work in progress. Finalize review preserves the evidence, resident profile and yearly values used at that time. Later imports do not alter a finalized snapshot.

Removing a resident deletes their current roster entry, evidence, yearly progress and reviews. Existing backups, audit events and repository history can still contain prior versions. Use Inactive when you want to retain accessible history.

## Milestones

Medicine and Pediatrics have separate milestone tables.

The New Innovations grid reader matches labeled table cells to their scores and retains the printed report period and generation date when available. Scores available at midyear can appear in a current midyear summary.

The General Pediatrics EPAs and Milestones Crosswalk reader uses page one. It reads the resident name, printed PGY and FALL or SPRING, then reads the recommendations table. A range such as 2–3.5 is saved as 3.5. Single values, including zero, are preserved. FALL maps to Midyear and SPRING to Year end.

These crosswalk PDFs do not print a calendar date. Under Dates for reports without dates, set Fallback period ends to the assessment date you want assigned. It defaults to today. Use the appropriate historical date for an older report. The record is a snapshot on that date, and the original upload range is retained as provenance.

### EPA Tracker scores and comments PDFs

Open Upload files, expand Milestone reports, and choose Add Pediatrics milestone files. Upload the PDF, process it, review the resident match and save.

The importer reads the recommendation table on page one and the Comments by rotation section across all pages. Each evaluation retains its evaluator, rotation, form and printed completion date. A labeled session date is used only when no completion date is available. The existing Word evaluation summaries show the written comments in their usual evaluator/comment layout, without question wording, score ranges, source filenames or evaluation references.

The comments' date range is not treated as the assessment date for the recommendation scores. Set Fallback period ends for those scores as described above. FALL and SPRING still select the printed PGY's Midyear and Year end milestone checkpoints.

Leave Include rotation comments from EPA Tracker PDFs checked to import both parts. Clear it to import scores only if those same evaluations are already saved from TAB files. PDF evaluation references and New Innovations identifiers can differ, so a PDF and a TAB file are not automatically treated as the same source evaluation. Repeated PDF evaluations with the same printed reference and content are skipped, including when a later PDF covers a different comment window.

If the source report says no saved evaluations match the resident, there are no comments to extract. Its milestone scores can still be saved. Correct the resident link in EPA Tracker and export a new PDF to add the missing comments.

## Evaluation flagger

An administrator can set separate cutoffs for competency/other ratings and EPA ratings. A valid rating at or below its cutoff is flagged. Missing ratings and administrative counts are ignored.

Reviewers and administrators can review comments and save the ones to include. The CCC summary places selected comments on their own page after the Medicine and Pediatrics evaluation summaries. That page contains the evaluator, specialty designation and selected comment text, without the triggering scores. Peer evaluator names remain suppressed.

## Word reports and PDF previews

### Print selected residents together

Choose Print meeting packet in the sidebar. Select the residents for the meeting and the Evidence through date, then click Prepare print packet. Download print packet (PDF) gives you one file to open and print once. The reports are grouped by PGY1 through PGY4 and sorted by surname within each group. Each resident starts on a new page. The PDF also has PGY and resident bookmarks, and the app shows page ranges.

Current dashboard uses each resident's regular CCC summary through the selected date, including all four narrative sections from their latest eligible saved review. To print specific saved midyear or end-of-year assessments, select Saved CCC reviews and choose the review for each resident. The packet uses each selected review's PGY and dates. Finalized reviews retain their saved evidence and notes. A selected resident without an eligible saved review must be resolved before a packet is prepared.

For double-sided printing, select Start each resident on a new sheet for double-sided printing. The app inserts a blank page between residents only when needed. Choose double-sided printing in your PDF viewer when printing the downloaded packet.

The default reporting range begins on each resident's training start date. Report start dates lets you choose a shared start when needed. On Word reports, Several residents now offers Print selected residents together, which carries the selection and report dates to the packet page.

Preparing a packet shows progress for each resident. Viewing or downloading a ready packet does not regenerate it. Unchanged individual PDFs are reused within the signed-in session when you adjust the selection or print setting. Saving data or refreshing clears prepared files so the next packet reflects the saved records. The app offers the combined PDF only after every selected report is ready.

### Individual Word reports and previews

CCC summary uses the notebook-based tables and separate Medicine and Pediatrics evaluation pages. It includes the imported milestones, yearly progress and saved CCC narrative. Evaluation comments are cleaned of question prompts and Comment prefixes. Resident-on-resident evaluator names are suppressed.

For current evidence, the default report range is the resident's start date through today. Group reports use each resident's own start date unless you choose a shared start. Saved reviews use their own reporting period. Final reviews use their preserved snapshots.

Word downloads are ordinary editable DOCX files. No export passphrase is required.

Use Preview Word reports as PDF in the sidebar, or Open PDF preview on Word reports. Choose the resident, document and date range, then select Prepare PDF preview. Conversion runs on the app server using LibreOffice Writer. The resulting PDF reflects the generated Word document. Word and PDF downloads are offered together.

Conversion uses private temporary files that are removed afterward. Prepared documents stay in the signed-in session and are cleared when the relevant context changes or the user signs out. They are not saved to GitHub by the preview feature.

If conversion fails, the Word download remains available. Read the PDF reference code in the error message. Confirm packages.txt is beside app.py, then reboot after installing the update.

## First-time installation only

Skip this section when updating your existing app.

### Repository and hosting

Place the complete project contents in the code repository. Keep ccc/, templates/ and .streamlit/config.toml in their supplied locations. requirements.txt installs Python dependencies. packages.txt installs LibreOffice Writer, the supplied font package and Tesseract with English language data for clinic PDFs.

Use app.py as the Streamlit entry point. Python 3.12 was used for the current package checks. demo_app.py is an optional fictional preview with no uploads or saving.

Code and encrypted data can use the same repository or separate repositories. Public and private data repositories are supported. Initialize the chosen data branch before connecting the app.

A fine-grained GitHub token needs Contents read and write access to the configured data repository. Keep the token and encryption key in Streamlit Secrets. Upload resident files through the app.

### Create credentials for a new installation

In a local terminal:

~~~bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python scripts/generate_secrets.py
~~~

On Windows, use py -3.12 to create the environment and .venv\Scripts\python for the remaining commands.

Choose setup to generate the first administrator account and encryption key. Password entry is hidden. The helper prints a TOML configuration and does not write a secrets file or request a GitHub token.

Copy the output into the app's Streamlit Secrets settings and fill in the repository and token. The following values are placeholders:

~~~toml
[app]
session_timeout_minutes = 30
max_session_hours = 8

[github]
owner = "YOUR_GITHUB_OWNER"
repo = "YOUR_DATA_REPOSITORY"
branch = "main"
path = "encrypted/ccc.enc"
token = "YOUR_FINE_GRAINED_GITHUB_TOKEN"

[encryption]
key = "KEY_FROM_THE_LOCAL_SETUP_HELPER"
previous_keys = []

[users.coordinator]
display_name = "Program Coordinator"
role = "admin"
password_hash = "ARGON2ID_HASH_FROM_THE_LOCAL_SETUP_HELPER"
enabled = true
~~~

The repo setting also accepts OWNER/REPOSITORY or a GitHub repository URL. Keep a secure backup of the encryption key. A new key cannot decrypt data encrypted with a different key unless the old key is retained in the supported key configuration.

For a genuinely new installation, sign in and create an empty dashboard only after confirming that no existing data should be present at the configured path.

To add another account, run the helper in user mode. That mode generates an account block without changing the encryption key.

| Role | Access |
| --- | --- |
| Admin | View and export, upload, manage residents and settings, update yearly progress, select comments, manage reviews, and back up or restore data. |
| Reviewer | View and export, update yearly progress, select comments, and create or finalize reviews. |
| Viewer | View dashboards and export reports. |

Set enabled = false in an account's Secrets configuration to disable it.

## Saving and recovery

Resident records, names, comments, settings, aliases, reviews and audit events are encrypted before persistence. The app accepts both public and private GitHub repositories. The encryption key and GitHub token stay outside the repository.

Saves use the loaded GitHub file version. If another user saved first, the app refuses to overwrite that newer version. Failed saves display an unsaved status and preserve the last confirmed state. Recovery controls can provide an encrypted copy of pending changes.

Dashboard backups include the saved parsed records and reviews. Older versions of the app may have stored original uploads as separate encrypted objects. Those historical objects are not included in a dashboard backup. Preserve the data repository when they are needed.

This complete deployment bundle does not perform a data migration or change a live GitHub or Streamlit deployment. See VALIDATION.md for the checks performed before packaging.

