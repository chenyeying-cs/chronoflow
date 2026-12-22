/**
 * 时间处理工具。
 * 全项目统一使用「本地时间字符串」与后端交互，不传带时区的 UTC 串，
 * 避免前后端相差 8 小时。
 */

const pad = (value) => String(value).padStart(2, '0')

/** Date → 'YYYY-MM-DDTHH:mm:ss'（本地时间，无时区后缀） */
export function toLocalISO(date) {
  const d = date instanceof Date ? date : new Date(date)
  if (Number.isNaN(d.getTime())) return ''
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}T${pad(d.getHours())}:${pad(
    d.getMinutes()
  )}:${pad(d.getSeconds())}`
}

/** '2026-12-22T09:00:00' → '2026-12-22 09:00' */
export function formatDateTime(value, withTime = true) {
  if (!value) return ''
  const text = String(value).replace('T', ' ')
  return withTime ? text.slice(0, 16) : text.slice(0, 10)
}

/** 只取时分 'HH:mm' */
export function formatTimeOnly(value) {
  if (!value) return ''
  return String(value).replace('T', ' ').slice(11, 16)
}

export function addMinutes(date, minutes) {
  return new Date(date.getTime() + minutes * 60 * 1000)
}

/** 本周一 00:00 与本周日 23:59:59 */
export function weekBounds(base = new Date()) {
  const day = base.getDay() === 0 ? 7 : base.getDay()
  const start = new Date(base.getFullYear(), base.getMonth(), base.getDate() - (day - 1), 0, 0, 0)
  const end = new Date(start.getTime() + 7 * 24 * 3600 * 1000 - 1000)
  return { start, end }
}

/** 当天 00:00 与 23:59:59 */
export function dayBounds(base = new Date()) {
  const start = new Date(base.getFullYear(), base.getMonth(), base.getDate(), 0, 0, 0)
  const end = new Date(base.getFullYear(), base.getMonth(), base.getDate(), 23, 59, 59)
  return { start, end }
}

/** 展示用的短日期 'MM-DD' */
export function formatShortDate(date) {
  return `${pad(date.getMonth() + 1)}-${pad(date.getDate())}`
}
