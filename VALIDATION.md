# Package validation

## Current update

Version 1.8.2, packaged December 10, 2026, adds the CCC Duty Hours Summary and Duty Hour Deep Dive under Question 11 of the semi-annual review. The on-screen form and Word/PDF report use the same prepared CCC values. Word reports, previews and meeting packets share the report builder.

Focused production checks used fictional residents and in-memory storage. The two SAR tables matched the CCC summary cell by cell for calculated shifts, reported concerns, committee notes, saved overrides, zero values, missing evidence and finalized snapshots. Other residents and out-of-period evidence were excluded. Imported summary values remained visible without being treated as individual shifts. The Yes/No response stayed blank, and saving meeting discussion preserved the source evidence, duty fields and Overall impression.

A separate UI probe compared every HTML table cell with the generated DOCX tables for saved drafts, finalized reviews and new checkpoint defaults. Special characters remained escaped text, and rendering left the state, resident and review objects unchanged. The existing CCC table XML is unchanged at its default width. SAR tables use the available 7.1-inch page width, larger type, repeating summary headings and pagination properties that keep the Deep Dive together when it fits.

The production Word-to-PDF converter generated a four-page fictional review with both tables under Question 11. Its Question 11 page was visually inspected, including long committee notes and rotation names. The Deep Dive heading and all six rows appeared together without clipping. Question 4 retained the saved Overall impression and its separate discussion notes. No live deployment or saved resident records were changed. The complete deployment package excludes verification fixtures and rendered examples.

## Previous Overall impression update

Version 1.8.1, packaged December 10, 2026, adds the saved CCC Overall impression under Question 4 of the semi-annual review. The on-screen form displays it as supporting text above the editable Question 4 notes. Word, PDF preview and meeting packets share the updated report builder.

Focused checks used fictional residents and the production report builders. Current reports matched the CCC summary's Overall impression. Explicit historical and finalized reviews retained their own text, blank impressions stayed blank, legacy values worked only when the modern field was absent, and another resident's notes were excluded. Existing Question 4 notes stayed separate. The Streamlit form displayed the impression read-only and saved a changed discussion note without altering it.

The production Word-to-PDF converter retained the added text. The page containing Question 4 was rendered and visually inspected for placement and spacing. All other application modules, clinic imports, letter templates, dependencies and saved-data formats remain unchanged. No live deployment or resident records were changed.

## Previous clinic PDF update

Version 1.8.0, packaged December 7, 2026, adds clinic visit PDF uploads in Upload files and Yearly progress. Reviewed adult and pediatric completed-visit totals populate the existing annual fields and report tables. The full prior application and original CCC letter templates are retained.

The supplied Med Peds Clinic List PDF was checked against the visible table. All 16 residents, 32 adult and pediatric counts, and 16 printed totals were read correctly. The local image reader completed in about three seconds. Three rows retain a visual-review flag because separate image readings disagreed. Counts are read from the table, never reconstructed from arithmetic. The filename proposes November 14, 2026, with an editable reporting date.

All 83 focused clinic checks passed: 20 parser checks, 38 dated-import checks, 15 Streamlit interface checks and 10 production Word-report checks. They cover image and text inputs, unreadable values, zero, malformed files, OCR limits, manual name overrides, remembered aliases, reviewed-row requirements, duplicate uploads, atomic saves, failed-save retry and discard, year selection, historical count corrections, explicit clears, newer totals, unrelated annual fields and finalized snapshots.

A separate complete-source check applied all 16 parsed rows to a fictional roster. The saved fields matched every source count, existing ITE and observed-encounter fields remained intact, earlier report cutoffs excluded the new counts, and a repeat upload produced no changes.

Production CCC summaries and semi-annual review documents were read back to confirm the imported values in the clinic tables and Question 15. Clinic reporting dates remain separate from later exam or observation dates. Finalized report content and dates remain unchanged after a later live import or correction.

All 25 application modules imported successfully. Production and demo app startup checks passed with the pinned application dependencies. The complete ZIP passes its integrity check and retains all four original CCC letter templates byte-for-byte. Source PDFs, test fixtures and verification reports are excluded from the deployment package. The user's live app and saved resident records were not accessed or changed.

## Previous milestone history update

Version 1.7.1, packaged December 5, 2026, replaces the semi-annual report's latest-score list with separate longitudinal Medicine and Pediatrics milestone matrices under Question 5. The grouped competency headers follow the supplied example. Every available MY and EOY checkpoint remains visible, with aligned specialty rows and academic years. The earlier CCC letter template Git tracking fix is included in this complete package.

