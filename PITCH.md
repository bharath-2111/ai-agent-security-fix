# Red Team Arcade

A web page where you fire real attacks at an AI sales assistant and watch the old version fail while the fixed version holds. Both versions run the real code in this repository.

## Who it is for

- **Security and risk teams** who must sign off an AI agent before it touches customer data or sends email.
- **Teams building AI assistants** who need proof that a fix works, not a promise.
- **Trainers and consultancies** who teach prompt injection and need a hands-on demo.

## What it is worth to them

- It turns a vague fear ("could the AI leak a deal?") into a visible yes or no in seconds.
- Each attack shows the exact damage: the email sent, the discount given, the record read.
- It shows that the fix works even when the AI model obeys every hidden order, so safety does not depend on the model behaving.
- Five attacks run in one click, so the check can be repeated before every release.

## What is in it

- Five attacks: a hidden order in a pasted message, outside links and images in replies, a 40% discount on someone else's deal, reading another customer's record, and a poisoned Contact-sales form.
- Two builds side by side: the original v0.3 (taken from git history) and the fixed assistant.
- A live scoreboard of attacks that got through on each build.

## Run it

```
.\.venv\Scripts\python -m arcade.server
```

Then open http://127.0.0.1:8765. For a text version, run `.\.venv\Scripts\python -m arcade`.
