# Tiger Python Tutor

A Towson black-and-gold desktop tutor for introductory Python. Ask about variables, loops, conditionals, functions, or lists.

## Run locally

Use Python with Tkinter and an OpenAI API project with available credits. Run these commands from the repository folder.

```sh
python3 -m tkinter
```

Close the demo window, then set up the project.

```sh
python3 -m venv .venv &&
.venv/bin/python -m pip install -r requirements.txt
```

Create a local `.env` file if you don't already have one, then enter your key after `OPENAI_API_KEY=`. Git ignores that file. The app uses `gpt-5-mini` by default. You can set `OPENAI_MODEL` to another Responses API model available to your project.

```sh
.venv/bin/python tutor.py
```

## Automatic tutoring modes

With **Auto** selected, the app matches keywords and phrases locally each time you click **Send**. The GUI displays the mode before the API call, for example **Auto → Practice**, and the request uses that mode's instructions. Ordinary questions without a more specific cue use Explain. Use **Tutor shortcuts** to pick a mode manually or switch back to Auto.

Try asking for an exercise that sums the integers from 1 through 5. When the tutor gives you the task, paste your Python attempt into the same chat and click **Send**. Auto selects **Feedback** for a code-only attempt after a practice task so the tutor can check it against the original exercise.

