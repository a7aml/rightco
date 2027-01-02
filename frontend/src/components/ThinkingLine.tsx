export function ThinkingLine({ label, visible = false }: { label: string; visible?: boolean }) {
  return (
    <p className="thinking">
      <span className={visible ? undefined : 'sr-only'}>{label}</span>
      <i />
      <i />
      <i />
    </p>
  )
}
