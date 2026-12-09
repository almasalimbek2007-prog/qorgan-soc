/**
 * Kazakh / English interface.
 *
 * Usage: const { t, lang } = useI18n();  t('Қазақша мәтін', 'English text')
 * Kazakh is written in plain words (no jargon) so a non-specialist understands every screen.
 * Domain labels (severity, statuses, event types, rule titles) live here so every page uses the same words.
 */
import { createContext, useContext, useState, type ReactNode } from 'react'
import type { Alert, AlertStatus, IncidentStatus, Role, Severity } from './api/types'

export type Lang = 'kk' | 'en'
const KEY = 'qorgan.lang'

interface Ctx { lang: Lang; setLang: (l: Lang) => void; t: (kk: string, en: string) => string }

function initial(): Lang {
  try { return localStorage.getItem(KEY) === 'en' ? 'en' : 'kk' } catch { return 'kk' }
}

const I18nContext = createContext<Ctx>({ lang: 'kk', setLang: () => {}, t: (kk) => kk })

export function I18nProvider({ children }: { children: ReactNode }) {
  const [lang, setLangState] = useState<Lang>(initial)
  const setLang = (l: Lang) => {
    setLangState(l)
    try { localStorage.setItem(KEY, l) } catch { /* private mode */ }
    document.documentElement.lang = l
  }
  const t = (kk: string, en: string) => (lang === 'en' ? en : kk)
  return <I18nContext.Provider value={{ lang, setLang, t }}>{children}</I18nContext.Provider>
}

export const useI18n = () => useContext(I18nContext)

type Pair = [kk: string, en: string]
const pick = (lang: Lang, p: Pair | undefined, fallback: string) => (p ? p[lang === 'en' ? 1 : 0] : fallback)

const SEVERITY: Record<Severity, Pair> = {
  critical: ['Өте қауіпті', 'Critical'],
  high: ['Қауіпті', 'High'],
  medium: ['Орташа', 'Medium'],
  low: ['Төмен', 'Low'],
}
const ALERT_STATUS: Record<AlertStatus, Pair> = {
  new: ['Жаңа', 'New'],
  acknowledged: ['Көрілді', 'Acknowledged'],
  in_progress: ['Тексерілуде', 'In progress'],
  resolved: ['Шешілді', 'Resolved'],
  false_positive: ['Жалған дабыл', 'False positive'],
}
const INCIDENT_STATUS: Record<IncidentStatus, Pair> = {
  open: ['Ашық', 'Open'],
  investigating: ['Тергелуде', 'Investigating'],
  contained: ['Шабуыл тоқтатылды', 'Contained'],
  resolved: ['Шешілді', 'Resolved'],
  closed: ['Жабылды', 'Closed'],
}
const EVENT_TYPE: Record<string, Pair> = {
  login_success: ['Сәтті кіру', 'Successful login'],
  login_failure: ['Сәтсіз кіру (қате құпиясөз)', 'Failed login'],
  logout: ['Жүйеден шығу', 'Logout'],
  privileged_logon: ['Әкімші құқығымен кіру', 'Privileged logon'],
  sudo_command: ['Әкімші командасы (sudo)', 'Sudo command'],
  account_created: ['Жаңа аккаунт ашылды', 'Account created'],
  account_deleted: ['Аккаунт өшірілді', 'Account deleted'],
  account_locked: ['Аккаунт бұғатталды', 'Account locked'],
  group_membership_change: ['Әкімшілер тобына қосылды', 'Group membership change'],
  log_cleared: ['Журнал өшірілді', 'Log cleared'],
  process_created: ['Бағдарлама іске қосылды', 'Process created'],
  service_installed: ['Жаңа қызмет орнатылды', 'Service installed'],
  other: ['Басқа', 'Other'],
}
const ROLE: Record<Role, Pair> = {
  admin: ['Әкімші', 'Admin'],
  analyst: ['Талдаушы', 'Analyst'],
  viewer: ['Бақылаушы', 'Viewer'],
}
const OS: Record<string, Pair> = { windows: ['Windows', 'Windows'], linux: ['Linux', 'Linux'], other: ['Басқа', 'Other'] }

