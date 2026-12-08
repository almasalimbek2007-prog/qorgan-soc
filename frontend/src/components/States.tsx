export const Loading = () => <div className="state" role="status">Жүктелуде… / Loading…</div>
export const ErrorBox = ({ message }: { message: string }) => <div className="state error" role="alert">⚠ {message}</div>
export const Empty = ({ text = 'Деректер жоқ / No data' }: { text?: string }) => <div className="state muted">{text}</div>
