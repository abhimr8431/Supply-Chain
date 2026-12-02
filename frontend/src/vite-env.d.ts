/// <reference types="vite/client" />
/// <reference types="@react-three/fiber" />
/// <reference types="react-force-graph-3d" />
/// <reference types="recharts" />

declare module '*.svg' {
  import React from 'react'
  export const ReactComponent: React.FC<React.SVGProps<SVGSVGElement>>
  const src: string
  export default src
}

declare module '*.png' {
  const src: string
  export default src
}

declare module '*.jpg' {
  const src: string
  export default src
}