const TIME = new Intl.DateTimeFormat('en', { hour: 'numeric', minute: '2-digit' })
const DAY = new Intl.DateTimeFormat('en', { day: 'numeric', month: 'short' })

const isToday = (date: Date) => date.toDateString() === new Date().toDateString()

/** The time for today and the day for anything older. */
export function formatShort(iso: string) {
  const date = new Date(iso)
  return (isToday(date) ? TIME : DAY).format(date)
}

export function formatFull(iso: string) {
  const date = new Date(iso)
  return isToday(date) ? TIME.format(date) : `${DAY.format(date)}, ${TIME.format(date)}`
}