export const sevLabel = (lang: Lang, s: Severity) => pick(lang, SEVERITY[s], s)
export const alertStatusLabel = (lang: Lang, s: string) => pick(lang, ALERT_STATUS[s as AlertStatus], s)
export const incidentStatusLabel = (lang: Lang, s: string) => pick(lang, INCIDENT_STATUS[s as IncidentStatus], s)
export const eventTypeLabel = (lang: Lang, s: string) => pick(lang, EVENT_TYPE[s], s.replace(/_/g, ' '))
export const roleLabel = (lang: Lang, s: string) => pick(lang, ROLE[s as Role], s)
export const osLabel = (lang: Lang, s: string) => pick(lang, OS[s], s)
export const statusLabel = (lang: Lang, s: string) =>
  ALERT_STATUS[s as AlertStatus] ? alertStatusLabel(lang, s) : incidentStatusLabel(lang, s)

/** Rule names, plain explanation of what happened, and what to do. */
interface RuleText { name: Pair; what: Pair; todo: Pair }
const RULES: Record<string, RuleText> = {
  BRUTE_FORCE: {
    name: ['Құпиясөзді жаппай теру', 'Brute force'],
    what: ['Бір IP мекенжайдан қысқа уақытта құпиясөз көп рет қате терілді. Біреу құпиясөзді тауып алуға тырысып жатыр.',
      'Many failed logins from one IP in a short time — someone is guessing a password.'],
    todo: ['Бұл IP-ді брандмауэрде (firewall) бұғаттаңыз, құпиясөздерді күшейтіңіз, екі қадамды растауды (MFA) қосыңыз.',
      'Block the IP at the firewall, enforce strong passwords and MFA.'],
  },
  BRUTE_FORCE_SUCCESS: {
    name: ['Құпиясөзді теріп кіріп кетті', 'Login after brute force'],
    what: ['Көп қате әрекеттен кейін сол IP-ден кіру сәтті болды. Шабуылшы құпиясөзді тауып, жүйеге кірген болуы мүмкін — ең қауіпті жағдай.',
      'A successful login followed many failures from the same IP — the account may be compromised.'],
    todo: ['Аккаунттың құпиясөзін дереу ауыстырыңыз, ашық сессияларды жабыңыз, IP-ді бұғаттаңыз, серверде жаңа аккаунт немесе бағдарлама пайда болмағанын тексеріңіз.',
      'Reset the password, revoke sessions, block the IP, and check the host for new users or services.'],
  },
  PASSWORD_SPRAY: {
    name: ['Бір құпиясөзді көп аккаунтқа сынау', 'Password spraying'],
    what: ['Бір IP мекенжай көптеген әртүрлі аккаунтқа кіріп көрді. Шабуылшы «оңай» құпиясөзі бар біреуді іздеп жүр.',
      'One IP tried to log in to many different accounts — looking for any account with a weak password.'],
    todo: ['IP-ді бұғаттаңыз, барлық пайдаланушылардың құпиясөзі күшті екенін тексеріңіз.',
      'Block the IP and make sure every account has a strong password.'],
  },
  ACCOUNT_TARGETED: {
    name: ['Бір аккаунтқа әр жерден шабуыл', 'Account targeted'],
    what: ['Бір аккаунтқа әртүрлі IP мекенжайлардан көп рет қате кіру болды. Бірнеше компьютер бірігіп сол аккаунтты бұзуға тырысуда.',
      'One account received failed logins from many IPs — a distributed guessing attack.'],
    todo: ['Аккаунт иесімен сөйлесіңіз, құпиясөзін ауыстырып, MFA қосыңыз.', 'Contact the owner, change the password and enable MFA.'],
  },
  OFF_HOURS_LOGIN: {
    name: ['Түнгі уақытта кіру', 'Off-hours login'],
    what: ['Аккаунт жұмыс уақытынан тыс (түнгі 00:00–06:00) кірді. Бұл қалыпты болмауы мүмкін.',
      'A successful login happened outside working hours.'],
    todo: ['Аккаунт иесінен шынымен өзі кіргенін сұраңыз.', 'Ask the account owner to confirm it was them.'],
  },
  NEW_SOURCE_LOGIN: {
    name: ['Жаңа жерден кіру', 'Login from new IP'],
    what: ['Аккаунт бұрын ешқашан қолданбаған сыртқы IP мекенжайдан кірді.', 'The account logged in from an external IP never seen before.'],
    todo: ['Бұл өзіңіз болсаңыз — «Жалған дабыл» деп жабыңыз. Әйтпесе құпиясөзді ауыстырыңыз.',
      'If it was you, close as false positive; otherwise change the password.'],
  },
  WATCHLIST_IP: {
    name: ['Қара тізімдегі IP', 'Watchlisted IP'],
    what: ['Қара тізімге енгізілген (белгілі қауіпті) IP мекенжайдан кіру әрекеті болды.', 'Activity from an address on the watchlist.'],
    todo: ['Бұл IP-дің брандмауэрде шынымен бұғатталғанын тексеріңіз.', 'Make sure the address is really blocked at the perimeter.'],
  },
  LOG_CLEARED: {
    name: ['Журнал өшірілді', 'Audit log cleared'],
    what: ['Компьютердегі қауіпсіздік журналы толық өшірілді. Шабуылшылар осылай іздерін жасырады.',
      'The security log was cleared — attackers do this to hide their tracks.'],
    todo: ['Компьютерді бұзылған деп санаңыз: желіден ажыратып, толық тексеріңіз.', 'Treat the host as compromised: isolate and investigate it.'],
  },
  PRIV_GROUP_CHANGE: {
    name: ['Әкімшілер тобына қосу', 'Privileged group change'],
    what: ['Бір пайдаланушыға әкімші құқығы берілді (әкімшілер тобына қосылды).', 'A user was added to an administrators group.'],
    todo: ['Бұл өзгерісті кім және не үшін жасағанын тексеріңіз.', 'Verify who made the change and why.'],
  },
  ACCOUNT_CREATED: {
    name: ['Жаңа аккаунт', 'Account created'],
    what: ['Компьютерде жаңа пайдаланушы аккаунты ашылды.', 'A new user account was created.'],
    todo: ['Бұл аккаунт рұқсатпен ашылғанын тексеріңіз.', 'Check that the account was approved.'],
  },
  SERVICE_INSTALLED: {
    name: ['Жаңа қызмет орнатылды', 'Service installed'],
    what: ['Компьютерге жаңа фондық бағдарлама (қызмет) орнатылды. Зиянды бағдарламалар осылай тұрақтап қалады.',
      'A new service was installed — malware often persists this way.'],
    todo: ['Қызметтің атын және оны кім орнатқанын тексеріңіз.', 'Check the service name and who installed it.'],
  },
  WAZUH_HIGH: {
    name: ['Wazuh ескертуі', 'Wazuh alert'],
    what: ['Wazuh жүйесі маңызды қауіп туралы хабарлады.', 'Wazuh reported a high-severity event.'],
    todo: ['Төмендегі техникалық мәліметті қарап, хостты тексеріңіз.', 'Review the details below and inspect the host.'],
  },
}

