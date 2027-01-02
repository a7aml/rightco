# How Right.co keeps people safe

Right.co AI interviews founders, finds who they really need, and suggests co-founders.
**The AI suggests. People decide. A human steps in when something goes wrong.**

## Human approval

| Step | What the AI does | Who decides |
|---|---|---|
| Profile | Writes a summary | The user edits and confirms it |
| Match | Suggests the best two people | The user chooses whom to contact, and sees the exact message first |
| Interview | Asks about what is still unknown, with at most five questions | The other person agrees first |
| Private chat | Writes a short summary | Both people. One no keeps the chat closed |
| Leaving | Nothing | Either person can end the connection at any time |

**One exception:** Sample people are invented, so nobody is there to click. The app agrees, answers and
says yes for them. The backend allows this only for accounts marked as Sample, never for a real person.

## Escalation to a person

1. The AI marks a message as distress, danger or a request for professional advice.
2. The app shows a fixed text written by us, with a "Get help" button. The AI cannot send a report.
3. The user writes a report and clicks Send. Chat messages are included only if the user ticks a box.
4. A reviewer reads it, sets a status and answers. The user reads the answer in the app.

After distress or danger, the AI saves nothing to the profile and cannot finish the interview. Those
messages are also left out when the interview summary is written, because someone else reads it.

## Data protection

- Other people see "Person A", never a name or an email. Names stay hidden in the chat too.
- Names, emails, phone numbers and links are removed from the texts that other people read.
- Other people see only a profile its owner confirmed, and never its Money, even after both say yes.
  An interview summary can mention money, and the app says so before the interview.
- The search never sends names, emails or Money to OpenAI.
- Users can download their data and delete their account. Deletion removes it from the app immediately.
- The privacy page explains what is stored, who sees it and what OpenAI receives.

## Security

- Passwords use Argon2id. Access tokens last 15 minutes, and a reused refresh token ends the login.
- Every request checks who owns the data. Other people's data looks as if it does not exist.
- What people write reaches the AI as marked data, never as instructions.
- The AI's answers must match a fixed structure before they are saved.
- Logins, messages, searches, reports, other changes and daily AI spending are limited.
- The database connection is encrypted, and the server must prove its identity.
- The full list is in the [security checklist](SECURITY.md).

## Errors

- A failed AI call never loses the user's message, which can be tried again.
- An answer that breaks the rules gets one more attempt, and then stops safely.
- Users see simple messages. Logs never contain what people wrote.

## Known limits

- The search suggests only Sample people for now.
- A detail in someone's story can still show who they are, and people can share their name in the chat.
- The AI can miss a sign of distress, so "Get help" is always in the menu.
- Reviewers get no email about a new report. They have to open the Reports page.
- Right.co is not an emergency service.
- Emails are not verified, and there is no password reset yet.
