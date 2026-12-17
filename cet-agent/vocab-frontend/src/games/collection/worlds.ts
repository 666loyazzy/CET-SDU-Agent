import { defineAsyncComponent } from 'vue'
import type { Component } from 'vue'
import WorldUnavailable from './WorldUnavailable.vue'

// Keep other worlds' artwork and controls out of the initial gallery download.
const files = import.meta.glob<{ default: Component }>('./*World.vue')
const worlds = new Map<string, Component>()
for (const [path, load] of Object.entries(files)) {
  const id = path.slice(2, -'World.vue'.length).toLowerCase()
  worlds.set(
    id,
    defineAsyncComponent({
      loader: load,
      errorComponent: WorldUnavailable,
      timeout: 15000,
      onError(_error, retry, fail, attempts) {
        if (attempts < 2) retry()
        else fail()
      }
    })
  )
}
export function worldFor(id: string) {
  return worlds.get(id)
}
