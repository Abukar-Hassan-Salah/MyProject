# Fix for text displaying as icons/symbols

## What was wrong?
The application HTML contains ordinary English text, but the screenshot shows
letter-for-letter icons (a classic unwanted symbol-font substitution). The old
CSS requested `Inter` without shipping a font file. Some machines/browsers may
resolve that name to a damaged/misconfigured local font, or another stylesheet
or extension may override fonts.

## Changes in this version
- Removed the optional `Inter` font name from the app's body font stack.
- Forced widely available Windows text fonts (Arial/Helvetica/Tahoma) on all UI
  elements, while retaining a monospace stack for code.
- Added `?v=textfix2` to the CSS URL to bypass cached stylesheets.
- Added a regression check to verify the text font CSS and stylesheet URL.

## Update your local app
1. Stop the running application (Ctrl+C in its console window).
2. Back up your existing `edu_support_demo.sqlite3` database if you have saved
   demo records. **Do not delete it or replace it with another database file.**
3. Extract this ZIP into a new folder or copy the following files over your old
   app folder: `static/styles.css` and `templates/base.html`.
4. Run `RUN_WINDOWS.bat` again, and visit http://127.0.0.1:8000.
5. Press Ctrl+Shift+R (hard refresh). If necessary, try an incognito/private
   window with browser extensions disabled.

If the same text-icons issue occurs on other unrelated websites, inspect
browser font settings and any custom-font extension or damaged installed font.

**Reminder:** This is an educational prototype with fictional data; do not
make real decisions about students from its risk scores.
