# Examinations and Grading ERP — LaTeX report

This project contains the full implementation report, diagrams, use cases, requirements traceability, testing, and 30 specifically indexed screenshot filenames. The report includes images from the local `screenshots/` directory with their original filenames, captions and figure numbering. Actual PNG bytes must be copied from your Windows project. The report compiles with no external images, but an image-complete submission requires this import.

## 1. Extract at repository root (PowerShell)

```powershell
cd "D:\VS Code\VJTI Projects\SE\Examination-Grading-ERP"
$latex = Join-Path (Get-Location) "docs\latex_report"
Expand-Archive -Path "$env:USERPROFILE\Downloads\Examination_Grading_ERP_LaTeX.zip" -DestinationPath $latex
```

## 2. Review and import the existing images

Open the source folder and inspect all screenshots:

```powershell
explorer ".\docs\screenshots"
```

Remove/obscure all passwords, JWT bearer tokens, sensitive reset credentials, private personal data and raw audit secrets. Pay particular attention to 10_Docs_authentication_login_api.png, 11_Docs_Auth_Me_api.png, 12_Docs_users_api.png, 14_Docs_student_login_api.png, 28_FE_Audit_logs_Screen.png, 30_FE_My_Profile_Screen.png and 31_FE_Admin_Password_Reset_Screen.png. If an image cannot be safely included, leave it out. Do not alter original captures merely to imply a successful outcome.

After review, execute:

```powershell
.\backend\.venv\Scripts\python.exe "$latex\prepare_evidence.py" --repo "." --copy-screenshots
```

The helper copies the exact 30 PNGs from the original `docs/screenshots/` directory, does not overwrite any existing image in the report folder and prints copied, existing and missing filenames. If a screenshot cannot be safely included, omit it when copying using the optional repeatable flag `--exclude "exact_filename.png"`. This only skips copying; if a previous report copy already exists, manually remove it before compilation. If you prefer not to copy originals first, copy only reviewed/redacted images into `$latex\screenshots` yourself (keep exact names). Running the script without the copy flag updates metadata without importing files. It reads optional local revision metadata and final test-case CSV, but does not run tests or change any ERP source/database.

The original screenshot numbers 01–04 and 06–31 are used; the missing number 05 is not requested. The appendix groups the captures as follows:
- Development setup and Git history (7)
- Authentication and authorization APIs (7)
- Role-specific frontend workspaces (3)
- Examination and grading workflows (8)
- Reports, audit and account administration (5)

The inventory in the PDF reports which images were included. Retain the exact PNG names, including the original spelling of Assesement. If you capture an actual hall-ticket PDF or grade-card PDF separately, place its reviewed screenshot in `screenshots/extra/` and run the helper **without** the copy flag to index it. Extra files may be PNG, JPG, JPEG or single-page PDF; customize the generated captions in `evidence/extra_screenshots.tex` after the final run.

## 3. Compile

Locally (TeX Live/MiKTeX with required packages installed):

```powershell
Set-Location $latex
latexmk -pdf main.tex
```

Or run pdfLaTeX two to three times until cross-references and contents are stable.

To use Overleaf, stay at the repository root and package the populated report, after reviewing all contained images:

```powershell
Compress-Archive -Path "$latex\*" -DestinationPath "$env:USERPROFILE\Downloads\ERP_Final_Report_With_Screenshots.zip" -Force
```

Upload this ZIP as a new Overleaf project, set main.tex as Main document and pdfLaTeX as compiler, then Recompile and download the PDF.

Check Appendix B and its inventory after compiling; ensure all intended images display legibly and none exposes confidential data. The actual page count depends on the images and local optional evidence. No backend tests or source changes are necessary for this documentation step.
