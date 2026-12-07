# Tiger Python Tutor

A Towson black-and-gold desktop tutor for introductory Python. Ask about variables, loops, conditionals, functions, or lists. **Auto** infers the kind of help you want, and **Tutor shortcuts** lets you choose a specific type of help.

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

On macOS with Homebrew Python 3.14, install its matching GUI package with `brew install python-tk@3.14` and use `/opt/homebrew/bin/python3.14` on Apple Silicon. If `ensurepip` fails because Python loads an incompatible Expat library, the following workaround was verified on the development Mac with Homebrew Expat installed. Start with a fresh `.venv` built for this interpreter.

```sh
DYLD_LIBRARY_PATH=/opt/homebrew/opt/expat/lib /opt/homebrew/bin/python3.14 -m venv .venv &&
DYLD_LIBRARY_PATH=/opt/homebrew/opt/expat/lib .venv/bin/python -m pip install -r requirements.txt
```

## Try an exercise

Keep **Auto** selected and ask for an exercise that sums the integers from 1 through 5 without revealing the solution. Paste your code into the same chat and ask, “Does this solve the exercise?” Then click **Send**. Keeping both turns in the same chat lets the tutor refer to the original exercise.

## Evaluation and demo

Start a new chat for each standalone case. Submit the exercise attempt in the same chat as the practice task.

| Case | Try this | Check the reply |
| --- | --- | --- |
| Explain | Explain what a Python function does to someone new to programming. | Defines a function and distinguishes defining it from calling it. |
| Code example | Show an annotated loop that prints 1 through 3. | Gives runnable code and the expected output. |
| Debug | Ask why `for i in range(3)` followed by an indented `print(i)` raises a syntax error. | Explains the missing colon and shows the minimal fix. |
| Practice | Give me an exercise to sum the integers from 1 through 5 using a loop. Keep the solution for later. | Gives the task, expected result of 15, and a hint. |
| Exercise follow-up | Submit an accumulator loop that uses `range(1, 5)` for the preceding exercise and ask the tutor to check it. | Recognizes the accumulator and explains why the loop stops before 5. |

Score each reply from 0 to 2 for correctness, clarity, and educational usefulness. Use 0 for a missing or misleading result, 1 for a partial result, and 2 when the reply meets the criterion. In the initial live run, the five cases scored 29/30. The Explain reply was accurate but gave four examples and introduced several advanced concepts, which lowered its clarity score. This was a single run.

For the video, show all five cases, explain the evaluation scores, and show the app's input and output token counts. In the recorded evaluation, the practice task used 253 input tokens and the follow-up used 490. The follow-up included the earlier conversation and used different mode instructions. The two turns cost an estimated **$0.003862**, and the full five-case run cost about **$0.009418**. [GPT-5 mini pricing](https://developers.openai.com/api/docs/models/gpt-5-mini)

### Tokenization example

With the GPT-5 mini encoding, `Explain what a Python function does.` splits into seven tokens. The spaces in the following list are part of the tokens.

```text
["Explain", " what", " a", " Python", " function", " does", "."]
```

Use `tiktoken.encoding_for_model("gpt-5-mini")` to reproduce the split. Use the API-reported counts for cost estimates because a real request includes tutor instructions and any earlier conversation turns. Output usage can include reasoning tokens as well as visible text. [OpenAI tokenizer guide](https://developers.openai.com/cookbook/examples/how_to_count_tokens_with_tiktoken)
