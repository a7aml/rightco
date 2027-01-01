/** What the profiles do not answer, which the interview then asks about. */
export function StillUnknown({ text }: { text: string }) {
  return (
    <div className="unknown">
      <h4>Still unknown</h4>
      <p>{text}</p>
    </div>
  )
}