All 15 focused milestone history acceptance tests passed. They cover all eight PGY1-4 checkpoints, narrow current evidence windows, specialty-specific columns, shared row identities, zero scores, latest results within each checkpoint, equal-date disagreements, repeated PGY academic years, inactive and other-resident records, date cutoffs, preserved finalized history, older final reviews without cumulative snapshots, crosswalk season metadata, New Innovations report dates, blank narrative fields, explicit midyear boundaries, and later blank scores. An independent January 15 training-start fixture also retained the correct MY/EOY periods.

Production Word and PDF routes generated fictional PGY2 and PGY4 reports. The production packet planner ordered them by PGY, and the merged eight-page PDF retained all four pages of each resident's report. The input state remained unchanged. All pages of a two-checkpoint report and a four-year report were rendered and visually inspected. Competency columns, scores, grouped headers, row labels, question headings and final summaries were readable without clipping or unintended blank pages.

All original CCC letter template bytes are unchanged. The stored data schema, scoring and importers are unchanged. Test fixtures and rendered verification reports are excluded from the deployment ZIP. This update was not installed in the user's live app.

## Previous semi-annual form and letter update

Version 1.7.0, packaged December 4, 2026, replaces the Progress report interface with the supplied 20-question semi-annual resident review. It adds checkpoint-specific answers, essential evidence under the relevant questions, and the same report choice in Word download, PDF preview and PGY-collated print packets. It also uses the four supplied institutional CCC letter templates.

A combined run of 163 targeted model, report, interface and PDF-preview checks passed. The checks cover blank defaults, field placement, resident and checkpoint isolation, shared narrative updates, saved and finalized evidence, dates and zero values, separate specialty results, snapshot-versus-event counts, failed-save retry, selection handoffs and packet cache invalidation. CCC letter checks cover all four template routes, explicit concern choices, exact summary placement, literal text replacement, legacy field fallback, frozen names, missing inputs, mixed-template batches and prior finalized versions. The compatibility letter entry point delegates to the same template renderer.

Actual LibreOffice conversion and visual inspection covered all pages of a populated six-page fictional semi-annual review and a three-page blank form. Question headings remain with their following content. The final summary and action plan stay together when they fit on a page.

All four letter templates and a long-summary example converted successfully. The letterhead and fixed wording are retained, with Times New Roman 12-point body text. The signature image, closing, name and title remain together, and trailing empty template paragraphs no longer create wholly blank final pages. Some letters require two pages at the supplied font and spacing. The four original template files remain byte-identical to the user-provided attachments.

The new acceptance checks replace expectations for the retired generic Progress report and generic CCC letter layouts. No claims are made that those older layout assertions remain applicable. The user's deployed app and encrypted resident records were not accessed or changed. Synthetic review documents, tests and QA images are excluded from the deployment ZIP.

## Previous latest-review update

Version 1.6.1, packaged December 3, 2026, fixes latest-review narrative selection in current CCC summaries, Progress reports, PDF previews and meeting packets. The four narrative sections come from one latest eligible saved checkpoint. Existing live evidence windows and explicit historical or finalized review selections remain separate.

The correction covers training-year and checkpoint order, later edits to older reviews, blank fields in the latest review, future evidence cutoffs, scheduled meeting dates after the cutoff, repeated and off-cycle years, resident isolation and legacy narrative fields. Report cache identities now include the app version.

Nine focused selection checks and twelve output integration checks passed. The output checks used the actual Word download interface, LibreOffice PDF preview conversion and a two-resident Print meeting packet. The generated Word files and the merged PDF were read back to verify that all four latest narratives were present and older narratives were absent. Explicit historical reviews and finalized snapshots retained their own content.

The existing eight comment-export checks and seven Yearly progress interface checks also passed. These checks used fictional residents and in-memory storage. The user's deployed app and saved resident records were not accessed or changed.

## Previous comments update

Version 1.6.0, packaged December 3, 2026, adds direct comment preparation in Yearly progress. The stored data schema and existing Word/PDF builders are unchanged.

The comment export was checked with fictional records for resident and date selection, excluded sources, inactive records, finalized evidence, specialty grouping, repeated comments in separate evaluations, removal of question and score text, known-name cleanup, empty results and long comments. Source state remains unchanged.

