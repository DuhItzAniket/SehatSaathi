// Builds the debug APK with Gradle and copies it to release/.
// Gradle/AGP do not run on very new JDKs, so this script looks for a JDK 21
// (JAVA_HOME_21, then C:/Users/<you>/tools/jdk-21, then JAVA_HOME) and sets
// JAVA_HOME only for the Gradle process.
//   npm run android:apk
import { spawnSync } from 'node:child_process'
import { copyFileSync, existsSync, mkdirSync, readFileSync, statSync, writeFileSync } from 'node:fs'
import { homedir } from 'node:os'
import { join, dirname } from 'node:path'
import { fileURLToPath } from 'node:url'

const root = join(dirname(fileURLToPath(import.meta.url)), '..')
const android = join(root, 'android')
const windows = process.platform === 'win32'

function fail(message) {
  console.error(`\n[android:apk] ${message}`)
  process.exit(1)
}

if (!existsSync(android)) fail('android/ is missing. Run `npx cap add android` first.')

function javaMajor(home) {
  try {
    const release = readFileSync(join(home, 'release'), 'utf8')
    const m = release.match(/JAVA_VERSION="(\d+)/)
    return m ? Number(m[1]) : null
  } catch {
    return null
  }
}

const candidates = [process.env.JAVA_HOME_21, join(homedir(), 'tools', 'jdk-21'), process.env.JAVA_HOME].filter(Boolean)
const javaHome = candidates.find((home) => {
  const major = javaMajor(home)
  return major !== null && major >= 17 && major <= 24
})
if (!javaHome) {
  fail(
    'No JDK 17-24 found. Gradle 8.14 cannot run on JDK 25+.\n' +
      'Install Eclipse Temurin 21 (https://adoptium.net) and set JAVA_HOME_21 to it, or extract it to ~/tools/jdk-21.',
  )
}

// Android SDK location -> android/local.properties
const sdk =
  process.env.ANDROID_HOME ||
  process.env.ANDROID_SDK_ROOT ||
  (process.env.LOCALAPPDATA ? join(process.env.LOCALAPPDATA, 'Android', 'Sdk') : join(homedir(), 'Android', 'Sdk'))
if (!existsSync(sdk)) fail(`Android SDK not found at ${sdk}. Set ANDROID_HOME.`)
writeFileSync(join(android, 'local.properties'), `sdk.dir=${sdk.replace(/\\/g, '/')}\n`)

console.log(`[android:apk] JAVA_HOME=${javaHome}`)
console.log(`[android:apk] sdk.dir=${sdk}`)

// Absolute path: some shells do not search the current directory.
const gradlew = join(android, windows ? 'gradlew.bat' : 'gradlew')
const gradleArgs = ['assembleDebug', '--no-daemon', '--console=plain']
// .bat files need a shell on Windows; pass one quoted command string.
const result = spawnSync(windows ? `"${gradlew}" ${gradleArgs.join(' ')}` : gradlew, windows ? [] : gradleArgs, {
  cwd: android,
  stdio: 'inherit',
  shell: windows,
  env: { ...process.env, JAVA_HOME: javaHome, PATH: `${join(javaHome, 'bin')}${windows ? ';' : ':'}${process.env.PATH}` },
})
if (result.status !== 0) fail(`Gradle failed (exit ${result.status}).`)

const apk = join(android, 'app', 'build', 'outputs', 'apk', 'debug', 'app-debug.apk')
if (!existsSync(apk)) fail(`APK not found at ${apk}`)
const outDir = join(root, 'release')
mkdirSync(outDir, { recursive: true })
const out = join(outDir, 'SehatSaathi-debug.apk')
copyFileSync(apk, out)
const mb = (statSync(out).size / 1024 / 1024).toFixed(2)
console.log(`\n[android:apk] ${out} (${mb} MB)`)
console.log('[android:apk] Install with: adb install -r release/SehatSaathi-debug.apk')
