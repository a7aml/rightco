import { Compass, MessagesSquare, Search, UserRound, UsersRound } from 'lucide-react'
import type { CSSProperties, ReactNode } from 'react'
import type { Page } from '../hooks/useView'
import { Avatar } from './Avatar'
import { LogOutButton } from './LogOutButton'

const LINKS = [
  { page: 'chat', label: 'Rightco AI', Icon: Compass },
  { page: 'chats', label: 'Chats', Icon: MessagesSquare },
  { page: 'profile', label: 'Profile', Icon: UserRound },
  { page: 'connections', label: 'Connections', Icon: UsersRound },
] as const

/** How far down the marker sits, in rem. It matches the heights in sidebar.css. */
const MARKER: Record<Page, number> = { find: 0, chat: 4, chats: 7.25, profile: 10.5, connections: 13.75 }

export interface NavigationProps {
  page: Page
  userName: string
  /** Messages from co-founders that the user has not seen. */
  unread: number
}

interface Props extends NavigationProps {
  /** Shows only icons. The labels become tooltips. */
  collapsed?: boolean
  /** The button that collapses or closes this. */
  children: ReactNode
}

export function Sidebar({ page, userName, unread, collapsed = false, children }: Props) {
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
        <a className="side-item find" href="#find" aria-current={current('find')}>
          <span className="find-icon">
            <Search />
          </span>
          <span className="side-label">Find a co-founder</span>
        </a>
        {LINKS.map(({ page: name, label, Icon }) => (
          <a key={name} className="side-item" href={`#${name}`} aria-current={current(name)}>
            <Icon />
            <span className="side-label">{label}</span>
            {name === 'chats' && unread > 0 && (
              <span className="count">
                {unread} <span className="sr-only">unread</span>
              </span>
            )}
          </a>
        ))}
      </nav>
      <div className="side-foot">
        <div className="side-user">
          <Avatar name={userName} />
          <span className="side-name">{userName}</span>
        </div>
        <LogOutButton />
      </div>
    </div>
  )
}
