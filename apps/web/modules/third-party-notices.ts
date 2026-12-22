import { copyFileSync, existsSync, readdirSync, readFileSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'
import license from 'rollup-plugin-license'
import type { Dependency } from 'rollup-plugin-license'
import { addVitePlugin, defineNuxtModule } from 'nuxt/kit'

/**
 * Writes /third-party-notices.txt into every production build: the copyright and licence
 * notices of all third-party packages that end up in the browser or server bundles, as their
 * licences (MIT and others) require for redistribution. Collected from what the bundler
 * actually includes, so build tools are not listed and bundled dev dependencies are.
 * Packages the server keeps external are copied without their licence files; those are
 * listed too and get their licence file back from the pnpm store.
 */
export default defineNuxtModule({
  meta: { name: 'third-party-notices' },
  setup(_, nuxt) {
    if (nuxt.options.dev) return

    const found = new Map<string, Dependency>()
    const collector = () => license({
      thirdParty: {
        includePrivate: false,
        multipleVersions: true,
        output: (dependencies) => {
          for (const dependency of dependencies) found.set(`${dependency.name}@${dependency.version}`, dependency)
        }
      }
    })

    // Browser and server-rendering bundles, then Nitro's own server bundle.
    addVitePlugin(collector, { client: true, server: true })
    nuxt.hook('nitro:config', (nitro) => {
      const rollup = (nitro.rollupConfig ??= {})
      rollup.plugins = [...[rollup.plugins ?? []].flat(), collector() as never]
    })

    nuxt.hook('nitro:init', (nitro) => {
      nitro.hooks.hook('compiled', () => {
        const store = join(nuxt.options.workspaceDir, 'node_modules', '.pnpm')
        for (const dependency of externalPackages(join(nitro.options.output.serverDir, 'node_modules'), store)) {
          found.set(`${dependency.name}@${dependency.version}`, dependency)
        }
        writeFileSync(join(nitro.options.output.publicDir, 'third-party-notices.txt'), noticesText([...found.values()]))
      })
    })
  }
})

const LICENCE_FILE = /^(licen[cs]e|copying)(\b|[-._])/i
const NOTICE_FILE = /^notice(\b|[-._])/i

/** The packages traced into the server output, with licence texts from the pnpm store. */
function externalPackages(modules: string, store: string): Dependency[] {
  if (!existsSync(modules)) return []
  const dirs = readdirSync(modules).flatMap(entry => entry.startsWith('@')
    ? readdirSync(join(modules, entry)).map(name => join(modules, entry, name))
    : [join(modules, entry)])
  return dirs.flatMap((dir) => {
    const manifest = join(dir, 'package.json')
    if (!existsSync(manifest)) return []
    const pkg = JSON.parse(readFileSync(manifest, 'utf8'))
    const source = storeDir(store, pkg.name, pkg.version)
    const licence = source ? readdirSync(source).find(file => LICENCE_FILE.test(file)) : undefined
    const notice = source ? readdirSync(source).find(file => NOTICE_FILE.test(file)) : undefined
    for (const file of [licence, notice]) {
      if (source && file && !existsSync(join(dir, file))) copyFileSync(join(source, file), join(dir, file))
    }
    const dependency = {
      name: pkg.name,
      version: pkg.version,
      license: typeof pkg.license === 'string' ? pkg.license : pkg.license?.type ?? null,
      licenseText: source && licence ? readFileSync(join(source, licence), 'utf8') : null,
      noticeText: source && notice ? readFileSync(join(source, notice), 'utf8') : null,
      repository: pkg.repository ?? null,
      private: Boolean(pkg.private)
    }
    return dependency.private ? [] : [dependency as unknown as Dependency]
  })
}

/** Where pnpm keeps `name@version`: node_modules/.pnpm/<name with + for />@<version>[_peers]/node_modules/<name>. */
function storeDir(store: string, name: string, version: string): string | null {
  const prefix = `${name.replace('/', '+')}@${version}`
  const entry = existsSync(store) ? readdirSync(store).find(e => e === prefix || e.startsWith(`${prefix}_`)) : undefined
  const dir = entry ? join(store, entry, 'node_modules', name) : null
  return dir && existsSync(dir) ? dir : null
}

function noticesText(dependencies: Dependency[]): string {
  const sorted = [...dependencies].sort((a, b) => `${a.name}@${a.version}`.localeCompare(`${b.name}@${b.version}`))
  const head = [
    'Cropstar – third-party notices',
    '',
    'Cropstar is licensed under the GNU Affero General Public License v3.0 (AGPL-3.0-only).',
    'This build of the Cropstar web app includes the following third-party software, each under',
    'its own licence. Their copyright and licence notices follow.',
    '',
    `${sorted.length} packages`,
    ''
  ]
  const entries = sorted.map((dependency) => {
    const repository = typeof dependency.repository === 'string' ? dependency.repository : dependency.repository?.url
    return [
      '='.repeat(78),
      `${dependency.name} ${dependency.version ?? ''}`.trim(),
      `License: ${dependency.license ?? 'not stated'}`,
      ...(repository ? [`Repository: ${repository}`] : []),
      '',
      dependency.licenseText?.trim() ?? '(No licence text shipped with the package.)',
      ...(dependency.noticeText ? ['', dependency.noticeText.trim()] : []),
      ''
    ].join('\n')
  })
  return [...head, ...entries].join('\n')
}
