#!/usr/bin/env python3
"""Prepare optional local evidence for the LaTeX report; does not run tests or edit ERP source."""
import argparse
import csv
import re
import shutil
import subprocess
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SHOTS = (
    '01_fastapi_swagger_ui.png',
    '02_initial_frontend.png',
    '03_backend_startup.png',
    '04_frontend_build_and_lint.png',
    '06_github_initial_repository.png',
    '07_updated_frontend.png',
    '08_github_database_foundation.png',
    '09_Docs_roles_api.png',
    '10_Docs_authentication_login_api.png',
    '11_Docs_Auth_Me_api.png',
    '12_Docs_users_api.png',
    '13_Docs_auth_401_error_api.png',
    '14_Docs_student_login_api.png',
    '15_Docs_permission_denied_api.png',
    '16_FE_Student_Dashboard.png',
    '17_FE_Login_Screen.png',
    '18_FE_Admin_Dashboard.png',
    '19_FE_Academic_Screen.png',
    '20_FE_Examination_Screen.png',
    '21_FE_Eligibility_Screen.png',
    '22_FE_Hall_Tickets_Screen.png',
    '23_FE_Assesement_Screen.png',
    '24_FE_Marks_Review_Screen.png',
    '25_FE_Grading_Scheme_Screen.png',
    '26_FE_Results_Screen.png',
    '27_FE_Reports_Analytics_Screen.png',
    '28_FE_Audit_logs_Screen.png',
    '29_FE_User_Management_Screen.png',
    '30_FE_My_Profile_Screen.png',
    '31_FE_Admin_Password_Reset_Screen.png',
)
ESC = {"\\": r"\textbackslash{}", "{": r"\{", "}": r"\}", "_": r"\_",
       "&": r"\&", "%": r"\%", "$": r"\$", "#": r"\#", "~": r"\textasciitilde{}",
       "^": r"\textasciicircum{}"}
def tex(value):
    return "".join(ESC.get(c, c if c.isascii() and c.isprintable() else "?")
                   for c in str(value))

def git(repo, *args):
    try:
        p = subprocess.run(["git", "-C", str(repo), *args], capture_output=True,
                           text=True, timeout=15, check=False)
        return p.stdout.strip() if p.returncode == 0 else ""
    except (OSError, subprocess.SubprocessError):
        return ""

