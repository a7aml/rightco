import type { ReactNode } from 'react'

const CONTACT_EMAIL = import.meta.env.VITE_CONTACT_EMAIL

const SECTIONS: { title: string; body: ReactNode }[] = [
  {
    title: 'What we store',
    body: (
      <ul>
        <li>Your name and email, and your password in a form that nobody can read.</li>
        <li>Your chats with Right.co AI, and the profile and notes that come from those chats.</li>
        <li>Your matches, connections, interviews and messages to other founders.</li>
        <li>The reports you send to us.</li>
      </ul>
    ),
  },
  {
    title: 'Who can see it',
    body: (
      <ul>
        <li>
          Your matches and connections can read the profile you confirmed, except Money. They see a
          letter, such as Founder A, and never your name or email.
        </li>
        <li>
          Nobody else can read Money. If you agree to an interview, its short summary can include
          what you say about money.
        </li>
        <li>A chat opens only when both people say yes, and only those two can open it.</li>
        <li>
          If you send a report, a person at Right.co reads it. Your chat is only included if you choose
          that.
        </li>
        <li>
          The team that runs Right.co can reach the database to repair or protect it.
        </li>
      </ul>
    ),
  },
  {
    title: 'What goes to OpenAI',
    body: (
      <>
        <p>
          Right.co AI uses OpenAI. It receives what you write or say to Right.co AI, and the profile
          texts it needs to rewrite your profile, compare people or lead an interview.
        </p>
        <ul>
          <li>
            We do not send your email, your password, or your private chats with other founders.
          </li>
          <li>
            We leave Money out when we compare people. We remove your name, and the phone numbers and
            emails we recognise, from profiles before we compare or rewrite them.
          </li>
          <li>We ask OpenAI not to store the answers for us.</li>
          <li>
            OpenAI says that it does not train its models on this data by default, and that it can keep
            it for up to 30 days to find abuse.{' '}
            <a
              href="https://developers.openai.com/api/docs/guides/your-data"
              target="_blank"
              rel="noreferrer"
            >
              Read OpenAI’s rules
            </a>
          </li>
          <li>We do not keep your voice recordings.</li>
        </ul>
      </>
    ),
  },
  {
    title: 'What the AI decides',
    body: (
      <p>
        Nothing. It suggests a profile, matches and a summary. You confirm your profile, you choose
        whom to contact, and people make every decision about working together. It can be wrong, so
        check what it says.
      </p>
    ),
  },
  {
    title: 'Where it is kept',
    body: (
      <p>
        In a database at our provider, Supabase. One cookie keeps you logged in. We use no cookies for
        ads or tracking.
      </p>
    ),
  },
  {
    title: 'Your choices',
    body: (
      <ul>
        <li>Change any part of your profile on the Profile page.</li>
        <li>Download your data, or delete your account, at the bottom of the Profile page.</li>
        <li>
          Deleting removes your data from the app immediately. A backup made before that can still hold
          a copy until the backup is deleted.
        </li>
        <li>
          If someone reported you, that report stays without a link to your account, so that a complaint
          cannot be erased.
        </li>
      </ul>
    ),
  },
  {
    title: 'Questions',
    body: CONTACT_EMAIL ? (
      <p>
        Write to <a href={`mailto:${CONTACT_EMAIL}`}>{CONTACT_EMAIL}</a>, or choose Get help in the
        app.
      </p>
    ) : (
      <p>Log in and choose Get help. A person reads every message.</p>
    ),
  },
]

export function PrivacyPage() {
  return (
    <div className="privacy">
      <header className="on-navy">
        <a className="brand" href="/">
          Right.co
        </a>
      </header>
      <main>
        <h1>How Right.co uses your data</h1>
        {SECTIONS.map(({ title, body }) => (
          <section key={title}>
            <h2>{title}</h2>
            {body}
          </section>
        ))}
      </main>
    </div>
  )
}
