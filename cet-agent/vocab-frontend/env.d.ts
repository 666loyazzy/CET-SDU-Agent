/// <reference types="vite/client" />

// Live2D Cubism core 通过 <script> 挂全局, 让 useLive2dViewer.ts 能读 window.Live2DCubismCore
declare global {
  interface Window {
    Live2DCubismCore: any
  }
}
export {}
