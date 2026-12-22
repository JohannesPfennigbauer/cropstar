import { readFile } from 'node:fs/promises'
import { dirname, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

// The notices are written after the server is bundled (modules/third-party-notices.ts), too late
// for Nitro's public asset list, so this route serves them from the public output directory,
// found the way Nitro finds its own assets. Development builds have none.
export default defineEventHandler(async (event) => {
  const entry = (globalThis as { _importMeta_?: { url: string } })._importMeta_?.url
  const file = entry ? resolve(dirname(fileURLToPath(entry)), '../public/third-party-notices.txt') : null
  const text = file ? await readFile(file, 'utf8').catch(() => null) : null
  if (text === null) throw createError({ statusCode: 404, statusMessage: 'Third-party notices are written by production builds only' })
  setResponseHeader(event, 'content-type', 'text/plain; charset=utf-8')
  return text
})
