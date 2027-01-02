import { Compass, Inbox, LifeBuoy, LogOut, MessagesSquare, Search, UserRound, UsersRound } from 'lucide-react'
import type { CSSProperties, ReactNode } from 'react'
import { useIsDemo } from '../demo'
import type { Page } from '../hooks/useView'
import { Avatar } from './Avatar'
import { LogOutButton } from './LogOutButton'

const LINKS = [
  { page: 'chat', label: 'Right.co AI', Icon: Compass },
  { page: 'chats', label: 'Chats', Icon: MessagesSquare },
  { page: 'profile', label: 'Profile', Icon: UserRound },
  { page: 'connections', label: 'Connections', Icon: UsersRound },
  { page: 'help', label: 'Get help', Icon: LifeBuoy },
] as const

/** Only for people who answer reports. */
const REVIEW = { page: 'reports', label: 'Reports', Icon: Inbox } as const

/** How far down the marker sits, in rem. It matches the heights in sidebar.css. */
const MARKER: Record<Page, number> = {
  find: 0,
  chat: 4,
  chats: 7.25,
  profile: 10.5,
  connections: 13.75,
  help: 17,
  reports: 20.25,
}

export interface NavigationProps {
  page: Page
  userName: string
  /** Private messages that the user has not seen. */
  unread: number
  isAdmin: boolean
}

interface Props extends NavigationProps {
  /** Shows only icons. The labels become tooltips. */
  collapsed?: boolean
  /** The button that collapses or closes this. */
  children: ReactNode
}

export function Sidebar({ page, userName, unread, isAdmin, collapsed = false, children }: Props) {
  const isDemo = useIsDemo()
  const current = (name: Page) => (name === page ? 'page' : undefined)

  return (
    <div className={`sidebar on-navy ${collapsed ? 'collapsed' : ''}`}>
      <div className="side-top">
        <span className="brand" role="img" aria-label="Right.co">
          {collapsed ? 'R' : 'Right.co'}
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
        {[...LINKS, ...(isAdmin ? [REVIEW] : [])].map(({ page: name, label, Icon }) => (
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
        {isDemo ? (
          <a className="side-item" href="/">
            <LogOut />
            <span className="side-label">Leave the demo</span>
          </a>
        ) : (
          <LogOutButton />
        )}
      </div>
    </div>
  )
}
