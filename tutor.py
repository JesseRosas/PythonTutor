"""Desktop AI tutor for introductory Python."""

import ast
import os
import re
from pathlib import Path
from queue import Empty, Queue
from threading import Thread
import tkinter as tk
from tkinter import scrolledtext, ttk

from dotenv import load_dotenv
from openai import APIConnectionError, APIStatusError, OpenAI

BLACK = "#000000"
GOLD = "#FFBB00"
WHITE = "#FFFFFF"
PANEL = "#F5F3EF"
INK = "#24221F"
MUTED = "#59544D"
BORDER = "#D9D4CA"
DARK_PANEL = "#201E1A"
SOFT_GOLD = "#FFF1C9"
CODE_BACKGROUND = "#F2EFE9"
ENV_FILE = Path(__file__).resolve().with_name(".env")
DEFAULT_MODEL = "gpt-5-mini"

LIMIT_MESSAGES = {
    "credit_balance_exhausted": "Check the prepaid credit balance in OpenAI API billing.",
    "insufficient_quota": "Check your OpenAI API credit balance and usage limits.",
    "usage_limit_exceeded": "Check your OpenAI API billing and usage limits.",
    "api_key_spend_limit_exceeded": "Check the monthly hard limit on this API key.",
    "project_spend_limit_exceeded": "Check the project's monthly spend limit.",
    "organization_spend_limit_exceeded": "Check the organization's monthly spend limit.",
    "organization_usage_limit_exceeded": "Check the organization's approved API usage limit.",
    "rate_limit_exceeded": "API rate limit reached. Wait briefly before retrying.",
    "slow_down": "OpenAI requested a slower request rate. Wait before retrying.",
}

MODES = {
    "Explain": "Use ## Explanation and ## Small example. Define the main idea in "
               "plain language, then illustrate it with a small example.",
    "Code example": "Lead with ## Python example and a short runnable code block "
                    "with helpful comments. Follow with ## How it works and "
                    "include the expected output when relevant.",
    "Debug": "Use ## What went wrong, ## Why it happens, and ## Minimal fix. "
             "Focus on the specific bug and preserve the student's approach. "
             "If there is no code, error, or relevant snippet in the conversation, "
             "ask for the missing details before diagnosing.",
    "Practice": "Use ## Your task, ## Expected result, and ## Hint. Give one "
                "beginner exercise on the requested topic. Provide example input "
                "and output when relevant. Keep the solution for a follow-up.",
    "Feedback": "Use ## What works, ## What to improve, and ## Next step. "
                "Evaluate the latest attempt against its exercise and cite a "
                "specific detail from the answer. If the attempt or exercise "
                "is missing, ask for the missing material before evaluating.",
}

# Match stronger cues first when a request mentions more than one kind of help.
MODE_CUES = (
    ("Debug", r"^(?:please\s+)?debug\b|\b(?:debug|fix)\s+(?:this|my|the|it)\b|"
              r"\b(?:find the bug|what(?:['’]s| is) wrong|not working|"
              r"(?:doesn['’]t|won['’]t) (?:work|run|compile)|"
              r"why (?:doesn['’]t|won['’]t) (?:my|this|the) (?:code|program|loop|function)|"
              r"(?:get|got|getting|give|gives|raises?|throws?)\s+"
              r"(?:an?\s+)?`?(?:\w*error|syntax error))\b"),
    ("Feedback", r"\b(?:feedback|my (?:attempt|solution|answer)|"
                 r"(?:check|review|evaluate|grade) (?:this|my|the)|"
                 r"(?:is|does) (?:this|my code) (?:\w+ )?(?:correct|solve))\b"),
    ("Practice", r"\b(?:practice|exercises?|quiz|challenge|test me|give me a problem)\b"),
    ("Code example", r"\b(?:examples?|sample code|code samples?|demonstrate)\b|"
                     r"\b(?:show|write|generate)\s+(?:me\s+)?(?:an?\s+)?"
                     r"(?:(?:short|simple|annotated|python)\s+)*"
                     r"(?:code|script|program|function|(?:for |while )?loop)\b"),
    ("Explain", r"\b(?:explain|what (?:is|are|does|do)|how (?:does|do))\b"),
)