The interface checks use Streamlit 1.66.0 and pandas 2.3.3. They cover preparing comments, keeping finalized fields read-only, clearing previews when the resident, PGY, checkpoint or data revision changes, saving new review dates, preserving review notes, empty periods and the existing viewer permission boundary.

The component's generated JavaScript was exercised with a synthetic DOM for current edited text, clipboard success, legacy copying, manual selection when copying is blocked, prompt exclusion and exact downloaded text. Unicode and script-like input remain text. No network requests are made by the component.

A real browser rendering and clipboard check could not be completed in this environment because no working Chromium binary was available and its download was blocked. The component includes a selected-text keyboard-copy fallback. The update has not been tested in the user's live deployment.

## Previous complete package

Version 1.5.0, packaged December 3, 2026, was checked with Python 3.12 and the pinned application dependencies. The version label identifies this complete bundle and does not change the stored data schema.

## Meeting packet checks

The new packet core passed 35 focused tests for PGY and surname ordering, exact reporting periods, explicit saved reviews, finalized snapshots, selected-only output, every source page retained, page dimensions, bookmarks, metadata, duplex padding and invalid-PDF failures. Missing residents or reviews cannot silently disappear from the packet.

All 125 targeted tests passed: 35 packet core checks, 11 production Streamlit packet checks and 79 existing report, review-notes, PDF preview and grouped-export checks. The UI checks cover navigation, selection, saved reviews, shared start-date handoff from Word reports, empty selections, context invalidation, successful-PDF reuse, retries, permissions and session cleanup. Conversion failures retain completed resident PDFs for retry. Merge failures clear that cache so a retry regenerates the inputs.

Five fictional resident reports across PGY1 through PGY4 were generated with the production Word builder and converted with LibreOffice. Their 24 pages remained intact in the normal packet. The duplex packet had 27 pages, with blank pages only at the required boundaries and no trailing blank page. All source page text, page boxes and rotations matched. Rendered inspection covered every resident boundary, the four manual review fields, milestone tables and both specialty evaluation sections. No clipping, overlap or unexpected reflow was found.

The final staged package imported all 16 application modules and passed production and demo startup checks. The new packet page opened without starting PDF conversion. Synthetic test data and QA files are excluded from the deployment ZIP.

## Previous review-notes update

Version 1.4.0 verification passed 436 focused tests plus 8 subtests, including the corrected historical-milestone assertion that previously expected automatic prose in the CCC review box. It covered the four manual review fields, separate checkpoint selection, persistence and reporting, along with PDF conversion, preview navigation, upload parsing, resident matching, duplicate handling and upload batching.

This is a complete deployment bundle. Internal test files and development-only fixtures are not included in the ZIP.

The original notebook Word layout, milestone/comment parser and PDF converter are unchanged. The CCC adapter now fills the four review boxes from the saved fields for the matching checkpoint.

## Manual review note checks

The helper and Streamlit checks cover blank defaults, four-field saving and reload, explicit clearing, and separate resident, PGY, academic-year and Midyear or Year end entries. Updating notes preserves other review fields, annual values and metadata. Finalized reviews remain read-only and prior snapshots survive reopening.

Report checks confirm that imported milestones do not populate the review boxes, only the corresponding saved text appears, and an earlier checkpoint cannot fill a later blank one. Explicit saved reviews use their own fields and frozen evidence. Existing manual legacy text is used only when it belongs to the matching review, with explicitly cleared modern fields taking precedence.

Failed saves retain the pending notes for retry. Successful saves invalidate older generated Word downloads and PDF previews. Viewer accounts cannot edit notes.

Two complete fictional CCC summaries were generated, one with imported milestones and blank review fields and one after saving all four notes. Both converted through the production PDF converter and rendered as five-page reports with 26 tables. Visual inspection confirmed blank or correctly filled narrative boxes, unchanged milestone matrices and specialty evaluation pages, and no clipping or overlap.

## Resident-name override checks

The exact resident matcher is unchanged. Middle-name suggestions require confirmation and retain explicit surname boundaries. Focused cases cover additional middle names, compatible initials, ambiguous candidates, aliases, compound surnames, accents, credentials and conflicting identifiers. Source names that cannot be suggested remain accessible through a manual roster selector.

Real-PDF Streamlit tests confirmed that a selected name maps both milestone scores and evaluation comments to the same existing resident. A saved alias matches in a new session, while an unchecked Remember option leaves the roster aliases unchanged. A skipped-name override survives reruns.

