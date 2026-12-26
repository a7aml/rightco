import { MessageCircle, Search, UserRound, UsersRound } from 'lucide-react'
import type { CSSProperties, ReactNode } from 'react'
import type { Page } from '../hooks/useView'
import { LogOutButton } from './LogOutButton'

const LINKS = [
  { page: 'chat', label: 'Chat', Icon: MessageCircle },
  { page: 'profile', label: 'Profile', Icon: UserRound },
  { page: 'connections', label: 'Connections', Icon: UsersRound },
] as const

/** How far down the marker sits, in rem. It matches the heights in sidebar.css. */
const MARKER: Record<Page, number> = { find: 0, chat: 4, profile: 7, connections: 10 }

interface Props {
  page: Page
  userName: string
  /** Shows only icons. The labels become tooltips. */
  collapsed?: boolean
  /** The button that collapses or closes this. */
  children: ReactNode
}

export function Sidebar({ page, userName, collapsed = false, children }: Props) {
  const current = (name: Page) => (name === page ? 'page' : undefined)

  return (
    <div className={`sidebar on-navy ${collapsed ? 'collapsed' : ''}`}>
      <div className="side-top">
        <span className="brand" role="img" aria-label="Rightco">
          {collapsed ? 'R' : 'Rightco'}
        </span>
        {children}
      </div>
      <nav aria-label="Main" style={{ '--marker': `${MARKER[page]}rem` } as CSSProperties}>
        <span className="side-marker" />
        <a className="side-item primary" href="#find" aria-current={current('find')}>
          <Search />
          <span className="side-label">Find a co-founder</span>
        </a>
        {LINKS.map(({ page: name, label, Icon }) => (
          <a key={name} className="side-item" href={`#${name}`} aria-current={current(name)}>
            <Icon />
            <span className="side-label">{label}</span>
          </a>
        ))}
      </nav>
      <div className="side-foot">
        <p className="side-name">{userName}</p>
        <LogOutButton />
      </div>
    </div>
  )
}
