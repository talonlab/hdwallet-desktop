#!/usr/bin/env python3

# Copyright © 2020-2024, Meheret Tesfaye Batu <meherett.batu@gmail.com>
#             2024, Abenezer Lulseged Wube <itsm3abena@gmail.com>
#             2024, Eyoel Tadesse <eyoel_tadesse@proton.me>
# Distributed under the MIT software license, see the accompanying
# file COPYING or https://opensource.org/license/mit

from pathlib import Path
from glob import glob

import sys
import shutil
import platform
import tempfile
import subprocess

from src.info import __version__, __description__

if platform.system() != "Linux":
    print("Unable to create a .rpm package on a non-Linux system!")
    sys.exit(1)

if shutil.which("rpmbuild") is None:
    print("Unable to find 'rpmbuild'. Install it first (Fedora: rpm-build, Debian/Ubuntu: rpm).")
    sys.exit(1)

app_version = __version__.lstrip("v")
app_name = "HDWallet"
app_description = __description__

build_root = Path("./dist")
build_root.mkdir(exist_ok=True)

# The frozen application is installed by cx_Freeze into this directory
install_dir = f"/usr/lib/{app_name}-{app_version}"
desktop_entry_path = f"/usr/share/applications/{app_name}.desktop"

# The bundled libraries carry no build-ids or debug symbols, so the
# checks that newer rpmbuild versions run on them have to be turned off.
prep_script = """%global debug_package %{nil}
%undefine _missing_build_ids_terminate_build
%global _build_id_links none
%setup -n %{name}-%{unmangled_version}
"""

# Older cx_Freeze versions copy the Qt libraries (ICU alone is ~38 MB) into every
# Qt plugin directory. Replace those copies with links to the ones in Qt/lib,
# otherwise the package grows from ~200 MB to ~1 GB installed.
install_script = f"""{sys.executable} setup.py install --skip-build --prefix=%{{_prefix}} --root=%{{buildroot}}
qt_dir="%{{buildroot}}%{{_prefix}}/lib/%{{name}}-%{{unmangled_version}}/lib/PySide6/Qt"
if [ -d "$qt_dir/plugins" ] && [ -d "$qt_dir/lib" ]; then
    find "$qt_dir/plugins" -mindepth 2 -maxdepth 2 -type f | while read -r plugin_file; do
        file_name=$(basename "$plugin_file")
        if [ -f "$qt_dir/lib/$file_name" ]; then
            ln -sf "../../lib/$file_name" "$plugin_file"
        fi
    done
fi
"""

post_install_script = f"""cat > {desktop_entry_path} << 'EOF'
[Desktop Entry]
Name={app_name}
Exec=/usr/bin/{app_name}
Icon={install_dir}/HDW-Logo.svg
Type=Application
Categories=Utility;
Comment={app_description}.
EOF
"""

# Only remove the menu entry on a real uninstall ($1 == 0), not on an upgrade
post_uninstall_script = f"""if [ "$1" = "0" ]; then
    rm -f {desktop_entry_path}
fi
"""

with tempfile.TemporaryDirectory() as scripts_dir:
    scripts = {
        "--prep-script": prep_script,
        "--install-script": install_script,
        "--post-install": post_install_script,
        "--post-uninstall": post_uninstall_script
    }
    command = [
        sys.executable, "setup.py", "bdist_rpm",
        "--dist-dir", str(build_root),
        "--group", "Applications/Utilities",
        # Everything the application needs is bundled, so don't let rpmbuild
        # turn the bundled libraries into requirements on system packages.
        "--no-autoreq"
    ]
    for index, (option, content) in enumerate(scripts.items()):
        script_path = Path(scripts_dir) / f"script_{index}.txt"
        script_path.write_text(content)
        command.extend([option, str(script_path)])

    try:
        subprocess.run(command, check=True)
    except subprocess.CalledProcessError as e:
        print("Failed to build the RPM:", e)
        sys.exit(1)

rpm_files = glob(f"{build_root}/{app_name}-{app_version}-*.rpm")
if not rpm_files:
    print("Failed to find the RPM in 'dist' after build.")
    sys.exit(1)

print(f"The .rpm package has been created as {rpm_files[0]}")
print(f"You can now install it with: sudo dnf install {rpm_files[0]}")
