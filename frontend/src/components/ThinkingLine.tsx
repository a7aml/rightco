export function ThinkingLine({ label }: { label: string }) {
  return (
    <p className="thinking">
      <span className="sr-only">{label}</span>
    </p>
  )
}
