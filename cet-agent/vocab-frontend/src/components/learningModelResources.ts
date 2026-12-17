import type { Material, Object3D, Texture, BufferGeometry } from 'three'

export const STUDY_STATIONS = ['vocabulary', 'lists', 'activity', 'writing', 'listening', 'speaking'] as const

export function stationIdFor(node: Object3D | null): string | undefined {
  for (let current = node; current; current = current.parent) {
    const id = current.userData?.station_id
    if (STUDY_STATIONS.some(station => station === id)) return id
  }
}

export function disposeModel(root: Object3D) {
  const geometries = new Set<BufferGeometry>()
  const materials = new Set<Material>()
  const textures = new Set<Texture>()
  root.traverse(node => {
    const mesh = node as Object3D & { geometry?: BufferGeometry; material?: Material | Material[] }
    if (mesh.geometry) geometries.add(mesh.geometry)
    if (mesh.material) (Array.isArray(mesh.material) ? mesh.material : [mesh.material]).forEach(material => materials.add(material))
  })
  materials.forEach(material => {
    Object.values(material).forEach(value => { if (value?.isTexture) textures.add(value as Texture) })
    material.dispose()
  })
  textures.forEach(texture => texture.dispose())
  geometries.forEach(geometry => geometry.dispose())
}
