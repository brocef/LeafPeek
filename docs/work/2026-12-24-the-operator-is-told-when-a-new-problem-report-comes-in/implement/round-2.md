# Implement round 2

This answers the second review, which came from Windows as a message. It found the change sound.

1. **Docker does not take the webhook's address from a plain `.env` or the environment,** as with the other secrets (`compose.yaml`). A missing one is fine.
2. **The line in the log is true in every case:** "it is not confirmed that anybody was told of what is new". The old one said "nobody could be told", also when Discord had the message and the database failed after that.
3. **Step 7 of "Being told of something new"** in `official-web-app/docs/official-site.md` names the other pages of Vercel on which a request to Discord can stand.
4. **Tests for rules that had none:** the 5 seconds, a database that goes away after the message was sent, that a process asks once also when it is asked twice at the same moment, and the schedule's minute.

**Left as the spec has it:** after every failure the site waits for 6 hours, also after a single error of Discord. No report is lost by it.
