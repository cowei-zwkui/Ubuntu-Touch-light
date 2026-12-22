#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Select the deployed Angelfish desktop entry for the current phone user."""
import ast
import os
from pathlib import Path
import re
import subprocess

if os.geteuid() == 0:
    raise SystemExit('Run inside the phone desktop user session, not as root.')
if 'VARIANT_ID=touch' not in Path('/etc/os-release').read_text():
    raise SystemExit('This helper is for the Ubuntu Touch phone only.')
desktop = Path('/usr/local/share/applications/org.kde.angelfish.desktop')
if not desktop.is_file() or not Path('/opt/light-angelfish-qt6/usr/bin/angelfish').is_file():
    raise SystemExit('Deploy the browser runtime, wrapper and desktop entry first.')
if subprocess.run(['pgrep', '-u', str(os.geteuid()), '-x', 'angelfish'],
                  stdout=subprocess.DEVNULL).returncode == 0:
    raise SystemExit('Close Angelfish first so it cannot overwrite the navigation setting.')
os.environ['XDG_CURRENT_DESKTOP'] = 'Lomiri'
for mime in ('x-scheme-handler/http', 'x-scheme-handler/https', 'text/html'):
    subprocess.run(['gio', 'mime', mime, desktop.name], check=True)
schema = 'com.lomiri.Shell.Launcher'
items = ast.literal_eval(subprocess.check_output(['gsettings', 'get', schema, 'items'], text=True))
items = [item.replace('application:///morph-browser.desktop',
                      'application:///org.kde.angelfish.desktop') for item in items]
if 'application:///org.kde.angelfish.desktop' not in items:
    items.append('application:///org.kde.angelfish.desktop')
subprocess.run(['gsettings', 'set', schema, 'items', repr(items)], check=True)
subprocess.run(['/usr/lib/aarch64-linux-gnu/lomiri-url-dispatcher/lomiri-update-directory',
                '/usr/local/share/lomiri-url-dispatcher/urls'], check=True)
settings = Path.home() / '.config/light-angelfish-qt6/angelfishrc'
settings.parent.mkdir(parents=True, exist_ok=True)
text = settings.read_text() if settings.exists() else ''
section = re.search(r'(?m)^\[NavigationBar\]\s*\n', text)
if section:
    end = re.search(r'(?m)^\[', text[section.end():])
    stop = section.end() + end.start() if end else len(text)
    content = text[section.end():stop]
    if re.search(r'(?m)^navBarBack=', content):
        content = re.sub(r'(?m)^navBarBack=.*$', 'navBarBack=true', content)
    else:
        content = 'navBarBack=true\n' + content
    text = text[:section.end()] + content + text[stop:]
else:
    text += '\n[NavigationBar]\nnavBarBack=true\n'
temporary = settings.with_suffix('.light-new')
temporary.write_text(text)
temporary.chmod(settings.stat().st_mode & 0o777 if settings.exists() else 0o600)
temporary.replace(settings)
print('Configured this user; existing browser data was retained.')
