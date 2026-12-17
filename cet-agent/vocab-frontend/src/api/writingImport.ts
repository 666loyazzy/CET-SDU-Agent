export const WRITING_FILE_TYPES = '.jpg,.jpeg,.png,.webp,.pdf,.docx,.txt'
const MAX_FILE_BYTES = 12 * 1024 * 1024

export type WritingImportTarget = 'essay' | 'topic'

export interface WritingImportResult {
  text: string
  used_ocr: boolean
  unreadable_pages: number[]
}

export async function importWritingFile(file: File, target: WritingImportTarget): Promise<WritingImportResult> {
  const extension = file.name.toLowerCase().match(/\.[^.]+$/)?.[0]
  if (!extension || !WRITING_FILE_TYPES.split(',').includes(extension)) {
    throw new Error('请选择 JPG、PNG、WebP、PDF、DOCX 或 TXT 文件。')
  }
  if (!file.size) throw new Error('文件为空，请重新选择。')
  if (file.size > MAX_FILE_BYTES) throw new Error('单个文件最多 12 MB，请压缩文件或裁剪图片。')

  const body = new FormData()
  body.append('file', file)
  body.append('target', target)
  let response: Response
  try {
    response = await fetch('/api/writing/import', { method: 'POST', body })
  } catch {
    throw new Error('无法连接文字提取服务，请重试。')
  }
  const result = await response.json().catch(() => null)
  if (!response.ok || typeof result?.text !== 'string') {
    throw new Error(typeof result?.detail === 'string' ? result.detail : '提取失败，请重新上传。')
  }
  return result
}
