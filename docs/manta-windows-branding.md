# MantaSlicer on Windows

The Windows build uses the MantaSlicer product and window names, the
approved Arrecife icon, and separate NSIS installation and uninstall
registry identities. Regular installations use `%APPDATA%\MantaSlicer`
for settings. A portable `data_dir` beside the app, or an explicit
`--datadir`, still takes precedence. It does not migrate the OrcaSlicer
profile folder; import profiles from the app if needed.

The on-disk launcher inside the install is still `orca-slicer.exe`.
Keep that, the DLL, the translation catalog key, and the file-format
identity stable for the existing launcher, profile formats and plugins.
The installer and its shortcuts show MantaSlicer instead. The About
dialog preserves upstream credits and the license.

The fork does not register upstream file-association or URL handlers on
Windows, and it does not offer OrcaSlicer binaries as updates. The manual
update action opens this fork's Releases page. The fork does not produce
a Store package with OrcaSlicer's identity. File imports inside the app
remain available. macOS and Linux have not been rebranded by this change.

## Windows acceptance before release

1. Build the x64 Windows installer and repeat for ARM64 if distributing it.
   Confirm version metadata, Start menu and taskbar icon, and the portable
   artifact. The executable properties should show product **MantaSlicer**.
2. Install on a test Windows account where OrcaSlicer already exists.
   Check Program Files, Apps & Features, both shortcuts, and each
   application's separate profile folder. Launch both and open a 3MF in
   Manta using File → Open. No existing default file or URL handler should
   change.
3. Uninstall only MantaSlicer. Verify OrcaSlicer still starts and can read
   its own profiles. Repeat for the portable folder without an installer.
4. Check a manually initiated update opens this fork's Releases page and
   startup does not offer an upstream updater.

This change does not create an installer release or a verified Windows
installation by itself.
