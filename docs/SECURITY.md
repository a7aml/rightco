# Security checklist

Checked on 2026-12-28 and again on 2026-12-31. **Of 20 findings, 19 are fixed and tested, and one is
accepted (16).** The rows about names, money, the two yeses and Sample people were updated on
2027-01-01, after those parts changed.

- **OK**: checked, no problem found.
- **Fixed**: it was a problem. The number is its place in the findings below.
- **Accept**: a known limit that we keep for now.
- **By hand**: cannot be seen in the code, so a person has to look at it.

## 1. Checklist

### Cross-site scripting (XSS) and the browser

| Check | Result |
|---|---|
| User and AI text is never shown as raw HTML | OK. React escapes it, and `dangerouslySetInnerHTML` and `eval` are not used |
| Links are never built from user text | OK. Only from ids and fixed pages |
| Access token is not in browser storage | OK. Memory only |
| External links cannot control our page | OK |
| Security headers (content policy, no framing, no type guessing) | **Fixed (2)** |
| Private API answers are not kept in the browser's cache | **Fixed (7)** |

### Authentication

| Check | Result |
|---|---|
| Passwords use Argon2id, 12 characters or more, common ones refused | OK |
| Wrong email and wrong password look the same, also in timing | OK |
| Access token lasts 15 minutes, with a fixed algorithm and required claims | OK |
| Refresh token is random, stored only as a hash, and replaced on every use | OK |
| Reusing an old refresh token ends that login | OK |
| Cookie is HttpOnly, Secure and SameSite, and cannot be insecure online | OK |
| Cookie endpoints check Origin and our own header (CSRF) | OK |
| Names cannot contain invisible or control characters | **Fixed (4, 18)** |
| A malformed password gets a clear answer | **Fixed (19)** |
| "Log out everywhere" also stops the current access token | Accept. It ends within 15 minutes |
| Email verification, password reset, password change | Accept. Not built. Signup also shows if an email is registered |
| Second login step for admins | Accept. Not built |

### Authorization

| Check | Result |
|---|---|
| Every endpoint needs a token, except signup, login, refresh, logout and starting a demo. A demo is a temporary account without a password, deleted after 7 days | OK. A test fails if a new endpoint is not listed |
| Every request checks who owns the data, and answers 404 for others | OK |
| An ended connection stays ended | **Fixed (15)** |
| After a request is declined, its sender can still read the profile without money | Accept (16) |
| Only the right person can accept, decide on or end a connection | OK |
| A chat opens only after both people said yes | OK, and tested |
| Only a Sample person can agree without a click | OK, and tested. The backend checks the account |
| Nobody else can read a profile's Money | OK, and tested. The shared copy has no Money |
| Nobody else can read a user's name or email | OK, and tested. Every answer shows a letter instead |
| Admin right is checked in the database on every request | OK. No endpoint can grant it |

### SQL injection and input

| Check | Result |
|---|---|
| All values are sent as query parameters | OK. Queries built with f-strings contain only our own fixed text |
| Input is checked with Pydantic and has a maximum length | OK, except names (**Fixed (4)**) |
| The size of a request is limited before it is read | **Fixed (3)** |
| Recordings are limited in size and type, and never stored | OK |

### Rate limiting and spending

| Check | Result |
|---|---|
| Signup, login and refresh, by IP and account | OK |
| Demo: 10 starts per IP and 40 AI calls per demo, each day | OK |
| AI messages, recordings, searches and confirmations, by user | OK |
| Private messages, reports, downloads and deletion, by user | OK |
| Other changes, such as profile edits and connection answers | **Fixed (9)** |
| Reading, logging out and admin answers | **Fixed (17)** |
| Old counters are deleted, and IP addresses are not kept readable | **Fixed (6)** |
| Daily OpenAI spending limit, safe with simultaneous calls | **Fixed (12)** |
| Recordings with almost no sound can be longer than their size suggests | Accept. The real cost still counts afterwards |
| One user cannot use the whole daily AI budget | Accept. Each user has request limits, but the budget is shared |
| Someone can block a login for 15 minutes with wrong passwords | **Fixed (13)** for one address. With several addresses it is still possible, which we accept |

### API

| Check | Result |
|---|---|
| Users never see a stack trace | OK |
| Public API docs are off | OK |
| Other websites cannot read the API (CORS) | OK. No other website is allowed |
| Important security events are logged, without personal data | **Fixed (8)** |
| HTTPS online | By hand. The host provides it |

### Secrets and `.env`

