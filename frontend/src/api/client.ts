// Kleiner, typisierter API-Client nach docs/architecture.md Abschnitt 8.
// Bewusste Abweichung von ADR-012: handgeschrieben statt aus OpenAPI generiert,
// weil das OpenAPI-Dokument erst mit dem Backend (Agent E) entsteht.
// Fetch-API: https://developer.mozilla.org/en-US/docs/Web/API/Fetch_API/Using_Fetch
// Problem Details: https://www.rfc-editor.org/rfc/rfc9457.html

import type {
  Account,
  Category,
  CategorySummary,
  CreateAccountRequest,
  ErrorCode,
  Health,
  ImportFormat,
  ImportResult,
  ProblemDetails,
  ProblemFieldError,
  Transaction,
  TransactionFilter,
  TransactionPage,
  TransactionQuery,
  UpdateCategoryRequest,
} from './types'

/** Relativ, da Frontend und Backend im selben Ursprung laufen (ADR-016, ADR-024). */
export const API_BASE = '/api/v1'

/** Einheitlicher Fehler für alle API-Aufrufe. */
export class ApiError extends Error {
  readonly status: number
  readonly code: ErrorCode | string
  readonly title: string
  readonly detail: string
  readonly errors: ProblemFieldError[]

  constructor(status: number, problem: ProblemDetails) {
    const detail = problem.detail ?? problem.title ?? 'Unbekannter Fehler.'
    super(detail)
    this.name = 'ApiError'
    this.status = status
    this.code = problem.code ?? (status >= 500 ? 'INTERNAL_ERROR' : 'UNEXPECTED_RESPONSE')
    this.title = problem.title ?? 'Fehler'
    this.detail = detail
    this.errors = Array.isArray(problem.errors) ? problem.errors : []
  }
}

/** Wandelt beliebige Fehler in ApiError um (für die Anzeige). */
export function toApiError(error: unknown): ApiError {
  if (error instanceof ApiError) return error
  return new ApiError(0, {
    code: 'UNEXPECTED_RESPONSE',
    title: 'Fehler',
    detail: 'Ein unerwarteter Fehler ist aufgetreten.',
  })
}

type QueryValue = string | number | undefined | null | readonly (string | number)[]

/** Baut einen Query-String; Arrays werden als wiederholte Parameter gesendet (`categories=A&categories=B`). */
export function buildQuery(params: Record<string, QueryValue>): string {
  const search = new URLSearchParams()
  for (const [key, value] of Object.entries(params)) {
    if (value === undefined || value === null || value === '') continue
    if (Array.isArray(value)) {
      for (const v of value) search.append(key, String(v))
    } else {
      search.append(key, String(value))
    }
  }
  const s = search.toString()
  return s ? `?${s}` : ''
}

function filterParams(filter: TransactionFilter): Record<string, QueryValue> {
  return {
    categories: filter.categories,
    accountIds: filter.accountIds,
    dateFrom: filter.dateFrom,
    dateTo: filter.dateTo,
  }
}

async function parseProblem(response: Response): Promise<ProblemDetails> {
  const type = response.headers.get('content-type') ?? ''
  if (type.includes('json')) {
    try {
      const body: unknown = await response.json()
      if (body && typeof body === 'object') return body as ProblemDetails
    } catch {
      // fällt auf generische Meldung zurück
    }
  }
  // 502/503/504 ohne Problem-Details: kommt vom Vite-Proxy im Dev-Betrieb, wenn das Backend nicht läuft.
  if ([502, 503, 504].includes(response.status)) {
    return {
      status: response.status,
      code: 'NETWORK_ERROR',
      title: 'Keine Verbindung',
      detail: 'Das Backend ist nicht erreichbar. Läuft der Server auf 127.0.0.1:8000?',
    }
  }
  return {
    status: response.status,
    title: 'Fehler',
    detail:
      response.status >= 500
        ? 'Im Server ist ein unerwarteter Fehler aufgetreten.'
        : `Die Anfrage wurde abgelehnt (HTTP ${response.status}).`,
  }
}

async function request<T>(url: string, init: RequestInit = {}): Promise<T> {
  let response: Response
  try {
    response = await fetch(url, {
      ...init,
      headers: { Accept: 'application/json', ...(init.headers ?? {}) },
    })
  } catch {
    throw new ApiError(0, {
      code: 'NETWORK_ERROR',
      title: 'Keine Verbindung',
      detail: 'Das Backend ist nicht erreichbar. Läuft die Anwendung?',
    })
  }
  if (!response.ok) {
    throw new ApiError(response.status, await parseProblem(response))
  }
  if (response.status === 204) return undefined as T
  try {
    return (await response.json()) as T
  } catch {
    throw new ApiError(response.status, {
      code: 'UNEXPECTED_RESPONSE',
      title: 'Unerwartete Antwort',
      detail: 'Die Antwort des Servers konnte nicht gelesen werden.',
    })
  }
}

function sendJson<T>(method: 'POST' | 'PATCH', url: string, body: unknown): Promise<T> {
  return request<T>(url, {
    method,
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  })
}

export const api = {
  health: () => request<Health>('/health'),

  listCategories: () => request<Category[]>(`${API_BASE}/categories`),

  listImportFormats: () => request<ImportFormat[]>(`${API_BASE}/import-formats`),

  listAccounts: () => request<Account[]>(`${API_BASE}/accounts`),

  createAccount: (body: CreateAccountRequest) =>
    sendJson<Account>('POST', `${API_BASE}/accounts`, body),

  /** Multipart-Upload; Content-Type (mit Boundary) setzt der Browser selbst. */
  importFile: (accountId: string, file: File, formatId?: string) => {
    const form = new FormData()
    form.append('accountId', accountId)
    if (formatId) form.append('formatId', formatId)
    form.append('file', file, file.name)
    return request<ImportResult>(`${API_BASE}/imports`, { method: 'POST', body: form })
  },

  listTransactions: (query: TransactionQuery) =>
    request<TransactionPage>(
      `${API_BASE}/transactions${buildQuery({
        ...filterParams(query),
        sort: query.sort,
        limit: query.limit,
        offset: query.offset,
      })}`,
    ),

  updateCategory: (id: string, body: UpdateCategoryRequest) =>
    sendJson<Transaction>('PATCH', `${API_BASE}/transactions/${encodeURIComponent(id)}`, body),

  categorySummary: (filter: TransactionFilter) =>
    request<CategorySummary>(`${API_BASE}/summary/categories${buildQuery(filterParams(filter))}`),
}
