# Arrecife: process scope and preview cues

This is a first desktop UI slice, not a new theme or settings panel.
The inherited right-click, reset, search, preset and export controls
remain in place. No profile values or slicing rules change.

## Manual acceptance (Windows first)

1. In Prepare, switch between Global and Objects using the existing
   control. Check that the new line identifies the actual settings tab.
   With objects, plates, parts, and height ranges, verify the scope follows
   the tab instead of guessing from the active canvas item.
2. Import two identical models. Search for Top Z distance and modify only
   the first model. Use the existing per-setting reset; the other object
   and global profile should be unchanged.
3. Slice, change a toolpath-affecting setting and check that the native
   invalid-preview/export guard still applies. If Slice is available while
   Preview is shown, the tooltip should say to re-slice. Slice again and
   check that the hint goes away. Also test imported G-code preview.
4. At 1280×800 and Windows scaling at 125%, check that the scope stays
   readable, the tooltip expands long labels, the settings and keyboard
   focus remain reachable and there is no additional viewport panel.
   Repeat with light and dark appearance and with a screen reader.

## Not in this slice

Per-value text badges and mixed-selection redesign; a full Arrecife theme
or compact printer/filament header; isolation in the preview legend; and
instrumented Manta v5 status. New strings use existing translation hooks;
translations and visual checks are still required.
