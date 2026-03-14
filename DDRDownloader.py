import requests
import xml.etree.ElementTree as ET
import re
import os
import sys
import zipfile
import shutil
import subprocess
import tkinter as tk
from tkinter import filedialog

# Cache file for storing the StepMania location
CACHE_FILE = "StepManiaLocation.ikacache"
STEPmania_EXE_NAME = "StepMania.exe"

def get_all_drives():
    """Returns a list of all connected drives on Windows or root on Mac/Linux."""
    drives = []
    
    if os.name == "nt":  # Windows
        import string
        from ctypes import windll

        drives = [f"{d}:/" for d in string.ascii_uppercase if windll.kernel32.GetLogicalDrives() & (1 << (ord(d) - ord("A")))]
    else:  # macOS/Linux (always search from root)
        drives = ["/"]

    print(f"🔍 Searching all drives: {drives}")
    return drives

def find_stepmania_exe():
    """Search all drives recursively for StepMania.exe using the fastest method available."""

    print("🔍 Searching for StepMania.exe across all connected drives... This may take some time.")

    drives = get_all_drives()
    stepmania_path = None

    if os.name == "nt":  # Windows - Use PowerShell for fast recursive search
        for drive in drives:
            try:
                ps_command = f"""
                $searchPath = "{drive}"
                Get-ChildItem -Path $searchPath -Recurse -Filter "{STEPmania_EXE_NAME}" -File -ErrorAction SilentlyContinue |
                Select-Object -ExpandProperty FullName
                """
                result = subprocess.run(
                    ["powershell", "-Command", ps_command],
                    capture_output=True,
                    text=True,
                    timeout=180  # Give up to 3 minutes for large drives
                )
                found_paths = result.stdout.strip().split("\n")
                found_paths = [p.strip() for p in found_paths if p.strip()]

                if found_paths:
                    exe_path = found_paths[0]  # First match
                    stepmania_path = os.path.abspath(os.path.join(exe_path, "..", ".."))  # Get root dir
                    print(f"✅ Found StepMania at: {stepmania_path}")
                    return stepmania_path

            except subprocess.TimeoutExpired:
                print(f"⚠ PowerShell search on {drive} timed out. Skipping...")

    elif os.uname().sysname == "Darwin":  # macOS
        try:
            result = subprocess.run(
                ["mdfind", STEPmania_EXE_NAME],
                capture_output=True,
                text=True,
                timeout=60
            )
            found_paths = result.stdout.strip().split("\n")
            if found_paths:
                stepmania_path = os.path.abspath(os.path.join(found_paths[0], "..", ".."))
                print(f"✅ Found StepMania at: {stepmania_path}")
                return stepmania_path

        except subprocess.TimeoutExpired:
            print("⚠ Spotlight search timed out.")

    else:  # Linux
        try:
            result = subprocess.run(
                ["locate", "-b", "--limit=1", STEPmania_EXE_NAME],
                capture_output=True,
                text=True,
                timeout=60
            )
            found_path = result.stdout.strip()
            if found_path:
                stepmania_path = os.path.abspath(os.path.join(found_path, "..", ".."))
                print(f"✅ Found StepMania at: {stepmania_path}")
                return stepmania_path

        except subprocess.TimeoutExpired:
            print("⚠ locate command timed out.")

    return None  # Not found

