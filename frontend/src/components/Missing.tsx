import type { ReactNode } from 'react'

interface Props {
  title?: string
  href: string
  action: string
  children: ReactNode
}

/** Says what is missing on this page, and links to where the user can fix it. */
export function Missing({ title, href, action, children }: Props) {
  return (
    <div className="card missing">
      {title && <h2>{title}</h2>}
      <p>{children}</p>
      <a className="primary" href={href}>
        {action}
      </a>
    </div>
  )
}
