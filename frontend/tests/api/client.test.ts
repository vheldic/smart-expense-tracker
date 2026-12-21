// API-Client (src/api/client.ts): Query-Aufbau, Fehlerabbildung auf ApiError, Upload (architecture.md 8, NFR4).
// fetch wird ersetzt: https://vitest.dev/api/vi.html#vi-stubglobal
import { afterEach, describe, expect, it, vi } from 'vitest'
import { ApiError, api, buildQuery, toApiError } from '../../src/api/client'

function jsonResponse(status: number, body: unknown, type = 'application/json'): Response {
  return new Response(JSON.stringify(body), { status, headers: { 'content-type': type } })
}

function stubFetch(response: Response | Error) {
  const fetchMock = vi.fn(async () => {
    if (response instanceof Error) throw response
    return response
  })
  vi.stubGlobal('fetch', fetchMock)
  return fetchMock
}

/** URL des ersten fetch-Aufrufs, ohne `!` (noUncheckedIndexedAccess). */
function calledUrl(fetchMock: ReturnType<typeof stubFetch>): string {
  const call = fetchMock.mock.calls[0] as unknown[] | undefined
  return String(call?.[0])
}

function calledInit(fetchMock: ReturnType<typeof stubFetch>): RequestInit {
  const call = fetchMock.mock.calls[0] as unknown[] | undefined
  return (call?.[1] ?? {}) as RequestInit
}

afterEach(() => {
  vi.unstubAllGlobals()
})

describe('buildQuery', () => {
  it('sendet Listen als wiederholte Parameter (Mehrfachfilter, US-04)', () => {
    expect(buildQuery({ categories: ['GROCERIES', 'UNKNOWN'] })).toBe('?categories=GROCERIES&categories=UNKNOWN')
  })

  it('lässt leere Werte weg, damit „kein Filter“ nicht als „leerer Filter“ ankommt', () => {
    expect(buildQuery({ a: undefined, b: null, c: '', d: [] })).toBe('')
  })

  it('kodiert Sonderzeichen', () => {
    expect(buildQuery({ q: 'a&b c' })).toBe('?q=a%26b+c')
  })
})

describe('Anfragen', () => {
  it('Liste und Summen bekommen dieselben Filterparameter', async () => {
    const fetchMock = stubFetch(jsonResponse(200, { items: [], total: 0 }))
    const filter = { categories: ['SHOPPING' as const], accountIds: ['a1', 'a2'], dateFrom: '2026-10-01', dateTo: '2026-10-31' }
    await api.listTransactions({ ...filter, sort: 'amountCents', limit: 50, offset: 100 })
    const listUrl = new URL(calledUrl(fetchMock), 'http://x')
    fetchMock.mockClear()
    fetchMock.mockResolvedValue(jsonResponse(200, { items: [], totalCents: 0 }))
    await api.categorySummary(filter)
    const summaryUrl = new URL(calledUrl(fetchMock), 'http://x')

    expect(listUrl.pathname).toBe('/api/v1/transactions')
    expect(listUrl.searchParams.getAll('accountIds')).toEqual(['a1', 'a2'])
    expect(listUrl.searchParams.get('sort')).toBe('amountCents')
    expect(listUrl.searchParams.get('offset')).toBe('100')
    for (const key of ['categories', 'accountIds', 'dateFrom', 'dateTo']) {
      expect(summaryUrl.searchParams.getAll(key)).toEqual(listUrl.searchParams.getAll(key))
    }
  })

  it('Import sendet Konto, Format und Datei als Multipart', async () => {
    const fetchMock = stubFetch(jsonResponse(200, { received: 1, imported: 1, skippedDuplicates: 0, unknown: 0 }))
    const file = new File(['Buchungsdatum;Betrag'], 'auszug.csv', { type: 'text/csv' })
    await api.importFile('konto-1', file, 'george-at')
    const init = calledInit(fetchMock)
    const form = init.body as FormData
    expect(calledUrl(fetchMock)).toBe('/api/v1/imports')
    expect(init.method).toBe('POST')
    expect(form.get('accountId')).toBe('konto-1')
    expect(form.get('formatId')).toBe('george-at')
    expect((form.get('file') as File).name).toBe('auszug.csv')
  })

  it('Kategorie ändern kodiert die ID im Pfad', async () => {
    const fetchMock = stubFetch(jsonResponse(200, {}))
    await api.updateCategory('a/b', { category: 'SHOPPING' })
    expect(calledUrl(fetchMock)).toBe('/api/v1/transactions/a%2Fb')
    expect(calledInit(fetchMock).method).toBe('PATCH')
  })
})

describe('Fehler werden zu verständlichen ApiErrors (NFR4)', () => {
  it('Problem Details des Backends bleiben vollständig erhalten', async () => {
    stubFetch(
      jsonResponse(
        422,
        {
          title: 'Import fehlgeschlagen',
          status: 422,
          code: 'IMPORT_INVALID_ROWS',
          detail: 'Die Datei enthält 3 fehlerhafte Zeilen. Es wurden keine Daten übernommen.',
          errors: [{ row: 4, field: 'amount', message: '„12,3x“ ist kein gültiger Betrag.' }],
        },
        'application/problem+json',
      ),
    )
    const error = await api.listAccounts().catch((e: unknown) => e)
    expect(error).toBeInstanceOf(ApiError)
    expect(error).toMatchObject({
      status: 422,
      code: 'IMPORT_INVALID_ROWS',
      detail: 'Die Datei enthält 3 fehlerhafte Zeilen. Es wurden keine Daten übernommen.',
      errors: [{ row: 4, field: 'amount' }],
    })
  })

  it('Backend nicht erreichbar → Hinweis statt technischer Meldung', async () => {
    stubFetch(new TypeError('Failed to fetch'))
    const error = (await api.health().catch((e: unknown) => e)) as ApiError
    expect(error.code).toBe('NETWORK_ERROR')
    expect(error.status).toBe(0)
    expect(error.detail).toContain('nicht erreichbar')
  })

  it('502 vom Vite-Proxy ohne JSON → „Backend nicht erreichbar“', async () => {
    stubFetch(new Response('Bad Gateway', { status: 502, headers: { 'content-type': 'text/plain' } }))
    const error = (await api.health().catch((e: unknown) => e)) as ApiError
    expect(error.code).toBe('NETWORK_ERROR')
  })

  it('500 ohne Problem Details → allgemeine Meldung, keine Interna', async () => {
    stubFetch(new Response('Traceback (most recent call last) …', { status: 500 }))
    const error = (await api.health().catch((e: unknown) => e)) as ApiError
    expect(error.code).toBe('INTERNAL_ERROR')
    expect(error.detail).not.toContain('Traceback')
  })

  it('kaputte Erfolgsantwort → UNEXPECTED_RESPONSE', async () => {
    stubFetch(new Response('kein json', { status: 200, headers: { 'content-type': 'application/json' } }))
    const error = (await api.health().catch((e: unknown) => e)) as ApiError
    expect(error.code).toBe('UNEXPECTED_RESPONSE')
  })

  it('toApiError macht aus beliebigen Fehlern eine allgemeine Meldung', () => {
    const error = toApiError(new Error('intern: x is undefined'))
    expect(error.detail).toBe('Ein unerwarteter Fehler ist aufgetreten.')
    const original = new ApiError(404, { code: 'ACCOUNT_NOT_FOUND', detail: 'weg' })
    expect(toApiError(original)).toBe(original)
  })
})
