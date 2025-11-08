

## Features
- Parses inline and block LaTeX expressions in Notion pages.
- Converts them into rendered inline math or block equations.
- Recursively converts math in subpages.
- Supports faster **copy mode** that renders into a new page instead of modifying in-place.
- Handles rate-limiting automatically (3 requests/sec).
- CLI interface.

### Limitations
  - Pages in a database are fine. However, you can't use a database as the parent page to copy into.
  - Notion formatting is weird and I haven't figured everything out. 
    - For example, the default reddish color of inline `code` won't be preserved (it will use normal default grey color) even though according to the API all metadata is identical. 

### Notes on in place vs Copy Mode
  - Copy mode is faster than in-place modification since it uses only a single api call.
  - It's also safer and more flexible since you can preview the result before copy/pasting what you want.
  - However, in-place modification is pretty convenient for smaller pages or if you don't need instant results, and you can always start the script then go work on other pages.
  - Also, in-place mode can recursively render math in subpages.
  - I'd use copy mode to test out your use cases, then once you're confident with the results, you can use in-place mode. 

## Usage

### Prerequisites
- Python 3.10+
- Notion integration secret with read/write access to the pages you want to convert
  - https://www.notion.so/my-integrations
- ID or url of the page you want to convert
  - Click three dots in top right of page then "Copy link" or use shortcut (CMD+L on mac)

### Setup
1. Clone the repo
2. Create a virtual environment: `python -m venv .venv`
3. Activate the virtual environment: `source .venv/bin/activate`
4. Pip install the requirements: `pip install -r requirements.txt`
5. Create a `.env` file with your integration secret (see `.env.example`)
6. To see available run options: `python main.py --help`

### Keyboard Shortcuts
You will probably want to set up some keyboard shortcuts to quickly run this script while working in Notion.

The process will depend on your operating system, how you set up the project, 
and how you want to use the script, but here is what I did on macOS using Automator:

1. Open Automator and create a new "Quick Action" with "no input" in "Notion"
2. Select "Run Shell Script" as the action and add the following script:
    ```sh
    #!/bin/bash
    set -e  # Exit if any command fails
    
    # Copy current page url using CMD+L shortcut
    osascript <<'EOF'
    tell application "Notion" to activate
    delay 0.2
    tell application "System Events"
        key code 37 using command down
    end tell
    delay 0.3
    EOF
    
    # Get URL from clipboard
    url=$(pbpaste)
    
    # Go to project directory and activate virtual environment
    cd /Path/To/notion-math-converter
    source .venv/bin/activate
   
    # Run script with page url and whatever options you want. 
    # Here I'm inserting a copy into the same page.
    python main.py "$url" --copy --parent "$url"
    
    # Show notification once script is complete
    osascript -e 'display notification "KaTeX conversion complete!" with title "Notion Math Converter"'
    ```
3. Go to System Settings > Keyboard > Keyboard Shortcuts > App Shortcuts and add the action you just created.