def get_stepmania_directory():
    """Find or ask for StepMania installation path"""

    # Linux: Use hardcoded path
    if sys.platform == "linux":
        home = os.path.expanduser("~")
        stepmania_dir = os.path.join(home, "stepmania")
        print(f"✅ Using Linux StepMania path: {stepmania_dir}")
        return stepmania_dir

    # Windows: Check cache first
    if os.path.exists(CACHE_FILE):
        with open(CACHE_FILE, "r") as f:
            cached_path = f.read().strip()
            exe_path = os.path.join(cached_path, "Program", STEPmania_EXE_NAME)
            if os.path.exists(exe_path):
                print(f"✅ Using cached StepMania location: {cached_path}")
                return cached_path
            else:
                print("⚠ Cached StepMania location is invalid. Searching again...")

    # Use system search
    stepmania_dir = find_stepmania_exe()

    # If not found, ask user manually
    if not stepmania_dir:
        print("❌ StepMania.exe not found automatically. Please locate it manually.")
        root = tk.Tk()
        root.withdraw()  # Hide main window
        exe_path = filedialog.askopenfilename(
            title="Select StepMania.exe",
            filetypes=[("StepMania Executable", STEPmania_EXE_NAME)]
        )

        if exe_path:
            stepmania_dir = os.path.abspath(os.path.join(os.path.dirname(exe_path), ".."))
        else:
            print("❌ StepMania.exe not found. Exiting.")
            exit(1)

    # Save location to cache
    with open(CACHE_FILE, "w") as f:
        f.write(stepmania_dir)

    print(f"✅ StepMania location saved: {stepmania_dir}")
    return stepmania_dir

# Locate StepMania root directory
STEPmania_ROOT_DIR = get_stepmania_directory()

# Set songs directory relative to StepMania root
STEPMANIA_SONGS_DIR = os.path.join(STEPmania_ROOT_DIR, "Songs", "AutoDownloaded")

# Ensure the directory exists
os.makedirs(STEPMANIA_SONGS_DIR, exist_ok=True)

# Target URL for the AJAX search
url = "https://zenius-i-vanisher.com/v5.2/simfiles_search_ajax.php"

# Headers (mimic a real browser request)
headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/134.0.0.0 Safari/537.36",
    "Content-Type": "application/x-www-form-urlencoded",
    "Origin": "https://zenius-i-vanisher.com",
    "Referer": "https://zenius-i-vanisher.com/v5.2/simfiles.php"
}

print(f"✅ StepMania Songs Directory: {STEPMANIA_SONGS_DIR}")

