# Backup, restore, upgrade and uninstall

Use the application Backup command to produce an .ngfpack outside the working
.ngfproj. It captures a consistent SQLite snapshot, evidence objects and registered
reports with hashes. Never copy only project.sqlite while a writer is open. Keep
independent copies and test restoring to a new destination. A ZIP evidence report
contains selected activity evidence and is not a restorable project backup.

Restore through Start > Restore project, choose a NEW .ngfproj folder, and open it.
Path traversal, invalid hashes and incompatible formats are rejected. One writable
session per project is allowed. Do not put working projects on unsupported network
or synchronized storage. Keep project/user data outside the installation directory.

Close the app before installer upgrades. Back up each project first and retain the
old installer. The current storage schema is 2: older supported schema 1 gets an
automatic sibling pre-migration backup before the transaction. Failed migration
rolls back. Newer/unknown schema or project-format versions are rejected; no downgrade
is attempted. Installer replacement is distinct from project-schema migration; use
an independent restored copy when comparing versions. This release introduces no
new schema. Automated schema tests are not a historical installer-upgrade test.

Uninstall from Windows Installed Apps or the Start menu shortcut. Registered program
files/shortcuts are removed; external projects/backups and unregistered user-created
files are preserved. No wildcard project deletion or automatic data cleanup is used.
Settings in user application data are retained. Confirm important backups independently.
