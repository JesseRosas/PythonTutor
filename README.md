# Tiger Python Tutor

A Towson black-and-gold desktop tutor for introductory Python. Ask about variables, loops, conditionals, functions, or lists.

## Run locally

### 1. Open the project

Clone or download this repository. In VS Code, open the folder containing `tutor.py` and `requirements.txt`, then choose **Terminal → New Terminal**. Run the following commands from that folder.

### 2. Check that Tkinter works

Tkinter is the Python library that opens the tutor window. Test it with:

```sh
python3 -m tkinter
```

If a small demo window opens, close it and continue. If the command fails, use a Python installation with Tkinter support before moving on.

### 3. Create a virtual environment and install dependencies

The first command creates a project-local environment called `.venv`. Once it succeeds, run the second command to install the required packages.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
```

### 4. Add your OpenAI API key

Create a file named `.env` next to `tutor.py`. Replace the placeholder below with your own key from an OpenAI API project with available credits, then save the file.

```dotenv
OPENAI_API_KEY=your_openai_api_key_here
```

Git ignores `.env`. The app uses `gpt-5-mini` by default. To use a different Responses API model available to your project, set `OPENAI_MODEL` in the same file.

### 5. Launch and test the tutor

Run this command from the project folder each time you want to open the app.

```sh
.venv/bin/python tutor.py
```

Leave **Auto** selected, type “What does a Python function do?” and click **Send**. The mode label should show **Auto → Explain**. A reply and token counts in the footer confirm the API connection is working.

## Automatic tutoring modes

With **Auto** selected, the app matches keywords and phrases locally each time you click **Send**. The GUI displays the mode before the API call, for example **Auto → Practice**, and the request uses that mode's instructions. Ordinary questions without a more specific cue use Explain. Use **Tutor shortcuts** to pick a mode manually or switch back to Auto.

Try asking for an exercise that sums the integers from 1 through 5. When the tutor gives you the task, paste your Python attempt into the same chat and click **Send**. Auto selects **Feedback** for a code-only attempt after a practice task so the tutor can check it against the original exercise.

