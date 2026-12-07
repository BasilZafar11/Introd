import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import '@fontsource/instrument-serif/latin-400.css'
import '@fontsource/instrument-serif/latin-400-italic.css'
import '@fontsource-variable/source-sans-3'
import { Landing } from './Landing'
import { Workspace } from './Workspace'
import './styles.css'
import './landing.css'

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <a className="skip-link" href="#main-content">Skip to content</a>
    {window.location.pathname === '/' ? <Landing /> : <Workspace />}
  </StrictMode>,
)
