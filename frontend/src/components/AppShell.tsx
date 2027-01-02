import { Menu, PanelLeftClose, PanelLeftOpen, Search, X } from 'lucide-react'
import { useRef } from 'react'
import type { ReactNode } from 'react'
import { TABLET, useMedia } from '../hooks/useMedia'
import { useSidebar } from '../hooks/useSidebar'
import type { Page } from '../hooks/useView'
import { Sidebar } from './Sidebar'
import type { NavigationProps } from './Sidebar'

const TITLES: Record<Page, string> = {
  chat: 'Right.co AI',
  chats: 'Chats',
  profile: 'Profile',
  find: 'Find',
  connections: 'Connections',
  help: 'Get help',
  reports: 'Reports',
}

/** The navigation around every page of a logged-in user. */
export function AppShell({
  children,
  banner,
  ...props
}: NavigationProps & { children: ReactNode; banner?: ReactNode }) {
  const isTablet = useMedia(TABLET)
  return (
    <div className="shell">
      {isTablet ? <SideNavigation {...props} /> : <PhoneBar {...props} />}
      <div className="page">
        {banner}
        {children}
      </div>
    </div>
  )
}

function SideNavigation(props: NavigationProps) {
  const { collapsed, toggle } = useSidebar()
  const label = collapsed ? 'Expand the sidebar' : 'Collapse the sidebar'
  return (
    <Sidebar {...props} collapsed={collapsed}>
      <button className="icon-button" aria-label={label} title={label} onClick={toggle}>
        {collapsed ? <PanelLeftOpen /> : <PanelLeftClose />}
      </button>
    </Sidebar>
  )
}

function PhoneBar(props: NavigationProps) {
  const menu = useRef<HTMLDialogElement>(null)
  const close = () => menu.current?.close()

  return (
    <header className="phone-bar on-navy">
      <button
        className="icon-button"
        aria-label={props.unread > 0 ? 'Open the menu, unread messages' : 'Open the menu'}
        onClick={() => menu.current?.showModal()}
      >
        <Menu />
        {props.unread > 0 && <span className="dot" />}
      </button>
      <span className="phone-title">{TITLES[props.page]}</span>
      <a className="find" href="#find" aria-label="Find a co-founder">
        <span className="find-icon">
          <Search />
        </span>
        Find
      </a>
      {/* A click on a link or beside the menu closes it. The keyboard has Escape and the button. */}
      <dialog
        ref={menu}
        className="menu"
        aria-label="Menu"
        onClick={(event) => {
          const target = event.target as HTMLElement
          if (target === menu.current || target.closest('a')) close()
        }}
      >
        <Sidebar {...props}>
          <button className="icon-button" aria-label="Close the menu" onClick={close}>
            <X />
          </button>
        </Sidebar>
      </dialog>
    </header>
  )
}
