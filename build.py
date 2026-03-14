#!/usr/bin/env python3
"""
Build script for DDRDownloader - builds for current platform and copies outputs to Desktop
"""

import os
import sys
import subprocess
import shutil
from pathlib import Path

def get_desktop_path():
    """Get the Desktop path for current platform"""
    if sys.platform == "win32":
        desktop = Path.home() / "Desktop"
    else:  # Linux/macOS
        desktop = Path.home() / "Desktop"
    return desktop

def run_build(spec_file, output_dir="dist"):
    """Run PyInstaller with the given spec file"""
    print(f"\n{'='*60}")
    print(f"Building: {spec_file}")
    print(f"{'='*60}")
    
    try:
        result = subprocess.run(
            [sys.executable, "-m", "pyinstaller", spec_file],
            cwd=os.path.dirname(os.path.abspath(__file__)),
            check=True
        )
        print(f"✓ Successfully built {spec_file}")
        return True
    except subprocess.CalledProcessError as e:
        print(f"✗ Failed to build {spec_file}: {e}")
        return False

def copy_to_desktop(source_file, desktop_path):
    """Copy built executable to Desktop"""
    if not source_file.exists():
        print(f"✗ Source file not found: {source_file}")
        return False
    
    destination = desktop_path / source_file.name
    try:
        shutil.copy2(source_file, destination)
        print(f"✓ Copied {source_file.name} to Desktop")
        return True
    except Exception as e:
        print(f"✗ Failed to copy {source_file.name}: {e}")
        return False

def main():
    script_dir = Path(os.path.dirname(os.path.abspath(__file__)))
    desktop = get_desktop_path()
    
    print(f"🔨 DDRDownloader Build Script")
    print(f"Platform: {sys.platform}")
    print(f"Desktop: {desktop}")
    
    # Determine which specs to use based on platform
    if sys.platform == "win32":
        specs = [
            "DDRDownloader.spec",
            "DDRDownloader2.spec"
        ]
    else:  # Linux/macOS
        specs = [
            "DDRDownloader_linux.spec",
            "DDRDownloader2_linux.spec"
        ]
    
    # Build all specs
    all_success = True
    for spec in specs:
        spec_path = script_dir / spec
        if not spec_path.exists():
            print(f"✗ Spec file not found: {spec}")
            all_success = False
            continue
        
        if not run_build(str(spec_path)):
            all_success = False
    
    # Copy outputs to Desktop
    print(f"\n{'='*60}")
    print("Copying executables to Desktop...")
    print(f"{'='*60}")
    
    dist_dir = script_dir / "dist"
    if dist_dir.exists():
        for executable in dist_dir.glob("*"):
            if executable.is_file() and executable.name not in ["base_library.zip"]:
                copy_to_desktop(executable, desktop)
    else:
        print("✗ dist directory not found")
        all_success = False
    
    # Summary
    print(f"\n{'='*60}")
    if all_success:
        print("✓ Build completed successfully!")
        print(f"Executables copied to: {desktop}")
    else:
        print("✗ Build completed with errors")
        sys.exit(1)

if __name__ == "__main__":
    main()
