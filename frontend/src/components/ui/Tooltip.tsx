import { ReactNode, useState } from 'react'
import { motion, AnimatePresence } from 'framer-motion'

interface TooltipProps {
  content: ReactNode
  children: ReactNode
  position?: 'top' | 'bottom' | 'left' | 'right'
  delay?: number
}

const positionStyles = {
  top: 'bottom-full left-1/2 -translate-x-1/2 mb-2',
  bottom: 'top-full left-1/2 -translate-x-1/2 mt-2',
  left: 'right-full top-1/2 -translate-y-1/2 mr-2',
  right: 'left-full top-1/2 -translate-y-1/2 ml-2',
}

const arrowStyles = {
  top: 'border-t-primary-500/90',
  bottom: 'border-b-primary-500/90',
  left: 'border-l-primary-500/90',
  right: 'border-r-primary-500/90',
}

export function Tooltip({ content, children, position = 'top', delay = 200 }: TooltipProps) {
  const [visible, setVisible] = useState(false)
  const [timeoutId, setTimeoutId] = useState<number | null>(null)

  const show = () => {
    if (timeoutId) clearTimeout(timeoutId)
    const id = window.setTimeout(() => setVisible(true), delay)
    setTimeoutId(id)
  }

  const hide = () => {
    if (timeoutId) clearTimeout(timeoutId)
    setVisible(false)
  }

  return (
    <div className="relative inline-block" onMouseEnter={show} onMouseLeave={hide} onFocus={show} onBlur={hide}>
      {children}
      <AnimatePresence>
        {visible && (
          <motion.div
            initial={{ opacity: 0, scale: 0.95, y: position === 'top' ? 10 : position === 'bottom' ? -10 : 0, x: position === 'left' ? 10 : position === 'right' ? -10 : 0 }}
            animate={{ opacity: 1, scale: 1, y: 0, x: 0 }}
            exit={{ opacity: 0, scale: 0.95 }}
            transition={{ duration: 0.15 }}
            className={`absolute z-50 ${positionStyles[position]} whitespace-nowrap`}
            role="tooltip"
          >
            <div className="glass-dark px-3 py-2 rounded-lg text-sm text-dark-100 shadow-lg">
              {content}
            </div>
            <div className={`absolute w-0 h-0 border-4 border-transparent ${arrowStyles[position]} ${position === 'top' ? 'bottom-[-8px] left-1/2 -translate-x-1/2' : position === 'bottom' ? 'top-[-8px] left-1/2 -translate-x-1/2' : position === 'left' ? 'right-[-8px] top-1/2 -translate-y-1/2' : 'left-[-8px] top-1/2 -translate-y-1/2'}`} />
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  )
}