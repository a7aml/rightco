import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import './styles/tokens.css'
import './index.css'
import './styles/landing.css'
import './styles/auth.css'
import './styles/cards.css'
import './styles/chat.css'
import './styles/chats.css'
import './styles/profile.css'
import './styles/cofounders.css'
import './styles/voice.css'
import './styles/sidebar.css'
import './styles/safety.css'
import './styles/demo.css'
import './styles/motion.css'
import App from './App.tsx'

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <App />
  </StrictMode>,
)
