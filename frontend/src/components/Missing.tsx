import type { ReactNode } from 'react'

interface Props {
  href: string
  action: string
  children: ReactNode
}

/** Says what is missing on this page, and links to where the user can fix it. */
export function Missing({ href, action, children }: Props) {
  return (
    <div className="missing">
      <p>{children}</p>
      <a className="primary" href={href}>
        {action}
      </a>
    </div>
  )
}
