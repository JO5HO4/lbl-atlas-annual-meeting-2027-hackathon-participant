---
name: submit
description: Upload a hackathon submission to the leaderboard (checks it first, asks before uploading, keeps a local log of what was submitted). Only when the user asks to submit.
argument-hint: "[file, default submissions/mine.py]"
disable-model-invocation: true
---

Submit a file to the hackathon leaderboard. Each person gets **5 scored submissions**; later
uploads are ignored, so never upload without the user's explicit go-ahead in this conversation.

1. **File.** Use the requested file, defaulting to `submissions/mine.py`. If that does not exist, ask
   which file to submit.

2. **Leaderboard name.** Read `.leaderboard_name` (one line) in the repo root. If it is missing,
   ask the user for the name they want on the leaderboard; never invent one. It must be letters,
   digits and `-` only, up to 40 characters (no `_`, no spaces; shown in lower case).
   Start with a letter or digit and avoid the reserved name `baseline`. Save it to
   `.leaderboard_name`. Remind them to use the same name in the end-of-session survey.

3. **Submissions used.** Count the lines of `.submissions.log` (0 if missing). If 5 or more,
   tell the user their limit is reached (further uploads are ignored by the scorer) and stop
   unless they insist. This log only knows about submissions made from this folder.

4. **Check.** Run `python check_submission.py <file> --name <name>`. Proceed only on a successful
   exit with OK. Otherwise show the problems, offer to fix them, and stop: do not upload a failing file.

5. **Confirm.** Show the user: the file, the leaderboard name, the dev mean Z from the check,
   and "submission N of 5". Ask "Upload now?" and wait for a clear yes.

6. **Upload** (on Windows use `curl.exe` instead of `curl`):
   ```
   curl -sS --fail -T <file> https://cernbox.cern.ch/remote.php/dav/public-files/maehWTRs7sGkhSs/<name>.py
   ```
   Success is a reply like `{"filename":"<name>_x7k2p.py"}` (the random suffix is normal).
   Anything else (an error, an HTML page, no reply) leaves the upload unconfirmed. Do not retry automatically.
   Show the output, do not log it, and suggest the browser upload page https://cernbox.cern.ch/s/maehWTRs7sGkhSs
   (drag and drop the file, named `<name>.py`).

7. **Record.** Create `submissions/submitted/` if needed. Copy the file to `submissions/submitted/<YYYYmmdd-HHMMSS>_<original file name>`
   and append one tab-separated line to `.submissions.log`: time, name, original file path,
   saved copy path, dev mean Z, the server's filename.

8. **Tell the user:** it is on its way to the live leaderboard (scored within a minute or two;
   if their code crashes, the error shows in the status column). Their best submission on the
   public test pairs is the one that counts; N of 5 used.
