import type { CubismSpec } from 'pixi-live2d-display-lipsyncpatch/cubism4'

// Keep the selected files in memory only. A fresh URL scope is opened for each canvas.
export interface LocalModel {
  readonly name: string
  readonly manifest: CubismSpec.ModelJSON
  readonly resources: ReadonlyMap<string, File>
}

const MB = 1024 * 1024
const MANIFEST = /\.model3\.json$/i
const TEXTURE = /\.(?:png|webp|jpe?g)$/i

function relativePath(value: string) {
  const path = value.normalize('NFC').replace(/\\/g, '/')
  const parts = path.split('/')
  if (/[:?#]|%[a-f\d]{2}/i.test(path) || parts.some(part => !part || part === '..')) {
    throw new Error('模型只能引用同一文件夹或子文件夹中的文件。')
  }
  return parts.filter(part => part !== '.').join('/')
}

function bytes(blob: Blob): Promise<ArrayBuffer> {
  return new Promise((resolve, reject) => {
    const reader = new FileReader()
    reader.onload = () => resolve(reader.result as ArrayBuffer)
    reader.onerror = () => reject(new Error('无法读取本地模型，请重新选择文件夹。'))
    reader.readAsArrayBuffer(blob)
  })
}

export async function readLocalModel(files: File[]): Promise<LocalModel> {
  if (files.length > 2048) throw new Error('文件过多，请只选择单个模型的导出文件夹。')
  const entries = files.filter(file => !file.name.startsWith('._') && MANIFEST.test(file.name))
  if (entries.length !== 1) throw new Error('请选择只包含一个 .model3.json 的 Live2D 模型文件夹。')
  const entry = entries[0]!
  if (entry.size > MB) throw new Error('模型配置文件不能超过 1 MB。')
  let manifest: CubismSpec.ModelJSON
  try {
    manifest = JSON.parse(new TextDecoder().decode(await bytes(entry)))
  } catch {
    throw new Error('无法读取 .model3.json，请检查模型配置文件。')
  }
  const refs = manifest?.FileReferences
  if (!Array.isArray(refs?.Textures) || !refs.Textures.length || refs.Textures.length > 16) {
    throw new Error('模型需要 1 至 16 张纹理图片。')
  }
  const index = new Map<string, File>()
  for (const file of files) {
    const key = (file.webkitRelativePath || file.name).normalize('NFC')
    if (index.has(key)) throw new Error('模型中有同名文件，请重新选择完整的文件夹。')
    index.set(key, file)
  }
  const root = entry.webkitRelativePath || entry.name
  const folder = root.slice(0, root.lastIndexOf('/') + 1).normalize('NFC')
  const resources = new Map<string, File>()
  let total = entry.size
  function requireFile(path: string, pattern: RegExp) {
    if (typeof path !== 'string' || !pattern.test(path)) throw new Error('模型资源路径缺失或格式不支持。')
    const file = index.get(folder + relativePath(path))
    if (!file?.size) throw new Error(`模型缺少文件或文件为空：${path}`)
    if (!resources.has(path)) {
      total += file.size
      if (total > 128 * MB) throw new Error('模型资源总大小不能超过 128 MB。')
      resources.set(path, file)
    }
    return file
  }

  const moc = requireFile(refs.Moc, /\.moc3$/i)
  for (const path of refs.Textures) requireFile(path, TEXTURE)
  for (const path of [refs.Physics, refs.Pose, refs.UserData, refs.DisplayInfo]) {
    if (path !== undefined) requireFile(path, /\.json$/i)
  }
  if (refs.Expressions !== undefined) {
    if (!Array.isArray(refs.Expressions)) throw new Error('模型表情配置无效。')
    for (const expression of refs.Expressions) {
      if (typeof expression?.Name !== 'string') throw new Error('模型表情缺少名称。')
      requireFile(expression.File, /\.json$/i)
    }
  }
  if (refs.Motions !== undefined) {
    if (!refs.Motions || typeof refs.Motions !== 'object' || Array.isArray(refs.Motions)) {
      throw new Error('模型动作配置无效。')
    }
    for (const [key, motions] of Object.entries(refs.Motions)) {
      if (!Array.isArray(motions) || key in Object.prototype) throw new Error('模型动作分组无效。')
      for (const motion of motions) {
        requireFile(motion?.File, /\.json$/i)
        if (motion.Sound !== undefined) {
          requireFile(motion.Sound, /\.(?:mp3|wav|ogg|m4a)$/i)
          // Audio for this page comes from the conversation, never from an idle animation.
          delete motion.Sound
        }
      }
    }
  }
  if (new TextDecoder().decode(await bytes(moc.slice(0, 4))) !== 'MOC3') {
    throw new Error('模型的 .moc3 文件格式无效。')
  }
  return { name: entry.name.replace(MANIFEST, '') || '本地角色', manifest, resources }
}

// Called only after the Cubism Core script is ready. Never fall back to fetching a path.
export async function openLocalModel(model: LocalModel, dropTexture: (url: string) => void) {
  const { Cubism4ModelSettings, cubism4Ready } = await import('pixi-live2d-display-lipsyncpatch/cubism4')
  await cubism4Ready()
  const moc = model.resources.get(model.manifest.FileReferences.Moc)!
  if (window.Live2DCubismCore.Moc.prototype.hasMocConsistency(await bytes(moc)) !== 1) {
    throw new Error('模型数据损坏或版本不兼容，请重新导出 .moc3 文件。')
  }
  const settings = new Cubism4ModelSettings({
    ...model.manifest,
    url: 'local/avatar.model3.json',
  })
  const urls = new Map<string, string>()
  let disposed = false
  settings.resolveURL = path => {
    const file = model.resources.get(path)
    if (disposed || !file) throw new Error('模型资源不可用，请重新选择文件夹。')
    let url = urls.get(path)
    if (!url) {
      url = URL.createObjectURL(file)
      urls.set(path, url)
    }
    return url
  }
  return {
    settings,
    dispose() {
      disposed = true
      for (const [path, url] of urls) {
        URL.revokeObjectURL(url)
        if (TEXTURE.test(path)) dropTexture(url)
      }
      urls.clear()
    },
  }
}