export const ruleName = (lang: Lang, rule: string) => pick(lang, RULES[rule]?.name, rule)
export const ruleWhat = (lang: Lang, rule: string) => (RULES[rule] ? pick(lang, RULES[rule].what, '') : '')
export const ruleTodo = (lang: Lang, rule: string) => (RULES[rule] ? pick(lang, RULES[rule].todo, '') : '')

/** Alert title in the chosen language, built from the alert's own fields (backend titles are English). */
export function alertTitle(lang: Lang, a: Pick<Alert, 'rule' | 'title' | 'src_ip' | 'username' | 'host'>): string {
  if (lang === 'en') return a.title
  const ip = a.src_ip ?? '?', user = a.username ?? '?', host = a.host ?? '?'
  switch (a.rule) {
    case 'BRUTE_FORCE': return `${ip} мекенжайынан құпиясөзді жаппай теру`
    case 'BRUTE_FORCE_SUCCESS': return `${ip} құпиясөзді теріп, жүйеге кіріп кетті`
    case 'PASSWORD_SPRAY': return `${ip} көп аккаунтқа кіріп көрді`
    case 'ACCOUNT_TARGETED': return `«${user}» аккаунтына әр жерден шабуыл (${host})`
    case 'OFF_HOURS_LOGIN': return `«${user}» түнгі уақытта кірді`
    case 'NEW_SOURCE_LOGIN': return `«${user}» жаңа сыртқы IP-ден кірді: ${ip}`
    case 'WATCHLIST_IP': return a.title.startsWith('Login attempt')
      ? `Қара тізімдегі ${ip} мекенжайынан кіру әрекеті` : `Қара тізімдегі ${ip} мекенжайынан кірді`
    case 'LOG_CLEARED': return `${host}: қауіпсіздік журналы өшірілді`
    case 'PRIV_GROUP_CHANGE': return `${host}: пайдаланушы әкімшілер тобына қосылды`
    case 'ACCOUNT_CREATED': return `${host}: жаңа аккаунт ашылды`
    case 'SERVICE_INSTALLED': return `${host}: жаңа қызмет орнатылды`
    default: return a.title
  }
}

