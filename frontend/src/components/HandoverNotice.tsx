import type { Handover } from '../api/conversations'

/** Written by us, never by the AI, because these words must always be right. */
const TEXTS: Record<Handover, string> = {
  distress:
    'You matter more than any project. If you might hurt yourself, call your local emergency number now, or talk to someone you trust. You can also ask a person at Right.co for help, but Right.co is not an emergency service.',
  danger:
    'If anyone is in danger, call your local emergency number now. You can also tell a person at Right.co what happened, but Right.co is not an emergency service.',
  professional_advice:
    'Right.co AI cannot give legal, tax or investment advice. Ask a qualified professional before you decide.',
}

export function HandoverNotice({ handover }: { handover: Handover }) {
  return (
    <div className="handover" role="note">
      <p>{TEXTS[handover]}</p>
      <a className="link" href="#help">
        Get help
      </a>
    </div>
  )
}
