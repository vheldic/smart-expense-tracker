// Typen exakt nach docs/architecture.md Abschnitt 8 (API-Vertrag).
// Handgeschrieben, bis das OpenAPI-Dokument des Backends vorliegt (ADR-012);
// danach kann dieser Teil durch einen generierten Client ersetzt werden.

/** Stabile Kategorie-IDs (architecture.md 7.2). */
export type CategoryId =
  | 'GROCERIES'
  | 'RESTAURANTS_CAFES'
  | 'TRANSPORT'
  | 'HOUSING_UTILITIES'
  | 'INSURANCE'
  | 'SHOPPING'
  | 'ENTERTAINMENT_LEISURE'
  | 'HEALTH_PHARMACY'
  | 'SUBSCRIPTIONS_DIGITAL'
  | 'CASH_FINANCIAL'
  | 'INCOME'
  | 'UNKNOWN'

export type CategoryKind = 'expense' | 'income' | 'unknown'

/** Herkunft der Kategorie (ADR-022, ADR-030). */
export type CategorySource = 'auto' | 'rule' | 'manual'

/** GET /categories */
export interface Category {
  id: CategoryId
  label: string
  kind: CategoryKind
  assignable: boolean
}

/** GET /accounts, POST /accounts */
export interface Account {
  id: string
  name: string
  createdAt?: string
}

export interface CreateAccountRequest {
  name: string
}

/** GET /import-formats */
export interface ImportFormat {
  id: string
  label: string
  fileTypes: string[]
}

/** POST /imports – Antwort 200 */
export interface ImportResult {
  received: number
  imported: number
  skippedDuplicates: number
  unknown: number
}

/** Ein Eintrag aus GET /transactions bzw. Antwort von PATCH /transactions/{id}. */
export interface Transaction {
  id: string
  accountId: string
  /** Datum ohne Uhrzeit, Format YYYY-MM-DD */
  bookingDate: string
  /** Ganze Cent mit Vorzeichen: negativ = Ausgabe */
  amountCents: number
  counterparty: string | null
  description: string
  category: CategoryId
  categorySource: CategorySource
  importedAt: string
  updatedAt: string
}

export interface TransactionPage {
  items: Transaction[]
  total: number
}

export type TransactionSort = '-bookingDate' | 'bookingDate' | 'amountCents' | '-amountCents'

/** Gemeinsame Filter für /transactions und /summary/categories (architecture.md 8.4, 8.6). */
export interface TransactionFilter {
  categories?: CategoryId[]
  accountIds?: string[]
  /** YYYY-MM-DD, inklusive */
  dateFrom?: string
  /** YYYY-MM-DD, inklusive */
  dateTo?: string
}

export interface TransactionQuery extends TransactionFilter {
  sort?: TransactionSort
  limit?: number
  offset?: number
}

/** PATCH /transactions/{id} */
export interface UpdateCategoryRequest {
  category: CategoryId
}

/** GET /summary/categories */
export interface CategorySummaryItem {
  category: CategoryId
  /** Ausgegebener Betrag als positive Zahl in Cent */
  totalCents: number
  transactionCount: number
}

export interface CategorySummary {
  items: CategorySummaryItem[]
  totalCents: number
}

/** GET /health – Inhalt im Vertrag nur grob beschrieben („Lebenszeichen, Schema-Version“). */
export interface Health {
  status?: string
  schemaVersion?: number | string
  [key: string]: unknown
}

/** Stabile Fehlercodes (architecture.md 8.8) plus clientseitige Codes. */
export type ErrorCode =
  | 'IMPORT_UNSUPPORTED_FILE_TYPE'
  | 'FILE_TOO_LARGE'
  | 'IMPORT_FILE_UNREADABLE'
  | 'IMPORT_EMPTY_FILE'
  | 'IMPORT_MISSING_COLUMNS'
  | 'IMPORT_INVALID_ROWS'
  | 'ACCOUNT_NOT_FOUND'
  | 'ACCOUNT_NAME_TAKEN'
  | 'IMPORT_CONFLICT'
  | 'TRANSACTION_NOT_FOUND'
  | 'CATEGORY_NOT_ASSIGNABLE'
  | 'VALIDATION_ERROR'
  | 'INTERNAL_ERROR'
  // Ergänzungen im Backend außerhalb von 8.8 (docs/implementation.md 6); geprüft durch tests/integration/test_contract.py:
  | 'HOST_NOT_ALLOWED'
  | 'NOT_FOUND'
  | 'METHOD_NOT_ALLOWED'
  // nur im Client:
  | 'NETWORK_ERROR'
  | 'UNEXPECTED_RESPONSE'

/** Einzelner Fehler in `errors[]`, z. B. eine fehlerhafte Importzeile. */
export interface ProblemFieldError {
  row?: number | null
  field?: string | null
  message: string
}

/** RFC 9457 Problem Details mit Projekt-Erweiterungen `code` und `errors`. */
export interface ProblemDetails {
  type?: string
  title?: string
  status?: number
  code?: string
  detail?: string
  errors?: ProblemFieldError[]
}
