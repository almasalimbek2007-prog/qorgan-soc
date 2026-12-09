import { useI18n } from '../i18n'

export function Loading() {
  const { t } = useI18n()
  return <div className="state" role="status">{t('Жүктелуде…', 'Loading…')}</div>
}
export const ErrorBox = ({ message }: { message: string }) => <div className="state error" role="alert">⚠ {message}</div>
export function Empty({ text }: { text?: string }) {
  const { t } = useI18n()
  return <div className="state muted">{text ?? t('Деректер жоқ', 'No data')}</div>
}