while True:
    # User input for filtering
    songtitle = input("Song Title: ")
    songartist = input("Song Artist: ")

    # Data payload
    data = {
        "songtitle": songtitle,
        "songartist": songartist
    }

    # Send the POST request
    response = requests.post(url, headers=headers, data=data)
    html = response.text

    # Fix unescaped '&' characters (workaround for XML parsing)
    html = re.sub(r'&(?!amp;|lt;|gt;)', '&amp;', html)

    # Wrap response in <root> to allow parsing as XML
    root = ET.ElementTree(ET.fromstring(f"<root>{html}</root>"))

    # Find all table rows <tr> (skip headers)
    rows = root.findall(".//tr")

    # Store parsed results
    search_results = []

    for row in rows[2:]:  # Skip first two headers
        columns = row.findall("td")
        if len(columns) < 4:
            continue  # Skip malformed rows

        # Extract song name
        name_tag = columns[0].find("a")
        song_name = name_tag.text.strip() if name_tag is not None else "Unknown"
        song_link = "https://zenius-i-vanisher.com/v5.2/" + name_tag.attrib["href"] if name_tag is not None else "No link"

        # Extract difficulty levels
        sp_difficulty = columns[1].text.strip() if columns[1].text else "-"
        dp_difficulty = columns[2].text.strip() if columns[2].text else "-"

        # Extract category name
        category_tag = columns[3].find("a")
        category = category_tag.text.strip() if category_tag is not None else "Unknown"

        # Extract simfile ID from the song link
        simfile_id = re.search(r"simfileid=(\d+)", song_link)
        simfile_id = simfile_id.group(1) if simfile_id else None

        # Store result
        search_results.append({
            "name": song_name,
            "link": song_link,
            "sp": sp_difficulty,
            "dp": dp_difficulty,
            "category": category,
            "simfile_id": simfile_id  # Store extracted simfile ID
        })


    if len(search_results) == 0:
        print("No Results Found!")
        continue
    print(f"Found {len(search_results)} results!")
    i = 0
    while True:
        z = None
        
        if len(search_results) <= i+10 and i > len(search_results) - 10:
            print(f"\nSearch Results {i} to {len(search_results)}:\n")
            for j, result in enumerate(search_results[i:len(search_results)]):
                print(f"[{j}]: {result['name']} ({result['category']})")
                print(f"   SP: {result['sp']} | DP: {result['dp']}")
            z = input("Select a track (0-9) or 'n' to start at the beginning of the search or 's' to search again or 'x' to exit: ")
        else:
            print(f"\nSearch Results {i} to {i+10}:\n")
            for j, result in enumerate(search_results[i:
                                                      i+10]):
                print(f"[{j}]: {result['name']} ({result['category']})")
                print(f"   SP: {result['sp']} | DP: {result['dp']}")
            
            z = input("Select a track (0-9) or 'n' for next page or 's' to search again or 'x' to exit: ")

        

        try:
            choice = int(z)
            if 0 <= choice < min(10, len(search_results) - i):
                selected = search_results[i + choice]

                print(f"\nYou selected: {selected['name']}")
                print(f"Category: {selected['category']}")
                print(f"SP: {selected['sp']} | DP: {selected['dp']}")
                print(f"Download: {selected['link']}")

                # If we have a valid simfile ID, download the file
                if selected["simfile_id"]:
                    simfile_id = selected["simfile_id"]
                    download_url = f"https://zenius-i-vanisher.com/v5.2/download.php?type=ddrsimfile&simfileid={simfile_id}"
                    
                    print(f"Downloading from: {download_url}")
                    
                    # Set up paths
                    zip_filename = os.path.join(STEPMANIA_SONGS_DIR, f"{selected['name']}.zip")
                    temp_extract_folder = os.path.join(STEPMANIA_SONGS_DIR, f"{selected['name']}_temp")
                    final_extract_folder = os.path.join(STEPMANIA_SONGS_DIR, selected["name"])

                    # Download the ZIP file
                    response = requests.get(download_url, headers=headers, stream=True)
                    with open(zip_filename, "wb") as f:
                        for chunk in response.iter_content(1024):
                            f.write(chunk)
                    
                    print(f"Downloaded to: {zip_filename}")

                    # Extract the ZIP file to a temp folder
                    with zipfile.ZipFile(zip_filename, "r") as zip_ref:
                        zip_ref.extractall(temp_extract_folder)

                    print(f"Extracted to temporary location: {temp_extract_folder}")

                    # Check if the ZIP contains a single top-level folder
                    extracted_contents = os.listdir(temp_extract_folder)
                    if len(extracted_contents) == 1 and os.path.isdir(os.path.join(temp_extract_folder, extracted_contents[0])):
                        # Move the contents one level up
                        extracted_main_folder = os.path.join(temp_extract_folder, extracted_contents[0])
                        shutil.move(extracted_main_folder, final_extract_folder)
                    else:
                        # Otherwise, move everything inside temp_extract_folder to the final folder
                        os.makedirs(final_extract_folder, exist_ok=True)
                        for item in extracted_contents:
                            shutil.move(os.path.join(temp_extract_folder, item), final_extract_folder)

                    print(f"Final extracted folder: {final_extract_folder}")

                    # Clean up
                    os.remove(zip_filename)
                    shutil.rmtree(temp_extract_folder, ignore_errors=True)
                    print("Cleanup complete.")
                    responserd = input("Continue with same search 'a' or try a new search 's' or exit 'x': ")
                    if responserd == 's':
                        break
                    elif responserd == 'x':
                        exit(0)
                    else:
                        continue
                else:
                    print('invalid sim file! Sorry this cant be downloaded!')
                    break
            else:
                print("Invalid selection. Try again.")
        except ValueError:
            if z == 'n':
                i += 10
                if i >= len(search_results):
                    i = 0  # Loop back to start
            elif z == 'x':
                print("Exiting...")
                exit(0)
            elif z == 's':
                break
            else:
                print("Please enter a valid number (0-9).")