| Check | Result |
|---|---|
| `.env` and `table.txt` are ignored and were never committed | OK. The whole git history was searched |
| No keys in the git history or the built frontend | OK |
| `JWT_SECRET` is strong and required | **Fixed (20)**. The old README example is refused |
| `.env.example` has only empty values | OK |
| Secrets are hidden in startup errors | OK |

### Database

| Check | Result |
|---|---|
| Row Level Security on every table, with no policies | OK in our migrations, and tested |
| The same is true in the real Supabase database | OK. Checked on 2027-01-01, after migration 0013 |
| Connection is encrypted, and the server's identity is checked | **Fixed (1)** |
| Supabase's public roles have no rights on our tables | **Fixed (5)** |
| The app uses a database user with few rights | Accept for now. It uses the owner, `postgres`. Change this before real users |
| Tests can never touch the real database | OK |
| Deleting an account deletes its data | OK, and tested |
| Backups | By hand |

### AI and prompt injection

| Check | Result |
|---|---|
| User text is sent as marked data, never as instructions | OK |
| AI output must match our schema before it is saved | OK |
| The AI cannot approve, connect or send anything by itself | OK. For Sample people our code does it, after the user's click |
| No names in the interview prompt | **Fixed (10)** |

### Packages

| Check | Result |
|---|---|
| Known security problems in Python and npm packages | OK. None found by `pip-audit` and `npm audit` |
| npm versions are locked | OK |
| All Python versions are locked | **Fixed (11)** |

## 2. Findings and fixes

No finding let a stranger read another user's data through the app.

| # | Level | Problem | Fix |
|---|---|---|---|
| 1 | High | The database connection could be unencrypted, and the certificate was never checked | Every database that is not on this computer needs encryption and Supabase's certificate |
| 2 | Medium | The site sent no security headers | `vercel.json` allows only our own scripts, and no other site can frame ours |
| 3 | Medium | A request could have any size. 60 MB was read before it was refused | Reading stops at 3 MB |
| 4 | Medium | A name made of a control character crashed the code that runs when someone accepts that user's request | Names need a letter, and hidden characters are refused |
| 5 | Medium | Supabase's public roles had full rights on all 16 tables, so Row Level Security was the only protection | Migration 0012 removed them, for future tables too |
| 6 | Low | Rate limit counters were never deleted and held readable IP addresses | Addresses are hashed, an IPv6 network counts as one, and old counters are deleted at login |
| 7 | Low | Private answers could stay in the browser's cache | Every API answer says "do not store" |
| 8 | Low | Attacks were not logged, and unexpected errors could log what a user wrote | Refused logins, reused tokens, reached limits and admin answers are logged without personal data. Errors are logged without their message |
| 9 | Low | Profile edits, connection answers and read marks had no limit | 60 changes a minute for each user |
| 10 | Low | The founder's first name reached the interview AI | It gets the opening message without the name |
| 11 | Low | Only direct Python packages had a fixed version | `backend/constraints.txt` locks all of them |
| 12 | High | A small file with a long recording cost far more than was reserved, so the daily limit could be passed | The reserve follows the size of the file |
| 13 | Medium | Ten wrong passwords locked the owner out for 15 minutes | 10 attempts for an email from one address, and 50 for an email in total |
| 14 | Medium | When someone edited their profile during an interview, the AI saw an empty profile | It gets the last confirmed one, without the name |
| 15 | Medium | A connection that ended during a search was suggested again | The search leaves out everyone who has a connection by then |
| 16 | Low | After a decline, the sender can still read the profile and its later changes | Accepted by the owner on 2026-12-31 |
| 17 | Low | Reading, logging out and admin answers had no limit | 300 reads and 60 changes a minute for each user, and 60 logouts in 15 minutes for each address |
| 18 | Low | A name of blank Korean letters looked empty | These letters are refused |
| 19 | Low | A password with half a character caused a server error | It is refused with a clear message |
| 20 | Low | The README had a fixed `JWT_SECRET`, which also worked online | The README makes a random one, and the app refuses the old one |

The tests are in `backend/tests`, most of them in `test_security.py`.

## 3. Before going online

- Import the whole repository on Vercel so that `vercel.json` is used, then check that the
  live site sends its headers and that HTTP redirects to HTTPS.
- Find out if the Supabase plan has backups.
- Turn on two-step login for Supabase, GitHub, OpenAI and Vercel.
- The Supabase certificate ends on 2031-04-26. Replace `backend/app/data/supabase_ca.crt` before then.