The upload preview rejects a proposed alias that belongs to another resident. A failed persistence attempt leaves both evidence and aliases unchanged in the saved state, and retry commits them together. An alias-only save for duplicate evidence preserves every existing record, source and upload timestamp.

## Combined competency report checks

Both supplied EPA Tracker Competency scores and rotation comments PDFs were checked through parsing, resident matching, saving, the existing Word evaluation tables and production PDF conversion.

| Sample layout | Milestone values | Evaluations | Written comments |
| --- | ---: | ---: | ---: |
| Explicit no-matching-evaluations report | 22 | 0 | 0 |
| Report with comments across five pages | 22 | 7 | 29 |

Every supplied written comment reached the Word evaluation section under the existing name-cleanup rules. The current midyear table retained all 22 milestone values. Evaluator, date and rotation headers remained in their usual layout. Question prompts, recommendation ranges, filenames and evaluation references were absent from the Word comment text.

The two generated Word reports converted successfully to PDF. The comment table was visually checked for clipping and missing rows. Existing empty specialty placeholder pages remain when that specialty has no comments in the supplied evidence.

The Streamlit checks exercised the real milestone upload area with a selectable fictional PDF. They confirmed mixed-category saving and history, score-only import, roster exclusion, duplicate reupload, and adding previously omitted comments without repeating milestone scores. Parser tests cover wrapped prompts, comments continuing across pages, invalid metadata and date rejection, explicit missing-comments messages, distinct milestone checkpoint identity and repeated evaluation references across changed PDF windows.

The PDF and TAB formats can use different evaluation identifiers. Their comments are not fuzzy-merged. The optional comment checkbox supports a scores-only import when the underlying evaluations were already imported from TAB files.

## Milestone checks

Both supplied General Pediatrics EPAs and Milestones Crosswalk PDFs were checked through parsing, resident matching, import and Word report generation. Each produced all 22 expected milestone values.

The checks confirmed:

- First-page resident name, PGY and season recognition.
- The highest endpoint of each printed recommendation range.
- Preservation of standalone scores, including zero.
- Exclusion of later EPA-input pages from milestone scoring.
- Placement of FALL PGY2 values in the PGY2 MY Word row.
- A point snapshot using the selected fallback end date when no calendar date is printed.
- Separate checkpoint identities for different PGYs and seasons.
- Duplicate detection and report-date cutoffs.

The prior notebook layout was preserved. Current-year midyear scores appear in the milestone table. For later-year reports, the notebook retains its existing selection of milestone rows. Additional historical values remain available in the resident evidence history and are no longer appended to the manual CCC review box.

## PDF checks

The converter now explicitly uses LibreOffice's server renderer. It removes inherited display settings from the conversion child process and uses a private temporary directory and profile.

Real Word-to-PDF conversion succeeded for representative CCC reports, including the sample-derived milestone reports. The milestone tables were visually inspected for alignment and clipping. A full fictional CCC report also converted with separate Medicine, Pediatrics and selected-comment pages.

Focused conversion tests covered missing software, invalid input or output, timeout, process failure, temporary-directory cleanup and fixed privacy-safe error codes. Raw converter diagnostics are not displayed to the user.

Preview checks confirmed that the same generated Word bytes are converted, prepared files stay in the signed-in session, and relevant selection or state changes invalidate an old preview.

## Historical test expectations

Older development tests were recovered from previous app versions. Some still expect the earlier 27-table layout, question wording in comments, older annual-field layouts or an option to retain whole original exports.

Those expectations conflict with later requested behavior. Ten old report-test failures were reproduced against the unchanged 1.3.1 baseline. Two further old assertions expect automatic historical notes in the CCC review box or PGY1 narrative copied into PGY3. Those expectations conflict with the current request. The current verification does not claim that every historical test passes.

The current package keeps the requested notebook layout and later comment-cleanup behavior.

## Deployment limits

These checks were performed locally with fictional test fixtures, supplied source-format samples and simulated storage where needed. No live GitHub repository or Streamlit deployment was changed.

The hosted app still needs the complete package, its existing Secrets and the required system packages. A local conversion success does not establish that the hosted machine has finished installing LibreOffice.

After updating the hosted app, confirm that the existing roster loads, a generated Word report can be previewed as PDF, and a new crosswalk import displays the expected milestone values. Use the new PDF reference code if conversion fails.

Encryption and password features do not by themselves establish approval of a particular hosting environment. The package preserves the existing application access and encrypted-storage workflow.

