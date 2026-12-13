import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { ZentriqConsole } from './ZentriqConsole'

const host = document.getElementById('zq-console-showcase')
if (host) {
  createRoot(host).render(
    <StrictMode>
      <ZentriqConsole />
    </StrictMode>,
  )
}