def write(name, value):
    (ROOT / "evidence" / name).write_text(value + "\n", encoding="utf-8")

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=Path.cwd(),
                        help="ERP repository root")
    parser.add_argument("--copy-screenshots", action="store_true",
                        help="Copy the 30 named PNGs from docs/screenshots after reviewing privacy")
    parser.add_argument("--exclude", action="append", choices=SHOTS, default=[],
                        help="Skip a named image during copying; may be repeated")
    args = parser.parse_args()
    repo = args.repo.resolve()
    evidence = ROOT / "evidence"
    evidence.mkdir(exist_ok=True)
    standard = ROOT / "screenshots"
    standard.mkdir(exist_ok=True)
    extra = standard / "extra"
    extra.mkdir(exist_ok=True)
    if args.copy_screenshots:
        for filename in SHOTS:
            if filename in args.exclude:
                print(f"[EXCLUDED] {filename}")
                continue
            src = repo / "docs" / "screenshots" / filename
            dest = standard / filename
            if src.is_file() and not dest.exists():
                shutil.copy2(src, dest)
                print(f"[COPIED] {filename}")
            elif dest.is_file():
                print(f"[EXISTS] {filename} (not overwritten)")
            else:
                print(f"[MISSING] {filename}")
    revision = git(repo, "rev-parse", "--short", "HEAD")
    tag = git(repo, "rev-parse", "--short", "v1.0.0-demo^{commit}")
    if not re.fullmatch("[0-9a-fA-F]{4,40}", revision):
        revision = ""
    if not re.fullmatch("[0-9a-fA-F]{4,40}", tag):
        tag = ""
    lines = ["% Generated from local Git metadata; not a verification run."]
    if revision:
        lines.append(r"\renewcommand{\revision}{\texttt{" + revision + "}}")
    if tag:
        lines.append(r"\renewcommand{\versiontag}{\texttt{v1.0.0-demo} (commit \texttt{" + tag + "})}")
    elif revision:
        lines.append(r"\renewcommand{\versiontag}{Demo tag not found in this local checkout}")
    write("local_metadata.tex", "\n".join(lines))
    csv_path = repo / "docs" / "testing" / "final_release_test_cases.csv"
    counters = defaultdict(Counter)
    fields = ("Passed", "Failed", "Errors", "Skipped")
    if csv_path.is_file():
        with csv_path.open(encoding="utf-8-sig", newline="") as f:
            reader = csv.DictReader(f)
            if {"Module", *fields}.issubset(reader.fieldnames or []):
                for row in reader:
                    try:
                        nums = {key: int(row.get(key) or 0) for key in fields}
                    except (ValueError, TypeError):
                        continue
                    if min(nums.values()) < 0:
                        continue
                    counters[row["Module"] or "Unclassified"].update(nums)
    lines = ["% Optional module-level CSV evidence."]
    if counters:
        lines += [r"\begin{longtable}{p{.42\linewidth}rrrr}",
                  r"\caption{Imported final verification CSV by module}\\",
                  r"\toprule Module & Passed & Failed & Errors & Skipped\\\midrule\endfirsthead",
                  r"\toprule Module & Passed & Failed & Errors & Skipped\\\midrule\endhead",
                  r"\bottomrule\endfoot"]
        total = Counter()
        for module, count in sorted(counters.items()):
            total.update(count)
            lines.append(tex(module) + " & " + " & ".join(str(count[k]) for k in fields) + r"\\")
        lines += [r"\midrule Total & " + " & ".join(str(total[k]) for k in fields) + r"\\",
                  r"\end{longtable}",
                  r"Source: \texttt{docs/testing/final\_release\_test\_cases.csv} (local import, not rerun)."]
        if total["Passed"] != 236 or total["Failed"] or total["Errors"]:
            lines.append("The imported totals differ from the historical release summary; review both evidence files before submission.")
    else:
        lines.append("Local test-case CSV not imported. Refer to the recorded release summary and repository evidence.")
    write("test_details.tex", "\n".join(lines))
    prepared = standard / "extra_prepared"
    prepared.mkdir(exist_ok=True)
    images = sorted((p for p in extra.iterdir()
                    if p.is_file() and p.suffix.lower() in {".png", ".jpg", ".jpeg", ".pdf"}),
                    key=lambda p: p.name.casefold())
    lines = ["% Generated only from images explicitly placed into screenshots/extra/."]
    for i, p in enumerate(images, 1):
        dest = prepared / f"extra_{i:03d}{p.suffix.lower()}"
        shutil.copy2(p, dest)
        lines.append(r"\shot{extra_prepared/" + dest.name +
                     "}{Additional historical evidence " + str(i) +
                     "}{Selected implementation evidence. Original filename: " + tex(p.name) + ".}")
    write("extra_screenshots.tex", "\n".join(lines))
    n = sum((standard / filename).is_file() for filename in SHOTS)
    print(f"Listed screenshots available: {n}/{len(SHOTS)}")
    if n < len(SHOTS):
        print("Absent or intentionally excluded screenshots:")
        for filename in SHOTS:
            if not (standard / filename).is_file():
                print(f"  {filename}")
    print(f"Extra screenshots indexed: {len(images)}")
    print(f"Git revision: {revision or 'not available'}")
    print(f"Test-case modules imported: {len(counters)}")
    print("Compile main.tex using pdfLaTeX (or latexmk -pdf). Review the resulting PDF before submission.")
if __name__ == "__main__":
    main()