/** Report recommendations come from the backend in English; translate the known ones. */
export function recommendation(lang: Lang, text: string): string {
  if (lang === 'en') return text
  let m: RegExpMatchArray | null
  if ((m = text.match(/^Password-guessing activity detected\. Block offending IPs at the firewall \((.*)\)/)))
    return `Құпиясөзді теру шабуылдары байқалды. Мына IP мекенжайларды брандмауэрде бұғаттаңыз: ${m[1]}. Екі қадамды растауды (MFA) және күшті құпиясөздерді енгізіңіз, SSH-та құпиясөзбен кіруді өшіріңіз.`
  if (text.startsWith('Possible account compromise'))
    return 'Аккаунт бұзылған болуы мүмкін: құпиясөздерді ауыстырыңыз, ашық сессияларды жабыңыз, серверде жаңа аккаунт, қызмет немесе жоспарланған тапсырма пайда болмағанын тексеріңіз.'
  if (text.startsWith('Audit logs were cleared'))
    return 'Журналдар өшірілген — компьютерді бұзылған деп санаңыз, журналдарды басқа серверге нақты уақытта жіберіп отырыңыз.'
  if (text.startsWith('Verify every new account'))
    return 'Әрбір жаңа аккаунт пен әкімші құқығын беруді рұқсатпен жасалғанын тексеріңіз.'
  if (text.startsWith('Confirm unusual logins'))
    return 'Әдеттен тыс кірулерді (түнде немесе жаңа IP-ден) аккаунт иелерінен растаңыз.'
  if (text.startsWith('Traffic from watchlisted'))
    return 'Қара тізімдегі мекенжайлардан белсенділік бар — олардың шынымен бұғатталғанын тексеріңіз.'
  if ((m = text.match(/^(\d+) critical alert/)))
    return `${m[1]} өте қауіпті ескерту әлі жабылмаған — алдымен соларды қараңыз.`
  if (text.startsWith('No significant threats'))
    return 'Бұл кезеңде елеулі қауіп табылмады. Бақылауды жалғастырыңыз.'
  return text
}