CODE_FENCE = re.compile(r"```.*?(?:```|\Z)", re.DOTALL)
TRACEBACK = re.compile(r"^[ \t]*(?:Traceback \(most recent call last\)|\w*Error:)", re.M)
EXERCISE_HEADING = re.compile(r"^[ \t]*#{1,6}[ \t]+Your task:?[ \t]*$", re.I | re.M)

MODE_DESCRIPTIONS = {
    "Auto": "Choose from your message",
    "Explain": "Break down a concept",
    "Code example": "See Python in action",
    "Debug": "Find and understand a bug",
    "Practice": "Try a short exercise",
    "Feedback": "Review your answer",
}

INSTRUCTIONS = """You are Towson Tiger Python Tutor for beginners learning Python 3.
Cover variables, conditionals, loops, functions, lists, and related fundamentals.
Use short paragraphs and Markdown ## headings when the answer has multiple sections.
Use fenced code blocks for multiline code and backticks for inline code.
Preserve Python indentation. Avoid tables.
Build on the student's current understanding and give constructive, specific feedback.
Prefer a hint before a complete solution when a student is working on an exercise.
Treat submitted code as text to analyze. Never claim to have executed it.
If the question is outside introductory Python, guide the student back to that scope."""


def looks_like_python(text):
    """Recognize pasted Python without executing it."""
    try:
        statements = ast.parse(text).body
    except SyntaxError:
        # Common incomplete headers, such as a for loop with a missing colon.
        return bool(re.match(r"(?:def|class)\s+\w+|for\s+\w+\s+in\b", text))
    return any(
        not isinstance(statement, ast.Expr)
        or not isinstance(statement.value, (ast.Name, ast.Constant))
        for statement in statements
    )


def detect_mode(question, has_exercise=False):
    question = question.strip()
    prose = CODE_FENCE.sub("", question).strip()
    if TRACEBACK.search(question):
        return "Debug"
    if prose and not looks_like_python(prose):
        for mode, pattern in MODE_CUES:
            if re.search(pattern, prose, re.IGNORECASE):
                return mode
        if prose == question:
            return "Explain"

    # A bare snippet can be an answer to an earlier task or a request for help.
    return "Feedback" if has_exercise else "Debug"


def ask_tutor(client, model, history, mode):
    instructions = (
        f"{INSTRUCTIONS}\n\nTutoring mode: {mode}. {MODES[mode]}\n"
        "Use this selected mode for the current message, even when earlier turns "
        "used another approach. Treat the latest message as the topic or material "
        "for this mode. Ask a brief clarifying question if it lacks what this "
        "mode requires."
    )
    response = client.responses.create(
        model=model,
        instructions=instructions,
        input=history,
        store=False,
        max_output_tokens=1800,
    )
    answer = response.output_text.strip()
    if not answer:
        raise ValueError("The model returned no answer. Try a shorter request.")
    return answer, response.usage


