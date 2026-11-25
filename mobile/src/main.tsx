import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import App from './App'
import { watchSystemBarInsets } from './lib/native'
import './styles.css'

watchSystemBarInsets()

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <App />
  </StrictMode>,
)
