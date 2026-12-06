from pathlib import Path
import shutil
import subprocess
import time

import imageio_ffmpeg
from playwright.sync_api import sync_playwright


SHOWCASE_DIR = Path(__file__).resolve().parent
SCREENSHOT_DIR = SHOWCASE_DIR / "screenshots"
VIDEO_TMP_DIR = SHOWCASE_DIR / "_video_tmp"
BASE_URL = "http://localhost:3000"


def pause(sec: float = 1.6) -> None:
    time.sleep(sec)


def wait_text(page, text: str, timeout: int = 30000) -> None:
    page.get_by_text(text).first.wait_for(state="visible", timeout=timeout)


def switch_role(page, role_value: str) -> None:
    select = page.locator('select[aria-label="Switch active authority role"]')
    select.select_option(role_value)
    pause(1.8)


def snap(page, filename: str) -> None:
    path = SCREENSHOT_DIR / filename
    page.screenshot(path=str(path), full_page=False)
    print(f"[screenshot] {path.name}")


def main() -> None:
    SCREENSHOT_DIR.mkdir(parents=True, exist_ok=True)
    if VIDEO_TMP_DIR.exists():
        shutil.rmtree(VIDEO_TMP_DIR)
    VIDEO_TMP_DIR.mkdir(parents=True, exist_ok=True)

    with sync_playwright() as p:
        browser = p.chromium.launch(
            channel="chrome",
            headless=True,
            args=["--disable-gpu", "--no-sandbox"],
        )
        context = browser.new_context(
            viewport={"width": 1440, "height": 900},
            record_video_dir=str(VIDEO_TMP_DIR),
            record_video_size={"width": 1440, "height": 900},
        )
        page = context.new_page()

        # 1. System Hub
        page.goto(f"{BASE_URL}/", wait_until="domcontentloaded")
        wait_text(page, "Hospital Workflow Automation System")
        switch_role(page, "super_admin")
        wait_text(page, "Dr. Elena Vance (CMIO)")
        pause(1.2)
        snap(page, "01_system_hub.png")

        # 2. Live Operations Dashboard (Super Admin vs Front Desk RBAC)
        page.goto(f"{BASE_URL}/dashboard", wait_until="domcontentloaded")
        wait_text(page, "Patient Intake & EHR")
        wait_text(page, "Clinical SOAP & Labs")
        pause(1.5)
        snap(page, "02_live_dashboard_super_admin.png")

        switch_role(page, "front_desk")
        wait_text(page, "Restricted")
        pause(1.5)
        snap(page, "03_live_dashboard_front_desk_masked.png")

        # Switch back to super_admin for full showcase tour
        switch_role(page, "super_admin")
        wait_text(page, "Clinical SOAP & Labs")

        # 3. Module 1: Intake Console + Live RapidOCR scan
        page.goto(f"{BASE_URL}/intake", wait_until="domcontentloaded")
        wait_text(page, "OCR ID & Insurance Card Scanner")
        wait_text(page, "CHK-")
        ocr_heading = page.get_by_text("OCR ID & Insurance Card Scanner")
        ocr_heading.scroll_into_view_if_needed()
        pause(1.0)
        scan_btn = page.get_by_role("button", name="Scan Sample Driver's License")
        wait_text(page, "Scan Sample Driver's License")
        scan_btn.click()
        wait_text(page, "Extracted Fields", timeout=45000)
        pause(1.2)
        page.get_by_text("Extracted Fields").scroll_into_view_if_needed()
        pause(1.0)
        snap(page, "04_module1_intake_ocr.png")
        page.evaluate("window.scrollTo(0, 0)")

        # 4. Module 1: Mobile Pre-Check-In Form
        page.goto(f"{BASE_URL}/checkin?token=CHK-2048B", wait_until="domcontentloaded")
        wait_text(page, "Scheduled Visit:")
        pause(1.5)
        snap(page, "05_module1_mobile_checkin.png")

        # 5. Module 2: Scheduling (Reminders + Dynamic Shift Rostering)
        page.goto(f"{BASE_URL}/scheduling", wait_until="domcontentloaded")
        wait_text(page, "APT-")
        pause(1.5)
        snap(page, "06_module2_scheduling_reminders.png")

        rostering_tab = page.get_by_role("button", name="Dynamic Shift Rostering & Swaps")
        rostering_tab.click()
        wait_text(page, "Active Shift Roster")
        pause(1.5)
        snap(page, "07_module2_shift_rostering.png")

        # 6. Module 3: Revenue Cycle & Insurance Billing
        page.goto(f"{BASE_URL}/billing", wait_until="domcontentloaded")
        wait_text(page, "ACTIVE COVERAGE")
        claims_tab = page.get_by_role("button", name="AI Coding & Claims Scrubber")
        claims_tab.click()
        wait_text(page, "CLM-")
        pause(1.5)
        snap(page, "08_module3_billing_scrubber.png")

        # 7. Module 4: Clinical Documentation & Lab Routing
        page.goto(f"{BASE_URL}/clinical", wait_until="domcontentloaded")
        wait_text(page, "SOAP-")
        pause(1.5)
        snap(page, "09_module4_clinical_soap.png")

        labs_tab = page.locator("button", has_text="Lab & Diagnostic Routing").first
        labs_tab.click()
        wait_text(page, "LAB-")
        pause(1.5)
        snap(page, "10_module4_lab_routing.png")

        # 8. Module 5: Supply Chain, Bed Board & Compliance
        page.goto(f"{BASE_URL}/operations", wait_until="domcontentloaded")
        wait_text(page, "SKU-GLV-M")
        beds_tab = page.get_by_role("button", name="Beds & Discharge-to-EVS")
        beds_tab.click()
        wait_text(page, "ER-04")
        pause(1.5)
        snap(page, "11_module5_operations_beds.png")

        # 9. Authority & RBAC Visibility Matrix
        page.goto(f"{BASE_URL}/authority", wait_until="domcontentloaded")
        wait_text(page, "L100")
        pause(1.5)
        snap(page, "12_authority_rbac_matrix.png")

        video_path = page.video.path()
        context.close()
        browser.close()

    webm_dest = SHOWCASE_DIR / "CareFlow_OS_Live_Demo.webm"
    mp4_dest = SHOWCASE_DIR / "CareFlow_OS_Live_Demo.mp4"
    shutil.copy2(video_path, webm_dest)
    shutil.rmtree(VIDEO_TMP_DIR, ignore_errors=True)

    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    subprocess.run(
        [
            ffmpeg_exe,
            "-y",
            "-i",
            str(webm_dest),
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "+faststart",
            str(mp4_dest),
        ],
        check=True,
    )
    print(f"[video] Saved {webm_dest.name} and {mp4_dest.name}")


if __name__ == "__main__":
    main()