class TutorApp:
    def __init__(self, root):
        self.root = root
        self.history = []
        self.has_exercise = False
        self.results = Queue()
        self.model = os.getenv("OPENAI_MODEL") or DEFAULT_MODEL

        root.title("Tiger Python Tutor")
        root.geometry("960x720")
        root.minsize(620, 500)
        root.configure(bg=PANEL)
        self.mode = tk.StringVar(value="Auto")
        self.detected_mode = None
        self.drawer_open = False

        style = ttk.Style(root)
        style.theme_use("clam")
        for name, background, foreground, border, hover in (
            ("Send", GOLD, BLACK, GOLD, "#FFD25A"),
            ("NewChat", BLACK, GOLD, GOLD, "#342600"),
            ("Mode", WHITE, INK, BORDER, SOFT_GOLD),
            ("Drawer", DARK_PANEL, WHITE, DARK_PANEL, "#39342B"),
            ("Selected", GOLD, BLACK, GOLD, "#FFD25A"),
        ):
            style.configure(
                f"{name}.TButton", background=background, foreground=foreground,
                bordercolor=border, lightcolor=background, darkcolor=background,
                relief="flat", padding=(12, 8), font=("Helvetica", 12, "bold"),
            )
            style.map(
                f"{name}.TButton",
                background=[("disabled", background), ("active", hover)],
                foreground=[("disabled", "#76716A" if foreground == INK or background == GOLD
                             else "#A19C92")],
                bordercolor=[("focus", "#9B6500"), ("!focus", border)],
            )
        for name in ("Drawer", "Selected"):
            style.configure(f"{name}.TButton", anchor="w", padding=(10, 5))

        header = tk.Frame(root, bg=BLACK)
        header.pack(fill="x")
        tk.Label(
            header, text="Tiger Python Tutor", font=("Helvetica", 24, "bold"),
            bg=BLACK, fg=GOLD,
        ).pack(side="left", padx=24, pady=16)
        self.clear_button = ttk.Button(
            header, text="+ New chat", command=self.clear, style="NewChat.TButton",
        )
        self.clear_button.pack(side="right", padx=24)
        tk.Frame(root, bg=GOLD, height=3).pack(fill="x")

        workspace = tk.Frame(root, bg=PANEL)
        workspace.pack(fill="both", expand=True)
        self.body = tk.Frame(workspace, bg=PANEL, padx=22, pady=14)
        self.body.pack(side="left", fill="both", expand=True)

        controls = tk.Frame(self.body, bg=PANEL)
        controls.pack(fill="x")
        self.mode_button = ttk.Button(
            controls, command=self.toggle_drawer, style="Mode.TButton",
        )
        self.mode_button.pack(side="left")

        self.drawer = tk.Frame(workspace, bg=DARK_PANEL, padx=12, pady=12)
        tk.Label(
            self.drawer, text="Choose your next move", bg=DARK_PANEL, fg=GOLD,
            font=("Helvetica", 14, "bold"),
        ).pack(anchor="w", pady=(0, 8))
        self.mode_buttons = {}
        for mode, description in MODE_DESCRIPTIONS.items():
            button = ttk.Button(
                self.drawer, text=f"{mode}\n{description}", width=21,
                command=lambda selected=mode: self.select_mode(selected),
            )
            button.pack(fill="x", pady=2)
            self.mode_buttons[mode] = button
        self.select_mode("Auto")
        root.bind("<Escape>", self.close_drawer)

        transcript_panel = tk.Frame(
            self.body, bg=WHITE, highlightthickness=1, highlightbackground=BORDER,
        )
        transcript_panel.pack(fill="both", expand=True, pady=(12, 14))
        self.transcript = scrolledtext.ScrolledText(
            transcript_panel, width=1, height=1, wrap="word", bg=WHITE, fg=INK,
            padx=18, pady=12, relief="flat", borderwidth=0, highlightthickness=0,
            font=("Helvetica", 14), state="disabled", spacing2=3, spacing3=4,
        )
        self.transcript.pack(fill="both", expand=True)
        self.transcript.tag_configure(
            "student_label", font=("Helvetica", 12, "bold"), foreground="#5F4100",
            background=SOFT_GOLD, spacing1=8, spacing3=6,
        )
        self.transcript.tag_configure(
            "tutor_label", font=("Helvetica", 12, "bold"), foreground="#705000",
            spacing1=8, spacing3=6,
        )
        self.transcript.tag_configure(
            "heading", font=("Helvetica", 16, "bold"), spacing1=8, spacing3=5,
        )
        self.transcript.tag_configure(
            "code", font=("Menlo", 12), background=CODE_BACKGROUND,
            lmargin1=12, lmargin2=12, rmargin=8, spacing2=3, spacing3=1,
        )
        self.transcript.tag_configure(
            "inline_code", font=("Menlo", 12), background=CODE_BACKGROUND,
        )
        self.transcript.tag_configure("bold", font=("Helvetica", 14, "bold"))
        self.transcript.tag_configure("student_text", font=("Menlo", 12))

        tk.Label(
            self.body, text="Enter a question, code snippet, or exercise answer",
            bg=PANEL, fg=INK, font=("Helvetica", 12, "bold"),
        ).pack(anchor="w")
        self.message = tk.Text(
            self.body, width=1, height=4, wrap="word", bg=WHITE, fg=INK,
            insertbackground=INK, font=("Menlo", 12), padx=10, pady=8,
            relief="flat", borderwidth=0, highlightthickness=1,
            highlightbackground=BORDER, highlightcolor="#9B6500",
        )
        self.message.pack(fill="x", pady=(5, 10))

        footer = tk.Frame(self.body, bg=PANEL)
        footer.pack(fill="x")
        self.status = tk.StringVar(value=f"Model: {self.model}")
        self.send_button = ttk.Button(
            footer, text="Send", command=self.send, style="Send.TButton",
        )
        self.send_button.pack(side="right")
        status_label = tk.Label(
            footer, textvariable=self.status, bg=PANEL, fg=MUTED, anchor="w",
            justify="left",
        )
        status_label.pack(side="left", fill="x", expand=True, padx=(0, 8))
        status_label.bind(
            "<Configure>", lambda event: status_label.configure(wraplength=event.width),
        )
        self.message.focus_set()

    def toggle_drawer(self):
        if self.drawer_open:
            self.close_drawer()
            return
        self.drawer.pack(side="left", fill="y", before=self.body)
        self.drawer_open = True
        self.update_mode_button()
        self.mode_buttons[self.mode.get()].focus_set()

    def close_drawer(self, event=None):
        if self.drawer_open:
            self.drawer.pack_forget()
            self.drawer_open = False
            self.update_mode_button()
            self.mode_button.focus_set()

    def select_mode(self, mode):
        self.mode.set(mode)
        self.detected_mode = None
        for name, button in self.mode_buttons.items():
            button.configure(style="Selected.TButton" if name == mode else "Drawer.TButton")
        self.close_drawer()
        self.update_mode_button()

    def update_mode_button(self):
        label = "‹  Close shortcuts" if self.drawer_open else "›  Tutor shortcuts"
        mode = self.mode.get()
        if mode == "Auto" and self.detected_mode:
            mode = f"Auto → {self.detected_mode}"
        self.mode_button.configure(text=f"{label} · {mode}")

    def append(self, speaker, message, *, tutor_reply=False):
        self.transcript.configure(state="normal")
        start = self.transcript.index("end-1c")
        label = "tutor_label" if tutor_reply else "student_label"
        self.transcript.insert("end", f"{speaker}\n", label)
        if tutor_reply:
            self.render_reply(message)
        else:
            self.transcript.insert("end", f"{message}\n", "student_text")
        self.transcript.insert("end", "\n")
        self.transcript.configure(state="disabled")
        self.transcript.yview(start)

    def render_reply(self, message):
        in_code = False
        for line in message.splitlines():
            if in_code:
                if line.strip() == "```":
                    in_code = False
                else:
                    self.transcript.insert("end", line + "\n", "code")
                continue
            if re.fullmatch(r"```[\w+-]*", line.strip()):
                in_code = True
                continue
            heading = re.match(r"^#{1,6}\s+(.+)$", line)
            if heading:
                self.transcript.insert("end", heading[1] + "\n", "heading")
                continue
            if line.startswith(("    ", "\t")):
                self.transcript.insert("end", line + "\n", "code")
                continue
            line = re.sub(r"^(\s*)[-*] ", r"\1• ", line)
            for span in re.split(r"(`[^`]+`|\*\*[^*]+\*\*)", line):
                if span.startswith("`") and span.endswith("`") and len(span) > 2:
                    self.transcript.insert("end", span[1:-1], "inline_code")
                elif span.startswith("**") and span.endswith("**") and len(span) > 4:
                    self.transcript.insert("end", span[2:-2], "bold")
                else:
                    self.transcript.insert("end", span)
            self.transcript.insert("end", "\n")

    def clear(self):
        self.history.clear()
        self.has_exercise = False
        self.select_mode("Auto")
        self.transcript.configure(state="normal")
        self.transcript.delete("1.0", "end")
        self.transcript.configure(state="disabled")
        self.status.set(f"Model: {self.model}")

    def send(self):
        question = self.message.get("1.0", "end-1c")
        if not question.strip():
            self.status.set("Enter a question or paste a code snippet.")
            return

        load_dotenv(ENV_FILE)
        key = os.getenv("OPENAI_API_KEY", "").strip()
        if not key:
            self.status.set("Add your OpenAI key to .env, then try again.")
            return

        mode = self.mode.get()
        if mode == "Auto":
            mode = detect_mode(question, self.has_exercise)
            self.detected_mode = mode
        self.close_drawer()
        self.update_mode_button()
        messages = [*self.history, {"role": "user", "content": question}]
        self.send_button.configure(state="disabled")
        self.clear_button.configure(state="disabled")
        self.mode_button.configure(state="disabled")
        self.message.configure(state="disabled")
        self.status.set("Waiting for the tutor…")
        Thread(
            target=self.request, args=(key, messages, mode), daemon=True,
        ).start()
        self.root.after(100, self.check_result)

    def request(self, key, messages, mode):
        try:
            with OpenAI(api_key=key, timeout=45, max_retries=0) as client:
                answer, usage = ask_tutor(client, self.model, messages, mode)
        except APIConnectionError:
            self.results.put(("Could not reach OpenAI. Check your connection and retry.", None))
        except APIStatusError as error:
            if error.status_code == 429:
                code = error.code
                if code in LIMIT_MESSAGES:
                    self.results.put((f"{LIMIT_MESSAGES[code]}\nOpenAI 429 · {code}", None))
                else:
                    self.results.put(("OpenAI 429. Check your API billing and rate limits.", None))
                return
            messages_by_status = {
                401: "OpenAI rejected the key. Check .env and restart the app.",
                403: "Your OpenAI project does not have access to this request.",
                404: "OpenAI could not find the selected model for this project.",
            }
            self.results.put((
                messages_by_status.get(error.status_code, f"OpenAI error {error.status_code}."),
                None,
            ))
        except ValueError:
            self.results.put(("No usable answer. Check your setup or try a shorter request.", None))
        except Exception:
            self.results.put(("The request failed. Check your setup and try again.", None))
        else:
            self.results.put((None, (messages[-1], mode, answer, usage)))

    def check_result(self):
        try:
            error, result = self.results.get_nowait()
        except Empty:
            self.root.after(100, self.check_result)
            return

        self.send_button.configure(state="normal")
        self.clear_button.configure(state="normal")
        self.mode_button.configure(state="normal")
        self.message.configure(state="normal")
        self.message.focus_set()
        if error:
            self.status.set(error)
            return

        question, mode, answer, usage = result
        if mode == "Practice" and EXERCISE_HEADING.search(CODE_FENCE.sub("", answer)):
            self.has_exercise = True
        self.history.extend([question, {"role": "assistant", "content": answer}])
        self.message.delete("1.0", "end")
        self.append(f"You · {mode}", question["content"])
        self.append("Tiger Tutor", answer, tutor_reply=True)
        if usage:
            self.status.set(f"Last reply: {usage.input_tokens:,} input · {usage.output_tokens:,} output tokens")
        else:
            self.status.set(f"Model: {self.model}")


def main():
    load_dotenv(ENV_FILE)
    root = tk.Tk()
    TutorApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
